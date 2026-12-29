#!/usr/bin/env python3
"""Antigravity PreToolUse + PreInvocation hook enforcing harness policy.

Mirrors omp's `bash.patterns` and `omp/extension` (`spawn-policy.ts` +
`mcp-scope.ts`), plus token-spend model guardrails:
  - Blocks `run_command` calls matching `codegraph init|index|uninit`.
  - Blocks `invoke_subagent` and `run_workflow` calls that try to spawn
    restricted leaf agents (`harness-impl`, `harness-test`, `harness-debug`)
    from anywhere other than `harness-pipeline`.
  - Enforces `task.maxRecursionDepth` (default 3, zero concurrency cap) on
    `invoke_subagent` and `run_workflow`, treating `/teamwork` shell frames
    (`teamwork`, `teamwork_orchestrator`) as transparent so `/teamwork` workers
    also get full recursive fan-out.
  - Keeps read-only agents (`task.readOnlyAgents`) restricted to spawning only
    read-only targets (`task.readOnlySpawnTargets`).
  - Blocks denied model tiers (`models.denyWorkflowTiers`, e.g. `pro`) in
    `run_workflow` scripts.
  - Enforces `/swarm` token-spend guardrails: blocks denied models (`models.deny`,
    e.g. `carbon`) on `add`/`model`. When `requireSwarmModel` is `"coordinator"`,
    only the main coordinator must pass an explicit `model` on `add`, while
    `/swarm` workers spawning helpers may omit `model` to inherit their own.
  - PreInvocation kill-switch: terminates any turn whose active model matches
    `models.deny` (`carbon`).
  - Enforces MCP scoping (`policy.json`) on `call_mcp_tool`, `list_resources`,
    `read_resource` (via `ServerName`) and eager `mcp__*` tools:
      * Main session is unrestricted.
      * Named `opencode-harness` agents follow their explicit `mcp.agents` allowlist.
      * Unlisted subagents (`/swarm` workers, `/teamwork` agents, built-in
        `research`/`self`) may use all dev/read MCP servers; only
        `mcp.mainOnlyServers` (spend/external-write servers) stay main-only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

POLICY_PATH = Path(__file__).resolve().parent.parent / "policy.json"
LOCAL_OVERRIDES_PATH = Path.home() / ".gemini" / "config" / "tier_overrides.json"

_CODEGRAPH_DENY_RE = re.compile(
    r"(?:^|[;&|]\s*|\n\s*|\bexec\s+|\benv\s+(?:\S+=\S+\s+)*)"
    r"(?:/\S*/)?codegraph\s+(?:init|index|uninit)(?:\s|$|[;&|])"
)
_SENDER_RE = re.compile(r"\bsender=([A-Za-z0-9._-]+)")
_MODEL_SETTING_CHANGE_RE = re.compile(
    r"The user changed setting `Model Selection` from .+? to ([^.\n]+)\."
)
_MCP_DISPATCH_TOOLS = {"call_mcp_tool", "list_resources", "read_resource"}

_BUILTIN_TOOLS = {
    "read_file", "edit_file", "write_file", "run_command", "manage_task",
    "search_web", "invoke_subagent", "send_message", "manage_subagents",
    "define_subagent", "run_workflow", "ask_question", "schedule", "swarm",
    "finish", *_MCP_DISPATCH_TOOLS,
}

_TRANSPARENT_DEPTH_AGENTS = {"teamwork", "teamwork_orchestrator"}
# Leaf built-in tools that cannot spawn children never deepen recursion.
_LEAF_NON_RECURSIVE_AGENTS = {"image-generator"}
_MAX_ANCESTOR_HOPS = 20

_AGENT_SIGNATURES: tuple[tuple[str, str], ...] = (
    ("You are the pipeline-runner subagent in a multi-agent harness.", "harness-pipeline"),
    ("You are a research agent in a multi-agent harness.", "harness-research"),
    ("You are the prompt-author subagent in a multi-agent harness.", "harness-prompt"),
    ("You are the implementation subagent in a multi-agent harness.", "harness-impl"),
    ("You are the unit-test subagent in a multi-agent harness.", "harness-test"),
    ("You are the debug subagent in a multi-agent harness.", "harness-debug"),
    ("You are the review subagent in a multi-agent harness.", "harness-review"),
    ("You are the recovery subagent in a multi-agent harness.", "harness-recovery"),
    ("You are a focused code implementation specialist.", "coder"),
    ("You are a deep-reasoning specialist running on a high-capability reasoning model.", "deep-reasoner"),
    ("You are an expert EHR/FHIR integration architect", "ehr-fhir-sync-architect"),
    ("You are a HIPAA/privacy/security controls reviewer", "hipaa-privacy-reviewer"),
    ("You are a senior AI systems architect specializing in home health", "home-health-scribe-architect"),
    ("You are a senior test engineer specializing in AI scribe systems.", "scribe-test-engineer"),
)


def load_policy(path: Path = POLICY_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sanitize_server(name: str) -> str:
    s = re.sub(r"[^a-z0-9_]+", "_", name.lower())
    s = re.sub(r"__+", "_", s)
    return s.strip("_")


def server_of_tool(tool_name: str, args: dict[str, Any], known_servers: list[str]) -> str | None:
    """Return the raw scoped server name owning an MCP call, or None."""
    if tool_name in _MCP_DISPATCH_TOOLS:
        raw = args.get("ServerName") or args.get("serverName") or ""
        if not isinstance(raw, str) or not raw.strip():
            return None
        cand = sanitize_server(raw.strip())
        for server in known_servers:
            if sanitize_server(server) == cand:
                return server
        return None

    if not tool_name or tool_name in _BUILTIN_TOOLS:
        return None
    rest = tool_name
    for prefix in ("mcp__", "mcp_", "mcp:"):
        if rest.startswith(prefix):
            rest = rest[len(prefix):]
            break
    else:
        if "/" not in rest:
            return None

    if "/" in rest:
        cand = sanitize_server(rest.split("/", 1)[0])
        for server in known_servers:
            if sanitize_server(server) == cand:
                return server

    best: str | None = None
    best_len = -1
    rest_norm = rest.lower()
    for server in known_servers:
        for sep in ("_", "__", ":", "/"):
            pref = f"{sanitize_server(server)}{sep}"
            if rest_norm.startswith(pref) and len(pref) > best_len:
                best = server
                best_len = len(pref)
    return best


def check_command_line(command_line: str) -> str | None:
    if _CODEGRAPH_DENY_RE.search(command_line):
        return (
            "Blocked by harness policy: `codegraph init/index/uninit` takes minutes "
            "and ~2.4 GB RAM. Run builds serially via ~/.config/opencode/scripts/codegraph-pilot.sh."
        )
    return None


def _read_first_line(path: Path) -> dict[str, Any] | None:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as fh:
            line = fh.readline().strip()
        if not line:
            return None
        parsed = json.loads(line)
        return parsed if isinstance(parsed, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _brain_root_and_id(transcript_path: Path) -> tuple[Path, str] | None:
    """Given `<brain>/<conv_id>/.system_generated/logs/transcript.jsonl`, return (`<brain>`, `<conv_id>`)."""
    parts = transcript_path.parts
    try:
        sys_idx = parts.index(".system_generated")
    except ValueError:
        return None
    if sys_idx < 2:
        return None
    conv_id = parts[sys_idx - 1]
    brain_root = Path(*parts[: sys_idx - 1])
    return brain_root, conv_id


def _sibling_transcript(transcript_path: Path, conv_id: str) -> Path | None:
    info = _brain_root_and_id(transcript_path)
    if info is None:
        return None
    brain_root, _ = info
    return brain_root / conv_id / ".system_generated" / "logs" / "transcript.jsonl"


def parent_conversation_id(transcript_path: Path) -> str | None:
    first = _read_first_line(transcript_path)
    if not first:
        return None
    if first.get("source") == "SYSTEM" and first.get("type") == "SYSTEM_MESSAGE":
        content = str(first.get("content") or "")
        m = _SENDER_RE.search(content)
        if m:
            return m.group(1)
    return None


def _unquote_arg(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    s = value.strip()
    # Antigravity logs tool_call args as JSON-encoded strings (e.g. "\"harness-pipeline\"").
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded.strip()
        except json.JSONDecodeError:
            pass
    return s


def lookup_agent_type_in_parent(child_id: str, parent_transcript: Path) -> str | None:
    """Find the `TypeName` passed to `invoke_subagent` in the parent transcript that spawned `child_id`."""
    if not child_id or not parent_transcript.is_file():
        return None
    last_planner_step: int | None = None
    last_tool_calls: list[dict[str, Any]] = []
    # Antigravity proto-JSON emits two spaces (`"conversationId":  "<id>"`),
    # whereas compact or standard JSON uses 0 or 1 space.
    conv_id_re = re.compile(rf'"conversationId"\s*:\s*"{re.escape(child_id)}"')
    try:
        with parent_transcript.open("r", encoding="utf-8", errors="ignore") as fh:
            for raw in fh:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    entry = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                if not isinstance(entry, dict):
                    continue
                step_type = entry.get("type")
                if step_type == "PLANNER_RESPONSE" and isinstance(entry.get("tool_calls"), list):
                    last_planner_step = entry.get("step_index")
                    last_tool_calls = [tc for tc in entry["tool_calls"] if isinstance(tc, dict)]
                elif step_type == "GENERIC":
                    content = entry.get("content")
                    if not isinstance(content, str):
                        continue
                    if conv_id_re.search(content):
                        # Exact positional match against the preceding PLANNER_RESPONSE tool_calls.
                        step_idx = entry.get("step_index")
                        if isinstance(step_idx, int) and isinstance(last_planner_step, int):
                            pos = step_idx - last_planner_step - 1
                            if 0 <= pos < len(last_tool_calls):
                                tc = last_tool_calls[pos]
                                if tc.get("name") == "invoke_subagent":
                                    tname = _unquote_arg((tc.get("args") or {}).get("TypeName"))
                                    if tname:
                                        return tname
                        # Fallback if step indices were shifted: find the only invoke_subagent in that turn.
                        invokes = [
                            _unquote_arg((tc.get("args") or {}).get("TypeName"))
                            for tc in last_tool_calls
                            if tc.get("name") == "invoke_subagent"
                        ]
                        invokes = [n for n in invokes if n]
                        if len(set(invokes)) == 1:
                            return invokes[0]
    except OSError:
        return None
    return None


def is_subagent(payload: dict[str, Any]) -> bool:
    if payload.get("isSubagent") is True:
        return True
    for key in ("parentConversationId", "subagentType"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return True
    for key in ("agentName", "agentType"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip() and val.strip() not in ("main", "default"):
            return True
    transcript = payload.get("transcriptPath")
    if isinstance(transcript, str) and transcript:
        if parent_conversation_id(Path(transcript)) is not None:
            return True
    return False


def detect_caller_agent(payload: dict[str, Any]) -> str | None:
    for key in ("agentName", "agentType", "subagentType"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    transcript = payload.get("transcriptPath")
    if isinstance(transcript, str) and transcript:
        path = Path(transcript)
        # Primary: look up this conversation's TypeName in its parent's transcript.
        parent_id = payload.get("parentConversationId") or parent_conversation_id(path)
        conv_id = payload.get("conversationId")
        if not conv_id:
            info = _brain_root_and_id(path)
            conv_id = info[1] if info else None
        if isinstance(parent_id, str) and parent_id and isinstance(conv_id, str) and conv_id:
            parent_path = _sibling_transcript(path, parent_id)
            if parent_path is not None:
                resolved = lookup_agent_type_in_parent(conv_id, parent_path)
                if resolved:
                    return resolved
        # Secondary fallback: inspect transcript text for known prompt signatures.
        try:
            if path.is_file():
                head = path.read_text(encoding="utf-8", errors="ignore")[:32768]
                for sig, name in _AGENT_SIGNATURES:
                    if sig in head:
                        return name
        except OSError:
            pass
    return None


def match_denied_model(model: str, deny_patterns: list[str]) -> str | None:
    lowered = model.strip().lower()
    if not lowered:
        return None
    for pat in deny_patterns:
        p = str(pat).strip().lower()
        if p and p in lowered:
            return str(pat)
    return None


def latest_transcript_model(transcript_path: Path, *, max_tail_bytes: int = 131072) -> str | None:
    """Return the most recent active model from `transcript.jsonl` (USER_SETTINGS_CHANGE or PLANNER_RESPONSE)."""
    if not transcript_path.is_file():
        return None
    try:
        size = transcript_path.stat().st_size
        with transcript_path.open("rb") as fh:
            if size > max_tail_bytes:
                fh.seek(size - max_tail_bytes)
                fh.readline()  # discard partial first line
            lines = fh.read().decode("utf-8", errors="ignore").splitlines()
    except OSError:
        return None

    latest: str | None = None
    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        etype = entry.get("type")
        if etype == "PLANNER_RESPONSE":
            m = entry.get("model")
            if isinstance(m, str) and m.strip():
                latest = m.strip()
        elif etype == "USER_INPUT":
            content = entry.get("content")
            if isinstance(content, str):
                matches = _MODEL_SETTING_CHANGE_RE.findall(content)
                if matches:
                    latest = matches[-1].strip()
    return latest


def evaluate_pre_invocation(payload: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    pol = policy if policy is not None else load_policy()
    models_pol = pol.get("models") or {}
    deny_patterns = list(models_pol.get("deny") or [])
    if not deny_patterns:
        return {}

    raw_model = payload.get("modelName")
    active_model = raw_model.strip() if isinstance(raw_model, str) else ""
    if not active_model or active_model.lower() == "auto":
        transcript = payload.get("transcriptPath")
        if isinstance(transcript, str) and transcript:
            active_model = latest_transcript_model(Path(transcript)) or ""

    matched = match_denied_model(active_model, deny_patterns)
    if matched:
        return {
            "injectSteps": [
                {
                    "errorMessage": {
                        "userMessage": (
                            f"Blocked by harness policy: model '{active_model}' matches denied pattern "
                            f"'{matched}'. Switch to a non-Carbon model (e.g. Neon or Helium) via /model."
                        )
                    }
                }
            ],
            "terminationBehavior": "terminate",
        }
    return {}


def load_tier_overrides(
    models_pol: dict[str, Any],
    *,
    key: str = "tierOverrides",
    local_overrides_path: Path | None = LOCAL_OVERRIDES_PATH,
) -> dict[str, str]:
    """Merge declarative client-side tier overrides from policy.json with optional local JSON.

    Any tier mapped to a non-empty string overrides Antigravity's server-side mapping via
    PreToolUse `overwrite`. A tier omitted (or explicitly set to `null`/empty in the local
    file) falls back cleanly to Antigravity's server-side mapping.
    """
    merged: dict[str, str] = {}
    for k, v in (models_pol.get(key) or {}).items():
        if isinstance(k, str) and isinstance(v, str) and v.strip():
            merged[k.strip()] = v.strip()

    if local_overrides_path is not None and local_overrides_path.is_file():
        try:
            raw = json.loads(local_overrides_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = None
        if isinstance(raw, dict):
            # Support either a flat `{tier: model|null}` map (for `tierOverrides`) or
            # structured `{"tierOverrides": {...}, "swarmOverrides": {...}}`.
            section = raw.get(key) if isinstance(raw.get(key), dict) else (raw if key == "tierOverrides" else None)
            if isinstance(section, dict):
                for k, v in section.items():
                    if not isinstance(k, str):
                        continue
                    tier = k.strip()
                    if v is None or (isinstance(v, str) and not v.strip()):
                        merged.pop(tier, None)
                    elif isinstance(v, str):
                        merged[tier] = v.strip()
    return merged


def resolve_subagent_model(
    args: dict[str, Any],
    models_pol: dict[str, Any],
    *,
    local_overrides_path: Path | None = LOCAL_OVERRIDES_PATH,
) -> tuple[str | None, dict[str, str] | None]:
    """Return `(deny_reason, overwrite_args)` for an `invoke_subagent` call.

    - Explicit denied models (`carbon`, `hydrogen`) are hard-denied.
    - Declared client-side tier overrides (`tierOverrides`) transparently rewrite `Model`
      via `overwrite` (both when the caller passes an abstract tier like `flash` and when
      the caller omits `Model` on a custom agent whose frontmatter tier has an override).
    - If no override is declared for the requested/frontmatter tier, returns `(None, None)`
      so Antigravity's server-side mapping applies unchanged.
    """
    target = str(args.get("TypeName") or args.get("type_name") or "").strip()
    raw_model = args.get("Model") if "Model" in args else args.get("model")
    model = raw_model.strip() if isinstance(raw_model, str) else ""
    deny_patterns = list(models_pol.get("denySubagentModels") or models_pol.get("deny") or [])
    overrides = load_tier_overrides(models_pol, key="tierOverrides", local_overrides_path=local_overrides_path)
    agent_tiers = models_pol.get("agentTiers") or {}

    if model:
        matched = match_denied_model(model, deny_patterns)
        if matched:
            fast_target = overrides.get("flash", "Gemini Helium (High)")
            return (
                f"Blocked by harness policy: invoke_subagent Model='{model}' matches denied pattern "
                f"'{matched}'. Use Model='inherit' (Neon) for reasoning/research or "
                f"Model='{fast_target}' for fast execution.",
                None,
            )
        override = overrides.get(model)
        if override and override != model:
            return None, {"Model": override}
        return None, None

    frontmatter_tier = str(agent_tiers.get(target) or "").strip()
    if frontmatter_tier:
        override = overrides.get(frontmatter_tier)
        if override:
            return None, {"Model": override}
    return None, None


def check_swarm_call(
    args: dict[str, Any],
    models_pol: dict[str, Any],
    *,
    is_worker: bool = False,
    local_overrides_path: Path | None = LOCAL_OVERRIDES_PATH,
) -> tuple[str | None, dict[str, str] | None]:
    action = str(args.get("action") or "").strip().lower()
    if action not in ("add", "model"):
        return None, None
    deny_patterns = list(models_pol.get("denySwarmModels") or models_pol.get("deny") or [])
    swarm_overrides = load_tier_overrides(models_pol, key="swarmOverrides", local_overrides_path=local_overrides_path)
    raw_model = args.get("model")
    model = raw_model.strip() if isinstance(raw_model, str) else ""

    if model:
        override = swarm_overrides.get(model)
        if override and override != model:
            return None, {"model": override}
        matched = match_denied_model(model, deny_patterns)
        if matched:
            return (
                f"Blocked by harness policy: swarm {action} model '{model}' matches denied pattern "
                f"'{matched}'. Call swarm{{action:\"models\"}} and pick the current workhorse (Neon) "
                "or fast (Gemini Helium) model.",
                None,
            )
        return None, None

    req_model = models_pol.get("requireSwarmModel", False)
    require_explicit = (req_model is True) or (req_model == "coordinator" and not is_worker)
    if action == "add" and require_explicit:
        return (
            "Blocked by harness policy: swarm add requires an explicit `model` argument from the "
            "coordinator so workers do not silently default to the coordinator model. Call "
            "swarm{action:\"models\"} once and pass the current fast (Gemini Helium) model for "
            "coding/impl/routine/narrator/monitor workers or workhorse (Neon) model for "
            "research/architecture/reasoning workers.",
            None,
        )
    return None, None


def effective_recursion_depth(payload: dict[str, Any]) -> int:
    """Count effective subagent nesting depth from main (0), treating /teamwork shell frames as transparent."""
    explicit_depth = payload.get("recursionDepth")
    if isinstance(explicit_depth, int) and explicit_depth >= 0:
        return explicit_depth

    transcript = payload.get("transcriptPath")
    if not isinstance(transcript, str) or not transcript:
        if is_subagent(payload):
            caller = detect_caller_agent(payload)
            return 0 if caller in _TRANSPARENT_DEPTH_AGENTS else 1
        return 0

    cur_path = Path(transcript)
    cur_id = payload.get("conversationId")
    if not isinstance(cur_id, str) or not cur_id:
        info = _brain_root_and_id(cur_path)
        cur_id = info[1] if info else ""

    depth = 0
    seen: set[str] = set()
    for hop in range(_MAX_ANCESTOR_HOPS):
        if cur_id:
            if cur_id in seen:
                break
            seen.add(cur_id)
        parent_id = (
            payload.get("parentConversationId")
            if hop == 0 and isinstance(payload.get("parentConversationId"), str) and payload.get("parentConversationId")
            else parent_conversation_id(cur_path)
        )
        if not parent_id:
            break
        parent_path = _sibling_transcript(cur_path, parent_id)
        agent_type = (
            lookup_agent_type_in_parent(cur_id, parent_path)
            if (cur_id and parent_path is not None)
            else None
        )
        if hop == 0 and not agent_type:
            agent_type = detect_caller_agent(payload)
        if agent_type not in _TRANSPARENT_DEPTH_AGENTS:
            depth += 1
        if parent_path is None or not parent_path.is_file():
            break
        cur_path = parent_path
        cur_id = parent_id
    return depth


def check_recursion_depth(payload: dict[str, Any], task_pol: dict[str, Any]) -> str | None:
    max_depth = task_pol.get("maxRecursionDepth")
    if not isinstance(max_depth, int) or max_depth <= 0:
        return None
    depth = effective_recursion_depth(payload)
    if depth >= max_depth:
        return (
            f"Blocked by harness policy: recursion depth limit reached (depth {depth} >= "
            f"maxRecursionDepth {max_depth}). Complete this leaf slice directly instead of "
            "spawning deeper subagents."
        )
    return None


def check_read_only_spawn(caller: str | None, target: str, task_pol: dict[str, Any]) -> str | None:
    read_only_agents = set(task_pol.get("readOnlyAgents") or [])
    if not caller or caller not in read_only_agents:
        return None
    allowed_targets = set(task_pol.get("readOnlySpawnTargets") or [])
    if target not in allowed_targets:
        return (
            f"Blocked by harness policy: read-only agent `{caller}` cannot spawn `{target}`. "
            f"Read-only agents may only fan out read-only subagents ({', '.join(sorted(allowed_targets))})."
        )
    return None


def check_workflow_script(
    script_text: str,
    restricted: dict[str, list[str]],
    caller: str | None,
    *,
    deny_tiers: list[str] | None = None,
    deny_models: list[str] | None = None,
    task_pol: dict[str, Any] | None = None,
) -> str | None:
    for target, allowed_parents in restricted.items():
        if caller in allowed_parents:
            continue
        if re.search(rf"""type_name\s*=\s*['"]{re.escape(target)}['"]""", script_text):
            return (
                f"Blocked by harness policy: `run_workflow` script targets `{target}`, which may only "
                f"be spawned by {', '.join(allowed_parents)} (caller: {caller or 'main'})."
            )
    read_only_agents = set((task_pol or {}).get("readOnlyAgents") or [])
    if caller and caller in read_only_agents:
        allowed_targets = set((task_pol or {}).get("readOnlySpawnTargets") or [])
        agent_calls = list(re.finditer(r"""\bagent\s*\(([^)]*)\)""", script_text, re.S))
        for m in agent_calls:
            call_args = m.group(1)
            tn = re.search(r"""type_name\s*=\s*['"]([^'"]+)['"]""", call_args)
            if not tn:
                return (
                    f"Blocked by harness policy: read-only agent `{caller}` must pass an explicit "
                    f"read-only `type_name=` ({', '.join(sorted(allowed_targets))}) to `agent(...)` in `run_workflow`."
                )
            if tn.group(1) not in allowed_targets:
                return (
                    f"Blocked by harness policy: read-only agent `{caller}` cannot spawn `{tn.group(1)}` "
                    f"in `run_workflow` (allowed: {', '.join(sorted(allowed_targets))})."
                )
    for tier in deny_tiers or []:
        t = str(tier).strip()
        if t and re.search(rf"""\bmodel\s*=\s*['"]{re.escape(t)}['"]""", script_text):
            return (
                f"Blocked by harness policy: `run_workflow` script uses `model=\"{t}\"` (server-mapped). "
                "Use `model=\"inherit\"` for workhorse (Neon) research/reasoning or "
                "`invoke_subagent(..., Model=\"Gemini Helium (High)\")` for fast (Gemini Helium) execution."
            )
    for m in re.finditer(r"""\bmodel\s*=\s*['"]([^'"]+)['"]""", script_text):
        matched = match_denied_model(m.group(1), list(deny_models or []))
        if matched:
            return (
                f"Blocked by harness policy: `run_workflow` script uses `model=\"{m.group(1)}\"` "
                f"(matches denied pattern '{matched}'). Use `model=\"inherit\"` (Neon) or "
                "Gemini Helium instead."
            )
    return None


