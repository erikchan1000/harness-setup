#!/usr/bin/env python3
"""Antigravity PreInvocation + Stop lifecycle hook for project-scoped Supermemory.

Antigravity counterpart of `~/.omp/agent/vendor/supermemory/index.ts`.
- Main session ONLY (never runs in subagents, avoiding context bloat and
  subagent chatter in team memory).
- Completely inert outside enabled projects (`ai-scribe`, `ai-insurance` checkouts
  and worktrees), or when `NO_MEMORY=1` is set, or when the macOS Keychain item
  `supermemory-api-key` is absent.
- PreInvocation: on the first turn of a conversation, fetches the project profile
  plus hybrid search matches for `lastUserInput`; on subsequent turns (prompts >=
  12 chars), searches for new unseen matches and injects `<supermemory-context>`
  via `injectSteps`.
- Stop: extracts new user/assistant text from `transcriptPath` (Antigravity's
  `USER_INPUT` and visible `PLANNER_RESPONSE` content — never thinking, tool
  calls, or tool results), strips `<private>...</private>`, and appends to
  Supermemory document `agy-<conversationId>`.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_HOOK_DIR = Path(__file__).resolve().parent
_MCP_DIR = _HOOK_DIR.parent / "mcp-servers"
for _d in (_MCP_DIR, _HOOK_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import policy_guard  # noqa: E402
import supermemory_mcp as sm  # noqa: E402

MAX_PROFILE_ITEMS = 5
MIN_PROMPT_LENGTH = 12
MAX_QUERY_LENGTH = 500
RECALL_TIMEOUT_S = 4.0
CAPTURE_TIMEOUT_S = 15.0

_META_BLOCK_RE = re.compile(
    r"<(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|supermemory-context|supermemory-status)>[\s\S]*?</(?:ADDITIONAL_METADATA|USER_SETTINGS_CHANGE|supermemory-context|supermemory-status)>",
    re.IGNORECASE,
)
_USER_REQ_RE = re.compile(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", re.IGNORECASE)


def state_file_for(conversation_id: str, state_dir: Path | None = None) -> Path:
    root = state_dir or (Path(tempfile.gettempdir()) / f"agy-supermemory-{os.getuid()}")
    root.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^A-Za-z0-9._-]", "_", conversation_id or "default")
    return root / f"{safe_id}.json"


def load_state(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"profileSent": False, "seen": [], "lastPrompt": "", "lastCapturedLine": 0, "turns": 0}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"profileSent": False, "seen": [], "lastPrompt": "", "lastCapturedLine": 0, "turns": 0}


def save_state(path: Path, state: dict[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state), encoding="utf-8")
    tmp.replace(path)


def format_context(namespace: str, profile: list[str], dynamic: list[str], hits: list[dict[str, Any]]) -> str:
    sections: list[str] = []
    if profile:
        sections.append("## Profile (persistent)\n" + "\n".join(f"- ◪ {f}" for f in profile))
    if dynamic:
        sections.append("## Recent context\n" + "\n".join(f"- ◪ {f}" for f in dynamic))
    if hits:
        sections.append("## Matches for this prompt (relevance-ranked)\n" + "\n".join(sm.format_hit(h) for h in hits))
    joined = "\n\n".join(sections)
    return (
        "<supermemory-context>\n"
        f"Recalled shared project memory (namespace: {namespace}). Every line marked ◪ "
        "comes from supermemory — when one shapes your answer, credit it naturally with the ◪ "
        'prefix; if you name the source, say "from supermemory", never "from memory". A memory '
        "is a past record: check it against the code before relying on it. For deeper history use "
        'the supermemory tool (mode "search").\n\n'
        f"{joined}\n"
        "</supermemory-context>"
    )


def _clean_user_text(raw: str) -> str:
    m = _USER_REQ_RE.search(raw)
    text = m.group(1) if m else _META_BLOCK_RE.sub("", raw)
    return sm.strip_private(text)


def _extract_step_role_and_text(entry: dict[str, Any]) -> tuple[str, str] | None:
    """Extract (user|assistant, text) from an Antigravity transcript.jsonl line."""
    # Antigravity native transcript format:
    #   {"type": "USER_INPUT", "source": "USER_EXPLICIT", "content": "<USER_REQUEST>...</USER_REQUEST>..."}
    #   {"type": "PLANNER_RESPONSE", "source": "MODEL", "content": "visible reply", "thinking": "..."}
    step_type = str(entry.get("type") or entry.get("stepType") or "").upper()
    if step_type == "USER_INPUT":
        raw = entry.get("content") or entry.get("text") or entry.get("userInput")
        if isinstance(raw, str):
            cleaned = _clean_user_text(raw)
            return ("user", cleaned) if cleaned else None
        return None
    if step_type == "PLANNER_RESPONSE":
        # Only capture visible assistant replies (`content`), never `thinking` or `tool_calls`.
        raw = entry.get("content") or entry.get("text") or entry.get("response")
        if isinstance(raw, str):
            cleaned = sm.strip_private(_META_BLOCK_RE.sub("", raw))
            return ("assistant", cleaned) if cleaned else None
        return None

    # Fallback for generic OpenAI/Anthropic-shaped JSONL records.
    role = entry.get("role")
    if role in ("user", "assistant"):
        content = entry.get("content")
        if isinstance(content, str):
            text = _clean_user_text(content) if role == "user" else sm.strip_private(content)
            return (role, text) if text else None
        if isinstance(content, list):
            parts = [
                b["text"]
                for b in content
                if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str)
            ]
            joined = "\n".join(parts)
            text = _clean_user_text(joined) if role == "user" else sm.strip_private(joined)
            return (role, text) if text else None
    return None


def capture_transcript_delta(transcript_path: Path, after_line: int) -> tuple[str | None, int]:
    if not transcript_path.is_file():
        return None, after_line
    lines = transcript_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    if after_line >= len(lines):
        return None, len(lines)
    parts: list[str] = []
    for raw in lines[after_line:]:
        raw = raw.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        extracted = _extract_step_role_and_text(entry)
        if extracted:
            role, text = extracted
            parts.append(f"[{role}] {text}")
    return ("\n\n".join(parts) if parts else None), len(lines)


def handle_pre_invocation(
    payload: dict[str, Any],
    *,
    state_dir: Path | None = None,
    api_fn=sm.api_request,
) -> dict[str, Any]:
    if policy_guard.is_subagent(payload):
        return {}
    paths = [p for p in [payload.get("cwd"), *(payload.get("workspacePaths") or [])] if isinstance(p, str)]
    namespace = sm.resolve_namespace(paths)
    if not namespace:
        return {}
    api_key = sm.resolve_api_key()
    if not api_key:
        return {}

    prompt = (payload.get("lastUserInput") or "").strip()
    if not prompt:
        return {}
    conv_id = str(payload.get("conversationId") or "default")
    st_path = state_file_for(conv_id, state_dir)
    state = load_state(st_path)

    # PreInvocation fires on every model call within a turn; only recall once per user prompt.
    if state.get("lastPrompt") == prompt:
        return {}

    first = not bool(state.get("profileSent"))
    if not first and len(prompt) < MIN_PROMPT_LENGTH:
        state["lastPrompt"] = prompt
        save_state(st_path, state)
        return {}

    ns_enc = urllib.parse.quote(namespace, safe="")
    profile: list[str] = []
    dynamic: list[str] = []
    matches: list[dict[str, Any]] = []
    try:
        if first:
            prof = api_fn("POST", f"ns/{ns_enc}/profile", api_key, {}, timeout=RECALL_TIMEOUT_S)
            prof_obj = prof.get("profile", {}) if isinstance(prof, dict) else {}
            profile = [
                item["memory"]
                for item in (prof_obj.get("static") or [])[:MAX_PROFILE_ITEMS]
                if isinstance(item, dict) and isinstance(item.get("memory"), str)
            ]
            dynamic = [
                item["memory"]
                for item in (prof_obj.get("dynamic") or [])[:MAX_PROFILE_ITEMS]
                if isinstance(item, dict) and isinstance(item.get("memory"), str)
            ]
        search_resp = api_fn(
            "POST",
            f"ns/{ns_enc}/search",
            api_key,
            {
                "query": prompt[:MAX_QUERY_LENGTH],
                "searchMode": "hybrid",
                "limit": sm.MAX_RECALL,
                "threshold": sm.MIN_SIMILARITY,
            },
            timeout=RECALL_TIMEOUT_S,
        )
        matches = [h for h in (search_resp.get("results") or []) if isinstance(h, dict) and sm.hit_text(h)]
    except Exception:  # noqa: BLE001
        if not first:
            return {}
        return {
            "injectSteps": [
                {
                    "systemMessage": {
                        "systemMessage": (
                            "<supermemory-status>Memory could not be loaded this session — "
                            "do not assume this project has no memories.</supermemory-status>"
                        )
                    }
                }
            ]
        }

    seen = set(state.get("seen") or [])
    fresh: list[dict[str, Any]] = []
    for h in matches:
        norm = re.sub(r"\s+", " ", sm.hit_text(h)).strip()
        if norm and norm not in seen:
            seen.add(norm)
            fresh.append(h)

    state["profileSent"] = True
    state["lastPrompt"] = prompt
    state["seen"] = sorted(seen)
    save_state(st_path, state)

    content: str | None = None
    if profile or dynamic or fresh:
        content = format_context(namespace, profile, dynamic, fresh)
    elif first:
        content = (
            f"<supermemory-context>No previous memories found for this project "
            f"(namespace: {namespace}). Memories are saved as you work.</supermemory-context>"
        )
    if not content:
        return {}
    return {"injectSteps": [{"systemMessage": {"systemMessage": content}}]}


def handle_stop(
    payload: dict[str, Any],
    *,
    state_dir: Path | None = None,
    api_fn=sm.api_request,
) -> dict[str, Any]:
    if policy_guard.is_subagent(payload):
        return {"decision": "stop"}
    paths = [p for p in [payload.get("cwd"), *(payload.get("workspacePaths") or [])] if isinstance(p, str)]
    namespace = sm.resolve_namespace(paths)
    if not namespace:
        return {"decision": "stop"}
    api_key = sm.resolve_api_key()
    if not api_key:
        return {"decision": "stop"}

    conv_id = str(payload.get("conversationId") or "default")
    st_path = state_file_for(conv_id, state_dir)
    state = load_state(st_path)
    turns = int(state.get("turns") or 0) + 1
    state["turns"] = turns

    transcript = payload.get("transcriptPath")
    reason = str(payload.get("terminationReason") or "")
    # Capture new user/assistant delta on every completed turn so 1-2 turn sessions
    # are never lost (Supermemory v5 diffs repeated document ids into one doc).
    if isinstance(transcript, str) and transcript:
        delta, new_cursor = capture_transcript_delta(Path(transcript), int(state.get("lastCapturedLine") or 0))
        if delta:
            ns_enc = urllib.parse.quote(namespace, safe="")
            try:
                api_fn(
                    "POST",
                    f"ns/{ns_enc}/document",
                    api_key,
                    {
                        "content": delta,
                        "id": f"agy-{conv_id}",
                        "supportingContext": sm.SUPPORTING_CONTEXT,
                        "metadata": {
                            "sm_source": "antigravity",
                            "sm_client": "antigravity",
                            "sm_scope": "personal",
                            "sm_capture_mode": "automatic",
                            "type": "session_turn",
                            "project": namespace,
                            "sessionId": conv_id,
                            "captureReason": "session_end" if reason in ("USER_CANCELED", "TERMINAL_STEP_TYPE") else "turn_stop",
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        },
                    },
                    timeout=CAPTURE_TIMEOUT_S,
                )
                state["lastCapturedLine"] = new_cursor
            except Exception:  # noqa: BLE001
                # Leave cursor unchanged so the next capture retries this delta.
                pass
        else:
            state["lastCapturedLine"] = new_cursor
    save_state(st_path, state)
    return {"decision": "stop"}


def main() -> int:
    raw = sys.stdin.read()
    if not raw.strip():
        sys.stdout.write("{}\n")
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        sys.stdout.write("{}\n")
        return 0
    event = payload.get("hookEventName", "")
    if event == "PreInvocation":
        out = handle_pre_invocation(payload)
    elif event == "Stop":
        out = handle_stop(payload)
    else:
        out = {}
    sys.stdout.write(json.dumps(out) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
