#!/usr/bin/env python3
"""Generate the Antigravity config that derives from the opencode/omp sources.

  antigravity/agents/*.md            = agents/*.md, converted to Antigravity
                                       custom subagent format
  antigravity/AGENTS.md              = antigravity/principles.md
                                       + antigravity/routing.md
  antigravity/mcp_config.json        = "mcp" block of opencode.jsonc + local
                                       stdio MCP ports (surplus-decisions,
                                       supermemory)
  antigravity/policy.json            = per-agent MCP scoping + restricted spawn
                                       rules (mirrors omp/extension/policy.json)
  antigravity/settings.fragment.json = `permissions.deny` rules derived from
                                       claude/settings.json
  antigravity/hooks.json             = Antigravity PreToolUse / PreInvocation /
                                       Stop lifecycle hooks

agents/*.md and roles.yaml stay the single sources of truth. Run this after
editing agents/, roles.yaml, antigravity/principles.md, antigravity/routing.md,
opencode.jsonc, or claude/settings.json. `--check` writes nothing and exits 1
when anything is stale, missing, or orphaned.

Mapping (opencode frontmatter + roles.yaml -> Antigravity frontmatter):
  model role in roles.yaml      -> Antigravity model tier (`pro` for
                                   default/reason/review/research/test;
                                   `flash` for impl/structured/task;
                                   `flash_lite` for smol; `inherit` when
                                   unmapped)
  subagent / mainAgent          -> `subagent: true`, `mainAgent: false`
  tools                         -> explicit Antigravity native tool list:
                                   default coding set is
                                   [read_file, edit_file, write_file,
                                    run_command, manage_task, search_web]
    permission.edit: deny       -> removes edit_file, write_file
                                   (harness-recovery keeps write_file so it can
                                   write revised prompts into the scratch dir)
    permission.webfetch: deny   -> removes search_web
    permission.task allow-list  -> adds invoke_subagent, send_message,
                                   manage_subagents, run_workflow; removes
                                   edit_file & write_file for harness-pipeline
                                   ("coordinate, never implement")
    permission.question: deny   -> never grants ask_question
  skills                        -> `skills: [pr-review]` for harness-review
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parent.parent


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_claude_build = _load_module("claude_build", REPO / "claude" / "build.py")
strip_jsonc = _claude_build.strip_jsonc
_agy_mcp = _load_module("antigravity_mcp", REPO / "antigravity" / "mcp.py")
_omp_policy = _load_module("omp_policy", REPO / "omp" / "policy.py")

# Role -> Antigravity subagent model tier.
# Reasoning/research/review/test roles use `inherit` (tracking the main session's
# workhorse model, e.g. Neon today, rather than Google's server-mapped `pro` tier).
# Execution/structured roles use `flash` / `flash_lite` in frontmatter (valid
# Antigravity tier keywords). Client-side overrides declared under
# `antigravity_tier_overrides` in `roles.yaml` are applied transparently by
# `policy_guard.py` via PreToolUse `overwrite` (defaulting to Antigravity's
# server-side mapping whenever no override is declared).
ROLE_TO_TIER: dict[str, str] = {
    "default": "inherit",
    "reason": "inherit",
    "review": "inherit",
    "research": "inherit",
    "test": "inherit",
    "impl": "flash",
    "structured": "flash",
    "task": "flash",
    "smol": "flash_lite",
}

RESTRICTED_SPAWN = {"harness-impl", "harness-test", "harness-debug"}
EXCLUDED_AGENTS: frozenset[str] = frozenset({
    "ehr-fhir-sync-architect",
    "home-health-scribe-architect",
    "hipaa-privacy-reviewer",
    "scribe-test-engineer",
})
MAX_RECURSION_DEPTH = 4
READ_ONLY_AGENTS: tuple[str, ...] = (
    "harness-debug",
    "harness-research",
    "harness-review",
)
READ_ONLY_SPAWN_TARGETS: tuple[str, ...] = (
    "research",
    "harness-research",
    "harness-review",
)
_RECURSIVE_FANOUT_READONLY = (
    "\n## Recursive fan-out\n\n"
    "When an investigation splits into independent modules, files, or questions, "
    "you may recursively fan out multiple parallel read-only subagents via "
    "`invoke_subagent` (`research`, `harness-research`, `harness-review`) "
    "or `run_workflow` up to recursion depth "
    f"{MAX_RECURSION_DEPTH} (no concurrency cap). Never spawn write-capable subagents.\n"
)
_RECURSIVE_FANOUT_WRITE = (
    "\n## Recursive fan-out\n\n"
    "When your task splits into multiple independent slices, recursively fan out "
    "parallel subagents via `invoke_subagent` (`coder`, `research`, `deep-reasoner`, "
    "`self`, etc.) or `run_workflow` up to recursion depth "
    f"{MAX_RECURSION_DEPTH} (no concurrency cap) to finish in optimal time. Assign "
    "concurrent editors disjoint file ownership or `Workspace=\"share\"`/`\"branch\"`, "
    "and obey `VERIFY-AT-END` (subagents never run builds, typechecks, lint, or test suites).\n"
)
# Web-research MCP servers granted to EVERY custom agent so any agent can
# research industry solutions on the web whenever issues arise.
ALWAYS_ALLOWED_MCP_SERVERS: tuple[str, ...] = (
    "brave-search",
    "context7",
)
# Spend-capable / external-write MCP servers kept main-session-only even for
# unlisted subagents (/swarm workers, /teamwork agents, built-in research/self).
# `comfy-cloud` is intentionally excluded so `/teamwork`, `/swarm`, and `self`
# workers can call Comfy Cloud directly (e.g. when AGY image-gen hits HTTP 429).
MAIN_ONLY_MCP_SERVERS: tuple[str, ...] = (
    "cbinsights",
    "cloudflare",
    "figma",
    "google-sheets",
    "recraft",
    "stripe",
    "telnyx",
)
ATTACHED_SKILLS = {"harness-review": ["pr-review"]}
OUTPUT_SCHEMAS = {
    "harness-research": "findings",
    "harness-pipeline": "pipeline-verdict",
    "harness-review": "review-verdict",
    "harness-recovery": "recovery",
}

# Antigravity native tool names.
BASE_TOOLS = ["read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web", "send_message"]
ORCHESTRATION_TOOLS = ["invoke_subagent", "manage_subagents", "run_workflow"]
PERMISSION_TOOLS = {
    "edit": ["edit_file", "write_file"],
    "webfetch": ["search_web"],
    "todowrite": [],
    "question": [],
}
PERMISSION_KEYS = {"task", *PERMISSION_TOOLS}
# harness-pipeline coordinates only; never edits or writes repo code.
AGY_TOOL_DENY = {"harness-pipeline": ["edit_file", "write_file"]}
# harness-recovery writes revised prompt files to the scratch directory, never production code.
AGY_TOOL_KEEP = {"harness-recovery": ["write_file"]}

_IMPL_BLOCK = (
    '   Task(subagent_type: "harness-impl",\n'
    '        prompt: "Prompt: plan/prompts/F0N-<slug>.md")\n'
    "   Save the returned task_id as impl_task_id.\n"
)
_IMPL_RETRY = (
    '     Task(subagent_type: "harness-impl", task_id: impl_task_id,\n'
    '          prompt: "You returned <BLOCKED|empty|partial>. Your scratchpad\n'
    '                   shows: <summary>. Complete only: <remaining items>.")\n'
)
_DEBUG_BLOCK = (
    '   Task(subagent_type: "harness-debug",\n'
    '        prompt: "<symptom + changed files + impl scratchpad path>")\n'
)
_TEST_BLOCK = (
    '   Task(subagent_type: "harness-test",\n'
    '        prompt: "Finding: F0N — <title>\n'
    "                 Changed files: <list from impl output>\n"
    "                 Write tests that fail on pre-fix code and pass now.\n"
    "                 Do NOT run them. Report each test with its\n"
    '                 fail-pre/pass-post argument from the diff.")\n'
)

BODY_SUBS = [
    (
        _IMPL_BLOCK,
        '   invoke_subagent(TypeName: "harness-impl", Role: "Impl F0N",\n'
        '                   Prompt: "Prompt: <scratch>/prompts/F0N-<slug>.md")\n'
        "   Record the returned conversationId as impl_conversation_id.\n",
    ),
    (
        _IMPL_RETRY,
        "     send_message(Recipient: impl_conversation_id,\n"
        '                  Message: "Your previous attempt returned <BLOCKED|empty|partial>.\n'
        "                            What failed: <summary>.\n"
        '                            Complete only: <remaining items>.")\n'
        "     Wait for its reply notification (never poll in a loop).\n",
    ),
    (
        _DEBUG_BLOCK,
        '   invoke_subagent(TypeName: "harness-debug", Role: "Debug F0N",\n'
        '                   Prompt: "<symptom + changed files + impl_conversation_id>")\n',
    ),
    (
        _TEST_BLOCK,
        '   invoke_subagent(TypeName: "harness-test", Role: "Test F0N",\n'
        '                   Prompt: "Finding: F0N — <title>\n'
        "                            Changed files: <list from impl output>\n"
        "                            Write tests that fail on pre-fix code and pass now.\n"
        "                            Do NOT run them. Report each test with its\n"
        '                            fail-pre/pass-post argument from the diff.")\n',
    ),
    ("Record every `task_id` you receive.", "Record every `conversationId` you receive."),
    ("via `task_id`", "via `send_message` to your conversationId"),
    ("via task_id resumption", "via `send_message` to the saved conversationId"),
    ("(task_id resumption)", "(`send_message` to the saved conversationId)"),
    ("using the saved task_id", "via `send_message` to its saved conversationId"),
    ("Use task_id resumption", "Use `send_message` to the saved conversationId"),
    ("the Task tool", "the `invoke_subagent` tool"),
    ("`~/.config/opencode/skills/pr-review/scripts/`", "`~/.gemini/config/skills/pr-review/scripts/`"),
    ("~/.config/opencode/skills", "~/.gemini/config/skills"),
    ("run read-only Bash", "run read-only commands via `run_command`"),
    ("Use Glob and Grep", "Use `read_file` and read-only `run_command` (`rg`/`find`)"),
    ("Use Grep for symbol lookups", "Use read-only `run_command` (`rg`) for symbol lookups"),
]

_TRANSCRIPT = (
    "Your conversation transcript (`transcript.jsonl` in the conversation log "
    "directory) is your working memory; the orchestrator and recovery agent audit "
    "it by your `conversationId`. State what you read, what you tried, and why in "
    "your messages as you go so a recovery agent can pick up cleanly."
)


def _finish_json(schema_name: str) -> str:
    return (
        f"Your output schema is `~/.gemini/config/skills/create-harness/schemas/{schema_name}.schema.json`. "
        "When invoked inside `run_workflow` with that schema, return matching JSON via the `finish` tool. "
        "When invoked via `invoke_subagent`, return the JSON matching that schema directly with no extra prose. "
        "The report templates below describe the content to put in the matching schema fields; do not emit them as prose."
    )


WORKING_MEMORY = {
    "harness-impl": _TRANSCRIPT,
    "harness-test": _TRANSCRIPT,
    "harness-debug": _TRANSCRIPT,
    "harness-prompt": _TRANSCRIPT,
    "harness-research": f"{_TRANSCRIPT}\n\n{_finish_json(OUTPUT_SCHEMAS['harness-research'])}",
    "harness-review": f"{_TRANSCRIPT}\n\n{_finish_json(OUTPUT_SCHEMAS['harness-review'])}",
    "harness-pipeline": (
        f"{_TRANSCRIPT} The audit trail (gate transitions, retry decisions, child "
        f"conversationIds) goes into your verdict, not a repo file.\n\n{_finish_json(OUTPUT_SCHEMAS['harness-pipeline'])}"
    ),
    "harness-recovery": (
        "The parent passes the failed subagent's `conversationId` (and transcript "
        "path under `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl`). "
        "**Read its transcript first**; its reasoning, decisions, and last actions "
        f"are your primary diagnostic input. Your own transcript is your working memory.\n\n{_finish_json(OUTPUT_SCHEMAS['harness-recovery'])}"
    ),
}

_SCRATCH_SECTION = re.compile(r"## Scratchpad protocol\n.*?(?=\n## )", re.S)
_SCRATCH_LINE = re.compile(r"\n*[ \t]*(?:Failed agent scratchpad|Scratchpad): plan/scratch/[^\n]*\n")

AGENT_SUBS: dict[str, list[tuple[str, str]]] = {
    "harness-impl": [
        ("The path to a single `plan/prompts/F0N-<slug>.md`.", "The path to a single `<scratch>/prompts/F0N-<slug>.md`."),
    ],
    "harness-prompt": [
        ("The output path (`plan/prompts/F0N-<slug>.md`).", "The output path (`<scratch>/prompts/F0N-<slug>.md`)."),
        ("Generate the prompt at `plan/prompts/F0N-<slug>.md`", "Generate the prompt at `<scratch>/prompts/F0N-<slug>.md`"),
        ("Created prompt: plan/prompts/F01-medasr-on-demand-download.md", "Created prompt: <scratch>/prompts/F01-medasr-on-demand-download.md"),
        ("Return a brief summary (do not re-paste the full prompt):", "Return the `<scratch>/prompts/F0N-<slug>.md` path you wrote and a brief summary (do not re-paste the full prompt):"),
    ],
    "harness-pipeline": [
        (
            "This is enforced by convention, not by permissions: you technically retain edit tools because denying them at the agent level would risk propagating the deny into your `harness-impl` children. Do not exploit that.",
            "Your tool list intentionally omits `edit_file` and `write_file`; `run_command` must stay read-only (`git diff`, `git status`, `git show`). Only spawn `harness-impl`, `harness-test`, and `harness-debug`.",
        ),
        (
            "and write **only** inside `plan/` (your scratchpad and report fragments).",
            "and never edit files; communicate with children via `invoke_subagent` and `send_message`.",
        ),
        ("The path to `plan/prompts/F0N-<slug>.md`.", "The path to `<scratch>/prompts/F0N-<slug>.md`."),
        (
            "…or a **resume** (you are being warm-retried via `task_id`), which means one\nof:",
            "…or a **re-spawn** after a failed or NEEDS_FIX run: your prompt carries the prior failure or the review items, which means one\nof:",
        ),
        ("continue from\n  your scratchpad.", "continue from\n  the failure described in your prompt."),
        (
            "with the\n   impl scratchpad path. Do NOT invoke",
            "with the\n   impl conversationId (the orchestrator audits its transcript). Do NOT invoke",
        ),
        ("Record it in your scratchpad under `Spillover` and report it upward", "Record it under `spillover` in your verdict and report it upward"),
        (
            "    - plan/scratch/pipeline-F0N-<uuid>.md\n    - plan/scratch/impl-F0N-<uuid>.md\n",
            "    - impl conversationId: <impl_conversation_id>\n",
        ),
        ("  Scratchpads:\n", "  Child conversation IDs:\n"),
    ],
    "harness-research": [
        (
            "## Allowed writes\n\n- `plan/scratch/<role>-<scope>-<uuid>.md` — your scratchpad\n- `plan/findings/research-<area>.md` — your structured output\n\nNEVER edit code outside `plan/`.",
            "## Allowed writes\n\nNone. You do not write files: your structured output is the findings JSON you return.",
        ),
        ("- The path to write your findings file to (e.g. `plan/findings/research-<scope>.md`).\n", ""),
        ("write one filled-in copy of the template into your findings file.", "add one entry shaped like the template to your findings JSON array."),
        (
            "When done, close your scratchpad with `Status: DONE` and return the findings file path.",
            "When done, return the findings JSON. Do not return a file path.",
        ),
    ],
    "harness-recovery": [
        ("- The failed role and its return text (or the timeout signal).", "- The failed role, its conversationId (and transcript path), and its return text (or the timeout signal)."),
        (
            "Save the revised prompt to `plan/prompts/F0N.recovery-N.md` (incrementing N if multiple recovery attempts). Then return a brief report:",
            "Save the revised prompt to `<scratch>/prompts/F0N.recovery-N.md` (incrementing N if multiple recovery attempts). Then report these fields in your JSON output:",
        ),
        ("plan/prompts/F0N.recovery-N.md\n\n## Failure-budget", "<scratch>/prompts/F0N.recovery-N.md\n\n## Failure-budget"),
    ],
    "harness-review": [
        (
            "3. Run `ensure_installed.py` to verify PR-Agent is available:\n   ```bash\n   python \"$PR_REVIEW_SCRIPTS/ensure_installed.py\"\n   ```\n4. Run the review against the local branch diff:\n   ```bash\n   python \"$PR_REVIEW_SCRIPTS/run_review.py\" \\\n     --local \\\n     --command review \\\n     --extra-instructions \"<any domain-specific focus from parent>\"\n   ```\n5. Parse the output into structured findings:\n   ```bash\n   python \"$PR_REVIEW_SCRIPTS/parse_output.py\" --format json\n   ```",
            "3. Run `ensure_installed.py` to verify PR-Agent is available:\n   ```bash\n   python3 \"$PR_REVIEW_SCRIPTS/ensure_installed.py\"\n   ```\n4. Run PR-Agent against the wave's PR URL (or `--local` if reviewing a local branch) with `CONFIG__MAX_MODEL_TOKENS=400000` and pipe into `parse_output.py`:\n   ```bash\n   CONFIG__MAX_MODEL_TOKENS=400000 python3 \"$PR_REVIEW_SCRIPTS/run_review.py\" \\\n     --pr-url \"<PR URL>\" \\\n     --command review \\\n     --extra-instructions \"<any domain-specific focus from parent>\" \\\n     | python3 \"$PR_REVIEW_SCRIPTS/parse_output.py\" --format json\n   ```\n   (Use `--local` in place of `--pr-url \"<PR URL>\"` when running outside a GitHub PR.)\n5. Confirm the focus files from the wave were included in the reviewed diff.",
        ),
        (
            "- `PASS` — zero blocking findings. Proceed to harness-test.\n- `NEEDS_FIX` — one or more blocking findings. Route back to\n  harness-impl with the blocking findings as context. The orchestrator\n  should spawn a fresh impl with the findings appended to the prompt.",
            "- `PASS` — zero blocking findings. Wave review passes.\n- `NEEDS_FIX` — one or more blocking findings. The orchestrator routes\n  blocking findings back to a fresh `harness-pipeline` runner for each affected finding.",
        ),
    ],
}

DESCRIPTION_SUBS: dict[str, list[tuple[str, str]]] = {
    "harness-impl": [
        ("(plan/prompts/F0N-*.md)", "(<scratch>/prompts/F0N-*.md)"),
        ("Supports warm retry via task_id resumption when", "Supports warm retry via send_message to its conversationId when"),
        ("plan/prompts/F01-medasr-on-demand-download.md.", "<scratch>/prompts/F01-medasr-on-demand-download.md."),
        ("Your scratchpad shows you completed the refactor", "Your last report says you completed the refactor"),
        ("using the saved task_id to continue", "via send_message to its saved conversationId to continue"),
        ("Use task_id resumption for a warm retry", "Use send_message to the saved conversationId for a warm retry"),
    ],
    "harness-prompt": [
        ("findings.md and produces", "the Phase 1 findings JSON and produces"),
        ("plan/prompts/F0N-<slug>.md. The prompt must", "<scratch>/prompts/F0N-<slug>.md. The prompt must"),
    ],
    "harness-pipeline": [("from plan/prompts/F01-medasr", "from <scratch>/prompts/F01-medasr")],
    "harness-review": [
        (
            "After the implementation subagent ships a diff, this agent runs PR-Agent to review the changes before tests are written. Use as a code quality gate between harness-impl and harness-test.",
            "Wave-level review gate. After a wave's pipeline runners merge their diffs, this agent runs PR-Agent over the wave PR to review all changes at once.",
        ),
    ],
    "harness-debug": [
        (
            "Use when the implementation subagent reports a blocker that needs investigation, or when verification reveals an unexpected behaviour after an impl diff.",
            "Use when the implementation subagent reports a blocker that needs investigation. Only harness-pipeline spawns this agent.",
        ),
        (
            """\n- <example>
  Context: Manual smoke test reveals unexpected behaviour in a feature the harness just fixed.
  user: "After F02's fix, the API returns 500 on large payloads — was fine before."
  assistant: "I'm going to use the harness-debug agent to trace the regression to a root cause."
  <commentary>
  An unexpected regression appeared after a harness fix. Use harness-debug to produce a diagnostic the orchestrator can route to a fresh impl agent or recovery.
  </commentary>
  </example>""",
            "",
        ),
    ],
}

LEFTOVER = re.compile(r".*(?:Task\(|task_id|subagent_type|SendMessage|opencode|todowrite|Agent tool|(?i:scratchpad)|plan/).*")


def apply_anchored(text: str, subs: list[tuple[str, str]], source: str) -> str:
    for old, new in subs:
        if old not in text:
            raise SystemExit(f"{source}: rewrite anchor missing, update antigravity/build.py: {old!r}")
        text = text.replace(old, new)
    return text


def rewrite_body(
    text: str,
    source: str,
    agent: str | None = None,
    subs: dict[str, list[tuple[str, str]]] | None = None,
) -> str:
    if agent in WORKING_MEMORY:
        text, count = _SCRATCH_SECTION.subn(lambda _: f"## Working memory\n\n{WORKING_MEMORY[agent]}\n", text)
        if count > 1:
            raise SystemExit(f"{source}: more than one Scratchpad protocol section")
    if agent is not None and subs is not None and agent in subs:
        text = apply_anchored(text, subs[agent], source)
    text = _SCRATCH_LINE.sub("\n", text)
    for old, new in BODY_SUBS:
        text = text.replace(old, new)
    leftovers = LEFTOVER.findall(text)
    if leftovers:
        raise SystemExit(f"{source}: opencode-specific text left after rewrite: {leftovers}")
    return text


def block_scalar(key: str, value: str) -> str:
    lines = value.rstrip("\n").split("\n")
    return f"{key}: |-\n" + "\n".join(f"  {line}" if line else "" for line in lines) + "\n"


def load_roles(repo: Path) -> dict[str, Any]:
    roles = yaml.safe_load((repo / "roles.yaml").read_text(encoding="utf-8"))
    declared = set(roles["roles"])
    for agent, role in sorted(roles["agents"].items()):
        if role not in declared:
            raise SystemExit(f"roles.yaml: agent {agent!r} maps to undefined role {role!r}")
        if role not in ROLE_TO_TIER:
            raise SystemExit(f"antigravity/build.py: no Antigravity tier mapping for role {role!r}")
    return roles


def spawn_list(name: str, task: Any) -> list[str]:
    if task is None or task == "deny":
        return []
    if not isinstance(task, dict) or "*" not in task or task["*"] != "deny":
        raise SystemExit(f"agents/{name}.md: unexpected permission.task {task!r}")
    allowed = [agent for agent, verdict in task.items() if agent != "*"]
    for agent in allowed:
        if task[agent] != "allow":
            raise SystemExit(f"agents/{name}.md: permission.task.{agent} must be 'allow', got {task[agent]!r}")
    return allowed


def tool_list(name: str, perm: dict[str, Any], spawns: list[str]) -> list[str]:
    removed: set[str] = set(AGY_TOOL_DENY.get(name, []))
    for key, verdict in perm.items():
        if key not in PERMISSION_KEYS:
            raise SystemExit(f"agents/{name}.md: unsupported permission key {key!r}")
        if key == "task":
            continue
        if verdict != "deny":
            raise SystemExit(f"agents/{name}.md: permission.{key} must be 'deny', got {verdict!r}")
        removed.update(PERMISSION_TOOLS[key])
    removed -= set(AGY_TOOL_KEEP.get(name, []))
    tools = [t for t in BASE_TOOLS if t not in removed]
    # Every custom subagent gets orchestration tools so it can recursively fan out
    # parallel subagents up to `MAX_RECURSION_DEPTH` (enforced by policy_guard.py).
    tools.extend(ORCHESTRATION_TOOLS)
    return tools


def parse_agent(src: Path) -> tuple[dict[str, Any], str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", src.read_text(encoding="utf-8"), re.S)
    if not m:
        raise SystemExit(f"{src}: no frontmatter")
    return yaml.safe_load(m.group(1)), m.group(2)


def convert(src: Path, fm: dict[str, Any], body: str, roles: dict[str, Any], repo: Path) -> str:
    name = src.stem
    if "permission" not in fm:
        raise SystemExit(f"{src}: frontmatter has no `permission` block")
    perm = fm["permission"]
    spawns = spawn_list(name, perm.get("task"))
    tools = tool_list(name, perm, spawns)
    role = roles["agents"].get(name)
    model = ROLE_TO_TIER[role] if role else "inherit"

    for skill in ATTACHED_SKILLS.get(name, []):
        if not (repo / "skills" / skill / "SKILL.md").is_file():
            raise SystemExit(f"{name}: attached skill {skill!r} has no skills/{skill}/SKILL.md")

    header = (
        f"# GENERATED by antigravity/build.py from agents/{name}.md.\n"
        f"# Edit that file (or roles.yaml), then re-run the script.\n"
        f"name: {name}\n"
        + block_scalar("description", rewrite_body(fm["description"], f"agents/{name}.md description", name, DESCRIPTION_SUBS))
        + "subagent: true\n"
        + "mainAgent: false\n"
        + f"model: {model}\n"
        + f"tools: [{', '.join(tools)}]\n"
    )
    if name in ATTACHED_SKILLS:
        header += f"skills: [{', '.join(ATTACHED_SKILLS[name])}]\n"

    rewritten = rewrite_body(body, f"agents/{name}.md body", name, AGENT_SUBS)
    if name != "harness-pipeline":
        fanout_note = _RECURSIVE_FANOUT_READONLY if name in READ_ONLY_AGENTS else _RECURSIVE_FANOUT_WRITE
        rewritten = rewritten.rstrip("\n") + "\n" + fanout_note
    return f"---\n{header}---\n{rewritten}"


def render_agents_md(repo: Path) -> str:
    principles = (repo / "antigravity" / "principles.md").read_text(encoding="utf-8").rstrip("\n")
    routing = (repo / "antigravity" / "routing.md").read_text(encoding="utf-8")
    header = (
        "<!-- GENERATED by antigravity/build.py from antigravity/principles.md\n"
        "     + antigravity/routing.md. Edit those, then re-run. -->\n\n"
    )
    combined = f"{header}{principles}\n\n{routing}"
    if len(combined.encode("utf-8")) > 24000:
        raise SystemExit(
            f"antigravity/AGENTS.md exceeds Antigravity's 24 KB per-file rule limit ({len(combined.encode('utf-8'))} bytes)"
        )
    return combined


def render_mcp(repo: Path) -> str:
    config = json.loads(strip_jsonc((repo / "opencode.jsonc").read_text(encoding="utf-8")))
    return json.dumps(_agy_mcp.convert(config["mcp"]), indent=2) + "\n"


def render_policy(repo: Path, parsed: dict[Path, tuple[dict[str, Any], str]]) -> str:
    config = json.loads(strip_jsonc((repo / "opencode.jsonc").read_text(encoding="utf-8")))
    spawns = {src.stem: spawn_list(src.stem, fm["permission"].get("task")) for src, (fm, _) in parsed.items()}
    base = json.loads(_omp_policy.render_policy(config, {src.stem: fm for src, (fm, _) in parsed.items()}, spawns, RESTRICTED_SPAWN))
    # Grant web-research MCP servers (`brave-search`, `context7`) to every agent
    # and strip excluded healthcare agents.
    base["mcp"]["agents"] = {
        agent_name: sorted(set(allowed) | set(ALWAYS_ALLOWED_MCP_SERVERS))
        for agent_name, allowed in base["mcp"]["agents"].items()
        if agent_name not in EXCLUDED_AGENTS
    }
    # Unlisted subagents (/swarm workers, /teamwork agents, built-in research/self)
    # may use all dev/read MCP servers; only spend/external-write servers stay main-only.
    base["mcp"]["mainOnlyServers"] = list(MAIN_ONLY_MCP_SERVERS)
    # Allow recursive subagent fan-out up to MAX_RECURSION_DEPTH (4) with no
    # concurrency/agent-count cap; keep read-only agents restricted to read-only children.
    base["task"] = {
        "maxRecursionDepth": MAX_RECURSION_DEPTH,
        "readOnlyAgents": list(READ_ONLY_AGENTS),
        "readOnlySpawnTargets": list(READ_ONLY_SPAWN_TARGETS),
    }
    roles_doc = load_roles(repo)
    roles_agents = roles_doc["agents"]
    agent_tiers = {
        src.stem: ROLE_TO_TIER.get(roles_agents.get(src.stem, ""), "inherit")
        for src in sorted(parsed)
        if src.stem not in EXCLUDED_AGENTS
    }
    overrides_path = repo / "antigravity" / "tier_overrides.json"
    overrides_doc = json.loads(overrides_path.read_text(encoding="utf-8")) if overrides_path.is_file() else {}
    tier_overrides = {
        str(k): str(v)
        for k, v in (overrides_doc.get("tierOverrides") or {}).items()
        if isinstance(v, str) and v.strip()
    }
    swarm_overrides = {
        str(k): str(v)
        for k, v in (overrides_doc.get("swarmOverrides") or {}).items()
        if isinstance(v, str) and v.strip()
    }
    base["models"] = {
        "deny": ["carbon"],
        "denySubagentModels": ["carbon", "hydrogen"],
        "agentTiers": agent_tiers,
        "tierOverrides": tier_overrides,
        "swarmOverrides": swarm_overrides,
        "requireSwarmModel": "coordinator",
        "denySwarmModels": ["carbon", "hydrogen"],
        "denyWorkflowTiers": ["pro"],
        "denyWorkflowModels": ["carbon", "hydrogen"],
    }
    return json.dumps(base, indent=2, sort_keys=False) + "\n"


def render_settings_fragment(repo: Path) -> str:
    settings = json.loads((repo / "claude" / "settings.json").read_text(encoding="utf-8"))
    deny_rules: list[str] = []
    for entry in settings["permissions"]["deny"]:
        m = re.fullmatch(r"Bash\(([^*()]+?)( \*)?\)", entry)
        if not m:
            raise SystemExit(f"claude/settings.json: deny entry {entry!r} cannot be translated to Antigravity command(...) rule")
        deny_rules.append(f"command({m.group(1)}{' *' if m.group(2) else ''})")
    # `showThinking: false` mirrors `hideThinkingBlock: true` in ~/.omp/agent/config.yml.
    return json.dumps({"showThinking": False, "permissions": {"deny": deny_rules}}, indent=2) + "\n"


def render_hooks() -> str:
    hooks = {
        "harness-policy-guard": {
            "PreToolUse": [
                {
                    "matcher": "run_command|invoke_subagent|run_workflow|swarm|call_mcp_tool|list_resources|read_resource|mcp.*",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "python3 antigravity/hooks/policy_guard.py",
                            "timeout": 10,
                        }
                    ],
                }
            ],
            "PreInvocation": [
                {
                    "type": "command",
                    "command": "python3 antigravity/hooks/policy_guard.py",
                    "timeout": 10,
                }
            ],
        },
        "harness-supermemory": {
            "PreInvocation": [
                {
                    "type": "command",
                    "command": "python3 antigravity/hooks/supermemory_hook.py",
                    "timeout": 10,
                }
            ],
            "Stop": [
                {
                    "type": "command",
                    "command": "python3 antigravity/hooks/supermemory_hook.py",
                    "timeout": 20,
                }
            ],
        },
    }
    return json.dumps(hooks, indent=2) + "\n"


def render_all(repo: Path = REPO) -> dict[Path, str]:
    roles = load_roles(repo)
    parsed = {
        src: parse_agent(src)
        for src in sorted((repo / "agents").glob("*.md"))
        if src.stem not in EXCLUDED_AGENTS
    }
    agy = repo / "antigravity"
    outputs: dict[Path, str] = {
        agy / "AGENTS.md": render_agents_md(repo),
        agy / "mcp_config.json": render_mcp(repo),
        agy / "policy.json": render_policy(repo, parsed),
        agy / "settings.fragment.json": render_settings_fragment(repo),
        agy / "hooks.json": render_hooks(),
    }
    for src, (fm, body) in parsed.items():
        out = convert(src, fm, body, roles, repo)
        yaml.safe_load(out.split("---\n")[1])  # frontmatter must parse
        outputs[agy / "agents" / src.name] = out
    return outputs


def problems(outputs: dict[Path, str], repo: Path) -> list[str]:
    found: list[str] = []
    for path, text in outputs.items():
        rel = path.relative_to(repo)
        if not path.exists():
            found.append(f"missing {rel}")
        elif path.read_text(encoding="utf-8") != text:
            found.append(f"stale {rel}")
    agents_dir = repo / "antigravity" / "agents"
    if agents_dir.is_dir():
        found += [f"orphan {p.relative_to(repo)}" for p in sorted(agents_dir.glob("*.md")) if p not in outputs]
    return found


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in ([], ["--check"]):
        raise SystemExit(f"usage: antigravity/build.py [--check], got {args}")
    outputs = render_all(repo)
    if args == ["--check"]:
        found = problems(outputs, repo)
        if found:
            print("antigravity output out of date, run `python3 antigravity/build.py`:\n  " + "\n  ".join(found))
            return 1
        return 0
    agents_dir = repo / "antigravity" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    for stale in sorted(agents_dir.glob("*.md")):
        if stale not in outputs:
            stale.unlink()
            print(f"removed {stale.name} (no longer in agents/)")
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    agent_count = sum(1 for path in outputs if path.parent == agents_dir)
    print(
        "generated antigravity/AGENTS.md, antigravity/mcp_config.json, "
        "antigravity/policy.json, antigravity/settings.fragment.json, "
        f"antigravity/hooks.json and {agent_count} agents in antigravity/agents/"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