def evaluate(
    payload: dict[str, Any],
    policy: dict[str, Any] | None = None,
    *,
    local_overrides_path: Path | None = LOCAL_OVERRIDES_PATH,
) -> dict[str, Any]:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {"decision": "allow"}
    tool_name = tool_call.get("name", "")
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        args = {}

    if tool_name == "run_command":
        cmd = args.get("CommandLine") or args.get("command") or ""
        if isinstance(cmd, str):
            reason = check_command_line(cmd)
            if reason:
                return {"decision": "deny", "reason": reason}
        return {"decision": "allow"}

    if tool_name == "swarm":
        pol = policy if policy is not None else load_policy()
        reason, overwrite = check_swarm_call(
            args,
            pol.get("models") or {},
            is_worker=is_subagent(payload),
            local_overrides_path=local_overrides_path,
        )
        if reason:
            return {"decision": "deny", "reason": reason}
        if overwrite:
            return {"decision": "allow", "overwrite": overwrite}
        return {"decision": "allow"}

    if tool_name == "invoke_subagent":
        pol = policy if policy is not None else load_policy()
        task_pol = pol.get("task") or {}
        models_pol = pol.get("models") or {}
        target = args.get("TypeName") or args.get("type_name") or ""
        if not (isinstance(target, str) and target in _LEAF_NON_RECURSIVE_AGENTS):
            depth_reason = check_recursion_depth(payload, task_pol)
            if depth_reason:
                return {"decision": "deny", "reason": depth_reason}
        if isinstance(target, str) and target:
            caller = detect_caller_agent(payload)
            allowed_parents = pol.get("spawn", {}).get(target)
            if allowed_parents is not None and caller not in allowed_parents:
                return {
                    "decision": "deny",
                    "reason": (
                        f"Blocked by harness policy: `{target}` may only be spawned by "
                        f"{', '.join(allowed_parents)} (caller: {caller or 'main'})."
                    ),
                }
            ro_reason = check_read_only_spawn(caller, target, task_pol)
            if ro_reason:
                return {"decision": "deny", "reason": ro_reason}
        model_reason, overwrite = resolve_subagent_model(
            args,
            models_pol,
            local_overrides_path=local_overrides_path,
        )
        if model_reason:
            return {"decision": "deny", "reason": model_reason}
        if overwrite:
            return {"decision": "allow", "overwrite": overwrite}
        return {"decision": "allow"}

    if tool_name == "run_workflow":
        pol = policy if policy is not None else load_policy()
        task_pol = pol.get("task") or {}
        depth_reason = check_recursion_depth(payload, task_pol)
        if depth_reason:
            return {"decision": "deny", "reason": depth_reason}
        restricted = pol.get("spawn", {})
        models_pol = pol.get("models") or {}
        deny_tiers = list(models_pol.get("denyWorkflowTiers") or [])
        deny_models = list(models_pol.get("denyWorkflowModels") or models_pol.get("deny") or [])
        script_text = args.get("Script") or ""
        if not script_text and isinstance(args.get("ScriptPath"), str):
            try:
                script_text = Path(args["ScriptPath"]).read_text(encoding="utf-8", errors="ignore")
            except OSError:
                script_text = ""
        if isinstance(script_text, str) and script_text:
            caller = detect_caller_agent(payload)
            reason = check_workflow_script(
                script_text,
                restricted,
                caller,
                deny_tiers=deny_tiers,
                deny_models=deny_models,
                task_pol=task_pol,
            )
            if reason:
                return {"decision": "deny", "reason": reason}
        return {"decision": "allow"}

    # Per-agent MCP scoping:
    # - Main session is never restricted.
    # - Named opencode-harness agents follow their explicit `mcp.agents` allowlist.
    # - Unlisted subagents (/swarm workers, /teamwork agents, built-in research/self)
    #   may use all dev/read MCP servers; only `mcp.mainOnlyServers` stay main-only.
    if is_subagent(payload):
        pol = policy if policy is not None else load_policy()
        mcp_pol = pol.get("mcp", {})
        server = server_of_tool(tool_name, args, mcp_pol.get("servers", []))
        if server is not None:
            caller = detect_caller_agent(payload)
            agents_map = mcp_pol.get("agents", {})
            if caller and caller in agents_map:
                if server not in agents_map[caller]:
                    return {
                        "decision": "deny",
                        "reason": (
                            f"MCP server '{server}' is not available to the '{caller}' agent "
                            "(harness policy: per-agent MCP allowlist). "
                            "Do it in the orchestrator or use an allowed tool."
                        ),
                    }
            else:
                main_only = set(mcp_pol.get("mainOnlyServers", []))
                if server in main_only:
                    label = caller or "subagent"
                    return {
                        "decision": "deny",
                        "reason": (
                            f"MCP server '{server}' is restricted to the main session "
                            f"and not available to '{label}' "
                            "(harness policy: spend/external-write MCP work stays in the main session)."
                        ),
                    }

    return {"decision": "allow"}


def dispatch(payload: dict[str, Any], policy: dict[str, Any] | None = None) -> dict[str, Any]:
    event = payload.get("hookEventName")
    if event == "PreInvocation" or ("toolCall" not in payload and "invocationNum" in payload):
        return evaluate_pre_invocation(payload, policy)
    return evaluate(payload, policy)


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
    result = dispatch(payload)
    sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
