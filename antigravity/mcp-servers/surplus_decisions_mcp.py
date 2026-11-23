#!/usr/bin/env python3
"""Zero-dependency stdio MCP server exposing the Surplus `decision` tool.

Antigravity counterpart of the `~/.omp/agent/extensions/surplus-decisions` omp
extension. Calls the Surplus Intelligence decisions endpoint
(`https://api.surplusintelligence.ai/v1/decisions`) with GPT-6 Luna (default)
or TypeSafe Jev (`jev-1.13`), reusing `SURPLUS_API_KEY` or the key opencode
stored in `~/.local/share/opencode/auth.json`.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE_URL = "https://api.surplusintelligence.ai/v1/decisions"
DEFAULT_MODEL = os.environ.get("OMP_DECISIONS_MODEL", "").strip() or "gpt-6-luna"
ALLOWED_MODELS = {"auto", "gpt-6-luna", "jev-1.13"}
QUESTION_TYPES = {"noul", "choice", "score"}

TOOL_SCHEMA: dict[str, Any] = {
    "name": "decision",
    "description": (
        "Ask a calibrated decision model (GPT-6 Luna or TypeSafe Jev, via the "
        "Surplus marketplace) typed questions about shared evidence. Returns "
        "probabilities, a single choice, or a rubric score — never free text. "
        "Swap the backend with the `model` param or the OMP_DECISIONS_MODEL env var."
    ),
    "inputSchema": {
        "type": "object",
        "required": ["state", "questions"],
        "properties": {
            "state": {
                "type": "string",
                "description": "Shared evidence/context to evaluate.",
            },
            "questions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["name", "type", "instructions"],
                    "properties": {
                        "name": {"type": "string"},
                        "type": {"type": "string", "enum": ["noul", "choice", "score"]},
                        "instructions": {"type": "string"},
                        "options": {"type": "array", "items": {"type": "string"}},
                        "levels": {"type": "array", "items": {"type": "string"}},
                    },
                },
            },
            "model": {
                "type": "string",
                "description": (
                    "Decision model; omit or pass `auto` to use OMP_DECISIONS_MODEL "
                    "(default gpt-6-luna). One of: gpt-6-luna, jev-1.13."
                ),
            },
        },
    },
}


def is_jev_model(model: str) -> bool:
    m = model.strip()
    return m == "jev" or m.startswith("jev-") or "typesafe" in m


def resolve_surplus_key(auth_path: Path | None = None) -> str:
    env = os.environ.get("SURPLUS_API_KEY", "").strip()
    if env:
        return env
    path = auth_path or (Path.home() / ".local" / "share" / "opencode" / "auth.json")
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
        key = parsed.get("surplus", {}).get("key", "")
        return key.strip() if isinstance(key, str) else ""
    except (OSError, json.JSONDecodeError, AttributeError):
        return ""


def _as_number(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    return None


def _as_number_map(val: Any) -> dict[str, float] | None:
    if not isinstance(val, dict):
        return None
    out = {k: n for k, v in val.items() if isinstance(k, str) and (n := _as_number(v)) is not None}
    return out or None


def _as_string_map(val: Any) -> dict[str, str] | None:
    if not isinstance(val, dict):
        return None
    out = {k: v for k, v in val.items() if isinstance(k, str) and isinstance(v, str)}
    return out or None


def build_jev_questions(questions: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for q in questions:
        qtype = q["type"]
        if qtype == "noul":
            out[q["name"]] = {"type": "noul", "instructions": q["instructions"]}
        elif qtype == "choice":
            out[q["name"]] = {
                "type": "choice",
                "instructions": q["instructions"],
                "criteria": {opt: opt for opt in q["options"]},
            }
        else:
            out[q["name"]] = {
                "type": "score",
                "instructions": q["instructions"],
                "criteria": q["levels"],
            }
    return out


def build_openai_questions(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for q in questions:
        qtype = q["type"]
        if qtype == "noul":
            out.append({"type": "predicate", "name": q["name"], "instructions": q["instructions"]})
        elif qtype == "choice":
            out.append(
                {
                    "type": "choice",
                    "name": q["name"],
                    "instructions": q["instructions"],
                    "choices": [{"value": opt} for opt in q["options"]],
                }
            )
        else:
            out.append(
                {
                    "type": "score",
                    "name": q["name"],
                    "instructions": q["instructions"],
                    "levels": [{"label": lvl} for lvl in q["levels"]],
                }
            )
    return out


def normalize_jev(data: Any, questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    answers = data.get("answers", {}) if isinstance(data, dict) else {}
    if not isinstance(answers, dict):
        answers = {}
    out: list[dict[str, Any]] = []
    for q in questions:
        a = answers.get(q["name"])
        if not isinstance(a, dict) or not a:
            out.append({"name": q["name"], "type": q["type"], "error": "no_answer"})
            continue
        if q["type"] == "noul":
            out.append({"name": q["name"], "type": "noul", "probability": _as_number(a.get("noul"))})
        elif q["type"] == "choice":
            out.append(
                {
                    "name": q["name"],
                    "type": "choice",
                    "choice": a.get("choice") if isinstance(a.get("choice"), str) else None,
                    "probabilities": _as_number_map(a.get("probabilities")),
                    "confidence": _as_number(a.get("confidence")),
                }
            )
        else:
            out.append(
                {
                    "name": q["name"],
                    "type": "score",
                    "score": _as_number(a.get("score")),
                    "probabilities": _as_number_map(a.get("probabilities")),
                    "legend": _as_string_map(a.get("legend")),
                    "confidence": _as_number(a.get("confidence")),
                }
            )
    return out


def normalize_openai(data: Any, questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    arr = data.get("answers", []) if isinstance(data, dict) else []
    if not isinstance(arr, list):
        arr = []
    by_name = {
        item["name"]: item
        for item in arr
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }

    def choice_probs(probs: Any) -> dict[str, float]:
        if not isinstance(probs, list):
            return {}
        res: dict[str, float] = {}
        for item in probs:
            if isinstance(item, dict) and isinstance(item.get("value"), str):
                n = _as_number(item.get("probability"))
                if n is not None:
                    res[item["value"]] = n
        return res

    def score_probs(probs: Any) -> dict[str, float]:
        if not isinstance(probs, list):
            return {}
        res: dict[str, float] = {}
        for item in probs:
            if not isinstance(item, dict):
                continue
            n = _as_number(item.get("probability"))
            if n is None:
                continue
            label = item.get("label") if isinstance(item.get("label"), str) else None
            idx = _as_number(item.get("value"))
            key = label if label is not None else (str(int(idx)) if idx is not None and idx.is_integer() else (str(idx) if idx is not None else None))
            if key:
                res[key] = n
        return res

    out: list[dict[str, Any]] = []
    for i, q in enumerate(questions):
        a = by_name.get(q["name"])
        if a is None and i < len(arr) and isinstance(arr[i], dict):
            a = arr[i]
        if not isinstance(a, dict) or not a:
            out.append({"name": q["name"], "type": q["type"], "error": "no_answer"})
            continue
        if a.get("type") == "refusal":
            out.append({"name": q["name"], "type": q["type"], "refusal": True})
            continue
        if q["type"] == "noul":
            out.append({"name": q["name"], "type": "noul", "probability": _as_number(a.get("probability"))})
        elif q["type"] == "choice":
            out.append(
                {
                    "name": q["name"],
                    "type": "choice",
                    "choice": a.get("choice") if isinstance(a.get("choice"), str) else None,
                    "probabilities": choice_probs(a.get("probabilities")),
                    "confidence": _as_number(a.get("confidence")),
                }
            )
        else:
            out.append(
                {
                    "name": q["name"],
                    "type": "score",
                    "score": _as_number(a.get("score")),
                    "probabilities": score_probs(a.get("probabilities")),
                    "confidence": _as_number(a.get("confidence")),
                }
            )
    return out


def validate_params(params: dict[str, Any]) -> tuple[str, list[dict[str, Any]], str]:
    state = params.get("state")
    if not isinstance(state, str):
        raise ValueError("state must be a string")
    questions = params.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("questions must be a non-empty array")
    raw_model = params.get("model")
    model = raw_model.strip() if isinstance(raw_model, str) and raw_model.strip() and raw_model.strip() != "auto" else DEFAULT_MODEL
    if model not in ALLOWED_MODELS or model == "auto":
        raise ValueError(f"Unknown decision model: {model}")
    for q in questions:
        if not isinstance(q, dict):
            raise ValueError("each question must be an object")
        qtype = q.get("type")
        if qtype not in QUESTION_TYPES:
            raise ValueError(f'Unknown question type "{qtype}" (use noul, choice, score)')
        if not isinstance(q.get("name"), str) or not q["name"]:
            raise ValueError("question name must be a non-empty string")
        if not isinstance(q.get("instructions"), str) or not q["instructions"]:
            raise ValueError(f'question "{q["name"]}" needs instructions')
        if qtype == "choice" and (not isinstance(q.get("options"), list) or not q["options"]):
            raise ValueError(f'choice question "{q["name"]}" needs options')
        if qtype == "score" and (not isinstance(q.get("levels"), list) or not q["levels"]):
            raise ValueError(f'score question "{q["name"]}" needs levels')
    return state, questions, model


def decide(
    state: str,
    questions: list[dict[str, Any]],
    model: str,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    timeout: float = 30.0,
) -> list[dict[str, Any]]:
    url = base_url or os.environ.get("OMP_DECISIONS_BASE_URL", "").strip() or DEFAULT_BASE_URL
    key = (api_key or "").strip() or resolve_surplus_key()
    if not key:
        raise RuntimeError(
            "No Surplus key: set SURPLUS_API_KEY or ensure ~/.local/share/opencode/auth.json has surplus.key"
        )
    jev = is_jev_model(model)
    payload = (
        {"model": model, "state": state, "questions": build_jev_questions(questions)}
        if jev
        else {"model": model, "input": state, "questions": build_openai_questions(questions)}
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "antigravity-surplus-decisions/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(f"decisions {exc.code}: {body[:800]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"decisions network error: {exc.reason}") from exc

    data = json.loads(raw) if raw.strip() else None
    return normalize_jev(data, questions) if jev else normalize_openai(data, questions)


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
                "serverInfo": {"name": "surplus-decisions", "version": "1.0.0"},
            },
        }
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": [TOOL_SCHEMA]}}
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        if name != "decision":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": f"Unknown tool: {name}"},
            }
        try:
            state, questions, model = validate_params(params.get("arguments") or {})
            answers = decide(state, questions, model)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [
                        {"type": "text", "text": json.dumps({"model": model, "answers": answers}, indent=2)}
                    ],
                    "isError": False,
                },
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "content": [{"type": "text", "text": f"decision error: {exc}"}],
                    "isError": True,
                },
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
