#!/usr/bin/env python3
"""Zero-dependency stdio MCP server exposing the project-scoped `supermemory` tool.

Antigravity counterpart of the tool registered by `~/.omp/agent/vendor/supermemory`.
Strictly scoped to the projects listed in `SUPERMEMORY_PROJECTS` (default:
`ai-scribe`, `ai-insurance`, including `~/Documents/code/<name>` and
`~/Documents/code/<name>-worktrees/*`), unless `NO_MEMORY=1` is set.

API key resolution order:
  1. `SUPERMEMORY_AGY_API_KEY` env var (if explicitly injected by a wrapper)
  2. macOS Keychain item `supermemory-api-key` for the current `$USER`

Never writes secrets to disk. Never touches Supermemory outside enabled projects.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_API_BASE = "https://api.supermemory.ai"
DEFAULT_PROJECTS = ("ai-scribe", "ai-insurance")
MAX_RECALL = 5
MIN_SIMILARITY = 0.55
MAX_RESULT_CHARS = 300
TOOL_TIMEOUT_S = 10.0

SUPPORTING_CONTEXT = """Shared coding-agent memory for one software repository.

RULES:
- Try to remember things that a human would remember — a teammate recalls decisions and lessons, not what state the working tree was in
- Preserve durable context that helps a coding agent continue the work
- Condense assistant responses into decisions, outcomes, and reusable knowledge
- Keep user preferences and project facts concise and independently understandable

EXTRACT:
- User preferences, accepted decisions, durable workflows, actions, and learnings
- Architecture, conventions, patterns, setup steps, and the decisions behind them

