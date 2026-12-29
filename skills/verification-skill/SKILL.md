---
name: verification-skill
description: "Generate or maintain a project-local verification skill and user-POV feature map (`verify-<app>`) that drives the real app and proves behavior. Invoke manually as `/verification-skill create` or `/verification-skill maintain`."
disable-model-invocation: true
---

# Verification Skill & Feature Map

Generate or maintain a project-local `verify-<app>` skill that teaches future agents how to launch the real app, verify health (`doctor`), drive every user-facing feature from a user's point of view, capture surviving proof artifacts, and clean up safely.

This generator/maintainer skill stays **manual-only** (`disable-model-invocation: true`) because it scaffolds or audits repo files and runs live verification passes. The **generated** `verify-<app>` skill should be **auto-triggerable** (omit `disable-model-invocation: true`) so agents automatically load the relevant `features/<area>.md` file mid-task when fixing bugs, building features, or running QA.

## Mode Router

Read only the reference file matching the requested mode before acting.

| Mode | Trigger | Goal | Read |
|---|---|---|---|
| `create` | `/verification-skill create`, "create a verification skill", "generate a feature map for this repo" | Interview the repo, generate `verify-<app>/SKILL.md` + user-POV `features/` map, prove it end-to-end once | [references/create.md](./references/create.md) |
| `maintain` | `/verification-skill maintain`, "audit/update the verify skill", "sync the feature map" | Parallel read-only source audit per feature + one serial live pass; ship at most one PR of proven doc/harness fixes | [references/maintain.md](./references/maintain.md) |

Reference layout and entry style: [references/feature-map-example/README.md](./references/feature-map-example/README.md) (with [create-note.md](./references/feature-map-example/create-note.md) and [search.md](./references/feature-map-example/search.md)).

## Shared Feature-Map Contract

Write the generated skill and feature map for a cold agent mid-task, not as a human wiki. Keep implementation internals out of the map; name only user paths, stable handles, required state, exact commands, and observable proof.

Every feature file under `features/<area>.md` begins with an H1 title and one sentence describing user-visible behavior, followed by **four H2 sections in this exact order**:

1. `Sub-features` — short kebab IDs with one line per user-visible behavior.
2. `How to get to it (user POV)` — every user entry point (buttons, routes, chords, CLI commands, deep links).
3. `Driving it with <harness>` — starts with `Preconditions:`, then labeled bullets pairing each user action with a literal command and observable result.
4. `Gotchas` — traps that waste or invalidate a run (focus context, debounce waits, auth/role/flag prerequisites, cleanup rules).

Split a feature file when a section starts needing its own preconditions or setup state. For broad regression sweeps, `features/README.md` defines the top-to-bottom order and ends with cross-surface journeys when applicable.

## Shared Proof Standards

- Exercise the real user path (browser/CDP, mobile simulator, PTY/CLI, or live HTTP), never internal setters or test-only shortcuts.
- Capture both the action and the resulting observable state (ARIA snapshot + screenshot, CLI stdout/stderr/exit code, or read-only second view proving persistence/side effects).
- Prefer stable handles (ARIA roles/accessible names, routes, data attributes, prompt strings, `--format json`) over coordinates or fragile DOM positions.
- Keep mocks strictly at boundaries already isolated in production. Verify what any dry-run/test mode actually skips by observing files, network, or refs.
- Proof artifacts must survive teardown in a named path; cleanup removes processes and scratch fixtures only, never evidence.
- Never silently weaken a journey to pass around missing seed data or unreachable prerequisites — fail loudly and record the unmet precondition in `Gotchas`.

## Native Antigravity Tooling & Safety

| Task | Tool / Agent | Rules |
|---|---|---|
| Repo discovery & parallel per-feature source wave | `invoke_subagent` (`TypeName: "research"`) or `run_workflow` | Read-only; explicitly state `"do not edit files"` and obey `VERIFY-AT-END` (no builds/tests inside subagents). |
| Live launch, `doctor`, driving, and teardown | Main coordinator (`run_command`, Playwright / Chrome DevTools MCP) | Strictly serial (`concurrency = 1`) for local servers, browsers, and simulators. |
| Project-local destination path | Respect repo conventions first | Check the repo's `AGENTS.md` before writing. Use the repo's tracked skills directory (e.g. `docs/skills/verify-<app>/` if the repo tracks opt-in skills there and gitignores harness dirs), or `.agents/skills/verify-<app>/` when no repo convention exists. Never violate a repo's unsolicited-markdown rule — confirm destination if the repo restricts `.md` creation. |
