---
name: formal-verification
description: "Generate or maintain a project-local formal, property-based, or SMT verification skill and check suite (`formal-<area>`) in any language or repository. Invoke manually as `/formal-verification create` or `/formal-verification maintain`."
disable-model-invocation: true
---

# Formal Verification Skill & Check Suite

Generate or maintain a project-local `formal-<area>` skill and its backing verification suite (stateful PBT, SMT, symbolic execution, policy proofs, trace-validated model checking, or escape-hatch provers) so future agents automatically guard high-harm invariants.

This generator/maintainer meta-skill stays **manual-only** (`disable-model-invocation: true`) because it scaffolds verification suites, audits repo diffs, and runs mutation/break proofs. The **generated** project-local `formal-<area>` skill must **omit `disable-model-invocation: true`** so future agents auto-trigger it whenever touching the verified files.

## Mode Router

Read only the reference file matching the requested mode before acting.

| Mode | Trigger | Goal | Read |
|---|---|---|---|
| `create` | `/formal-verification create`, "add formal verification", "create a formal check for this area" | Pick the highest-harm target, select the lowest-drift tool, build the check + permanent negative test + CI hook, generate `formal-<area>/SKILL.md`, and prove it catches a live break | [references/create.md](./references/create.md) |
| `maintain` | `/formal-verification maintain`, "audit/sync the formal check", "update formal verification after refactor" | Audit covered files and new writers since `sync_commit`, separate drift from real bugs, update verification from code, rerun with mutant/break proof | [references/maintain.md](./references/maintain.md) |

## Bundled References & Templates

- [references/tool-router.md](./references/tool-router.md) — question-first, language-agnostic tool selection across PBT, SMT, symbolic execution, policy verification, model checking, and escape hatches.
- [references/guardrails.md](./references/guardrails.md) — anti-reward-hacking rules, role separation, mechanical anti-bypass gates, vacuity/mutation gates, drift elimination, and resource circuit-breakers.
- [assets/generated-skill-template.md](./assets/generated-skill-template.md) — template for generated project-local `formal-<area>/SKILL.md` files.

## Core Contract

Every generated check and `formal-<area>` skill must satisfy all seven rules:

1. **Stay true to the code.** Bind checks to real production code paths, types, or live tables. Map every abstract action and atomicity boundary to explicit `file:line` references using the repository's own nouns.
2. **Prove it can fail.** Ship a committed negative or mutation test (a buggy variant or historical-bug mutant that must fail the check) *and* run a one-time scratch break in the real guarded code before handoff, then revert it.
3. **Keep findings as findings.** Never weaken an invariant, relax a bound, add `sorry`/`assume`/`ensures true`, or silently alter a contract to force green. Report real counterexamples as bugs and escalate suspected spec defects explicitly.
4. **Be honest about bounds and scope.** State finite bounds, timeouts, assumptions, and what the check does *not* cover (e.g., runtime I/O, network partitions, or unmodeled writers).
5. **Write in plain English.** State each invariant, the user harm it prevents, and any counterexample replay steps so a reader can act without learning the formal language.
6. **Keep CI cheap and deterministic.** Pin tool versions, log or pin RNG seeds, set explicit solver timeouts/`rlimit`s, and put fast bounded checks in PR/merge-queue lanes while pushing deep fuzzing or exhaustive runs to nightly lanes.
7. **Eliminate drift mechanically.** Prefer code-as-model execution (PBT, Z3 over live tables, symbolic execution, policy engines, executable statecharts) or CI JSON trace validation against real test runs first; use `sync_commit` audits as the secondary backstop, never the sole defense.

## Native Antigravity Tooling & Safety

| Task | Tool / Agent | Rules |
|---|---|---|
| Repo discovery & parallel per-area diff/writer audits | `invoke_subagent` (`TypeName: "research"`) or `run_workflow` | Read-only; explicitly state `"do not edit files"` and obey `VERIFY-AT-END` (no installs, builds, checkers, or tests inside subagents). |
| Tool installs, running checkers, trace validation, mutant/break proofs | Main coordinator or single verifier (`run_command`) | Strictly serial (`concurrency = 1`) to avoid CPU/memory contention and race conditions on scratch breaks. |
| Project-local destination path | Respect repo conventions first | Check the repo's `AGENTS.md` before writing. Use the repo's tracked skills directory (e.g., `docs/skills/formal-<area>/` if tracked there) or `.agents/skills/formal-<area>/` when no convention exists. Confirm the destination if the repo restricts unsolicited `.md` creation. |