SKIP:
- Transient repo state git already tracks: uncommitted file lists, current branch position, in-flight commit/push status
- Generic assistant suggestions the user did not accept
- Transient command output and low-value implementation chatter
- Granular details that do not help future work"""

_PRIVATE_RE = re.compile(r"<private>[\s\S]*?</private>", re.IGNORECASE)


def strip_private(text: str) -> str:
    return _PRIVATE_RE.sub("", text).strip()


def enabled_projects() -> tuple[str, ...]:
    raw = os.environ.get("SUPERMEMORY_PROJECTS", "").strip()
    if raw:
        return tuple(p.strip() for p in raw.split(",") if p.strip())
    return DEFAULT_PROJECTS


def resolve_namespace(paths: list[str] | None = None, *, home: Path | None = None) -> str | None:
    """Return the Supermemory namespace if any path is inside an enabled project."""
    if os.environ.get("NO_MEMORY", "").strip():
        return None
    base = (home or Path.home()) / "Documents" / "code"
    projects = enabled_projects()
    candidates = [p for p in (paths if paths is not None else [os.getcwd()]) if p]
    for raw in candidates:
        try:
            resolved = str(Path(raw).resolve()) + "/"
        except OSError:
            resolved = str(Path(raw)) + "/"
        for name in projects:
            checkout = f"{base}/{name}/"
            worktrees = f"{base}/{name}-worktrees/"
            if resolved.startswith(checkout) or resolved.startswith(worktrees):
                return name
    # Only fall back to SUPERMEMORY_CONTAINER_TAG when no explicit workspace paths
    # were passed (e.g. stdio MCP spawned with cwd=$HOME inside an `agy()` wrapper
    # started from an enabled project). If paths WERE checked and none matched, do
    # not leak a tag from another project unless cwd itself wasn't an unrelated repo.
    explicit = os.environ.get("SUPERMEMORY_CONTAINER_TAG", "").strip()
    if explicit and paths is None and explicit in projects:
        return explicit
    return None


def resolve_api_key() -> str | None:
    env_key = os.environ.get("SUPERMEMORY_AGY_API_KEY", "").strip()
    if env_key:
        return env_key
    user = os.environ.get("USER", "").strip()
    if not user:
        return None
    try:
        proc = subprocess.run(
            ["security", "find-generic-password", "-a", user, "-s", "supermemory-api-key", "-w"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    key = proc.stdout.strip()
    return key if proc.returncode == 0 and key else None


def api_request(
    method: str,
    path: str,
    api_key: str,
    body: dict[str, Any] | None = None,
    *,
    timeout: float = TOOL_TIMEOUT_S,
    base_url: str | None = None,
) -> Any:
    root = (base_url or os.environ.get("SUPERMEMORY_API_URL", "").strip() or DEFAULT_API_BASE).rstrip("/")
    url = f"{root}/{path.lstrip('/')}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "x-sm-source": "antigravity",
            "User-Agent": "antigravity-supermemory/1.0",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(f"supermemory HTTP {exc.code}: {err_body[:400]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"supermemory network error: {exc.reason}") from exc


def hit_text(hit: dict[str, Any]) -> str:
    val = hit.get("memory")
    if isinstance(val, str) and val:
        return val
    chunk = hit.get("chunk")
    return chunk if isinstance(chunk, str) else ""


def format_hit(hit: dict[str, Any]) -> str:
    clean = re.sub(r"\s+", " ", hit_text(hit)).strip()[:MAX_RESULT_CHARS]
    return f"- ◪ {clean}"


def execute_tool(params: dict[str, Any], *, workspace_paths: list[str] | None = None) -> str:
    mode = params.get("mode")
    if mode not in {"search", "add", "forget"}:
        raise ValueError(f"mode must be one of search, add, forget; got {mode!r}")

    cwd_override = params.get("workspace_path")
    paths = [cwd_override] if isinstance(cwd_override, str) and cwd_override.strip() else workspace_paths
    namespace = resolve_namespace(paths)
    if not namespace:
        return (
            "Supermemory is disabled for this workspace (only enabled inside "
            f"{', '.join(enabled_projects())} checkouts/worktrees, and disabled when NO_MEMORY=1)."
        )
    api_key = resolve_api_key()
    if not api_key:
        raise RuntimeError(
            "Supermemory API key unavailable (expected macOS Keychain item 'supermemory-api-key' or SUPERMEMORY_AGY_API_KEY)."
        )

    ns_enc = urllib.parse.quote(namespace, safe="")
    if mode == "search":
        query = params.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query is required for search")
        resp = api_request(
            "POST",
            f"ns/{ns_enc}/search",
            api_key,
            {
                "query": query.strip(),
                "searchMode": "hybrid",
                "limit": MAX_RECALL,
                "threshold": MIN_SIMILARITY,
            },
        )
        hits = [h for h in resp.get("results", []) if isinstance(h, dict) and hit_text(h)]
        if not hits:
            return "No matching memories."
        lines = []
        for h in hits:
            suffix = f" [id: {h['id']}]" if h.get("memory") and h.get("id") else ""
            lines.append(f"{format_hit(h)}{suffix}")
        return "\n".join(lines)

    if mode == "add":
        raw_content = params.get("content")
        if not isinstance(raw_content, str) or not raw_content.strip():
            raise ValueError("content is required for add")
        content = strip_private(raw_content)
        if not content:
            raise ValueError("Cannot store fully private content")
        scope = "personal" if params.get("scope") == "user" else "project"
        resp = api_request(
            "POST",
            f"ns/{ns_enc}/document",
            api_key,
            {
                "content": content,
                "supportingContext": SUPPORTING_CONTEXT,
                "dreaming": "instant",
                "metadata": {
                    "sm_source": "antigravity",
                    "sm_client": "antigravity",
                    "sm_scope": scope,
                    "sm_capture_mode": "tool",
                    "project": namespace,
                },
            },
        )
        return f"Saved (document {resp.get('id')}, {resp.get('status')})."

    mem_id = params.get("id")
    if not isinstance(mem_id, str) or not mem_id.strip():
        raise ValueError("id is required for forget")
    resp = api_request("DELETE", f"ns/{ns_enc}/memories", api_key, {"ids": [mem_id.strip()]})
    if resp.get("count", 0) == 0:
        errs = "; ".join(e.get("error", "") for e in resp.get("errors", []) if isinstance(e, dict))
        raise RuntimeError(f"Nothing forgotten: {errs or 'id matched no memory'}")
    return "Forgotten."


TOOL_SCHEMA: dict[str, Any] = {
    "name": "supermemory",
    "description": (
        "Search, save, or forget shared team memory for an enabled project "
        "(ai-scribe, ai-insurance). Modes: 'search' (query) finds past decisions, "
        "conventions, and lessons; 'add' (content, optional scope 'project' default "
        "or 'user') saves one self-contained fact with its date and why; 'forget' "
        "(id of a memory hit from a search) removes a wrong or stale memory. "
        "Pass workspace_path when the server's cwd differs from your active repo. "
        "Never save PHI, patient or customer data, database rows, or secrets."
    ),
    "inputSchema": {
        "type": "object",
        "required": ["mode"],
        "properties": {
            "mode": {"type": "string", "enum": ["search", "add", "forget"]},
            "query": {"type": "string", "description": "search: what to look for"},
            "content": {"type": "string", "description": "add: the memory text"},
            "scope": {
                "type": "string",
                "enum": ["project", "user"],
                "description": "add: project (shared, default) or user (personal)",
            },
            "id": {"type": "string", "description": "forget: memory id from a search hit"},
            "workspace_path": {
                "type": "string",
                "description": "Optional active workspace path used to resolve project namespace.",
            },
        },
    },
}


def handle_rpc(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    msg_id = msg.get("id")

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        params = msg.get("params") or {}
        proto = params.get("protocolVersion") or "2024-11-05"
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "supermemory", "version": "1.0.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": [TOOL_SCHEMA]}}
    if method == "tools/call":
        params = msg.get("params") or {}
        if params.get("name") != "supermemory":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": f"Unknown tool: {params.get('name')}"},
            }
        try:
            text = execute_tool(params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": text}], "isError": False},
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"content": [{"type": "text", "text": f"supermemory error: {exc}"}], "isError": True},
            }
    if msg_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        reply = handle_rpc(msg)
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
