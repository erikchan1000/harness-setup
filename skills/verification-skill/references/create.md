# Mode: `create`

Generate a project-local `verify-<app>` skill and user-POV feature map tailored to the target repository, then prove it end-to-end once before handing it over.

## 1. Interview the repo, not the user

Answer from the codebase first; ask the user only what cannot be observed:

- **Surface:** Identify what a user actually touches (web UI, mobile app, desktop app, CLI/TUI, API, library). When multiple exist, name the primary surface and list the rest.
- **Run:** Find the repo's documented local startup path (`package.json`, `Makefile`, `README`, `docker-compose`, local dev rules). Record ports, env vars, migrations, seed scripts, and auth/role logins.
- **Drive:** Reuse existing harnesses first (Playwright/Cypress helpers, simulator scripts, PTY/expect wrappers, curl/HTTP helpers, debug ports). Otherwise pick the cleanest driver for the surface: browser/CDP/Playwright MCP for web/Electron, simulator tooling for mobile, isolated PTY/tmux for CLI/TUI, plain HTTP for services.
- **Observe:** Identify verifiable evidence (ARIA snapshots, screenshots, terminal transcripts, HTTP payloads, logs, exit codes, DB read-backs).
- **Isolate:** Determine whether parallel instances can run safely (ports, data dirs, browser profiles). If not, state the single-instance lock rule explicitly so agents refuse to double-drive a shared session.
- **Skill location:** Check the repo's `AGENTS.md` and `.gitignore` to pick the right tracked directory (e.g., `docs/skills/verify-<app>/` if opt-in skills live there, or `.agents/skills/verify-<app>/` otherwise).

If the checkout does not build or start as-is, fix startup first or report the exact blocker before writing a skill against a broken base. When a missing non-essential asset blocks startup (such as a sample config), the skill may create clearly marked verification scaffolding and remove it in cleanup.

## 2. Generate `verify-<app>/SKILL.md`

Create `<dest>/verify-<app>/SKILL.md` with YAML frontmatter:

```yaml
---
name: verify-<app>
description: "Drive and verify <app> (<surfaces>) from the user's POV using <harness>. Use when proving UI/CLI/API changes, reproducing bugs on the live surface, checking feature coverage, or running regression sweeps."
---
```

Omit `disable-model-invocation: true` so agents auto-trigger this skill during bug fixes, feature verification, and QA.

Include these sections, fully grounded in the repo (zero placeholders):

- **Launch:** Exact command to start the app from a clean/empty data dir (including migrations and seed data), plus the readiness signal proving the app is *usable* (not just accepting TCP connections while init scripts still run). For short-lived CLIs/TUIs, build/install once and launch each drive in its own isolated PTY/tmux session. Include teardown.
- **Doctor:** One read-only check answering *"is this instance worth driving?"* — process healthy, expected build/revision, port owned by this run, seed/auth valid. Agents run `doctor` first whenever anything looks off.
- **Drive:** Real commands and stable handles from this repo (ARIA roles/names, routes, data attributes, CLI flags), never generic examples.
- **Evidence:** Exact proof artifacts to capture, where they are written, and the proof standards (real user path, action + resulting state, persistence/side-effect verification, dry-run observation).
- **Cleanup:** Exact teardown for instances and scratch fixtures created by this run. Never kill by broad process name (`killall`/`pkill` across unrelated processes); kill only what this run started. Confirm cleanup preserves proof artifacts.
- **Helpers:** Make every shipped helper script executable (`chmod +x`) and document its exact invocation in `SKILL.md`.
- **Feature Map Index:** Link to `features/README.md` with instructions to read only the feature file(s) matching the task under test, or sweep top-to-bottom for broad regressions.

## 3. Seed the user-POV feature map

Create `<dest>/verify-<app>/features/README.md` plus one file per user-facing feature area (start with the top 3–5 core flows, or full route/nav coverage when the user asks for a complete site map). Follow [feature-map-example/README.md](./feature-map-example/README.md) and the 4-H2 contract (`Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, `Gotchas`).

For large apps (10+ feature areas), fan out read-only `research` subagents by disjoint route/module groups to inventory user-facing entry points, permissions/feature flags, and preconditions; synthesize and write the feature files in the coordinator so conventions stay uniform.

Rules for every entry:
- Write strictly from the user's point of view — routes, navigation paths, UI controls, CLI flags, roles/module gates, and observable outcomes. Omit internal component names or implementation details.
- List **every** user entry point for a feature (toolbar button, keyboard chord, sidebar link, command palette, CLI, etc.).
- If seed data lacks a precondition required by a journey, record the gap in `Gotchas` and let the journey report failure rather than weakening the check.

## 4. Prove the generated skill end to end

A generated skill that has never been executed is a draft, not a deliverable. Run its own instructions serially (`concurrency = 1`) once:

1. Run **Launch** and confirm readiness.
2. Run **Doctor** and confirm healthy output.
3. Drive **at least one** mapped feature end-to-end using its exact commands.
4. Capture evidence at the named artifact path.
5. Run **Cleanup** (including after any failed iteration so no processes, ports, or scratch fixtures leak).
6. Verify the evidence still exists on disk after cleanup — a cleanup that deletes proof fails this gate.

Fix any failure in the generated skill/helpers and re-run until clean. If proved in a stand-in environment (e.g., local stack instead of staging), list every setup step the stand-in supplied that the real target will not.

## 5. Hand off

Report: generated skill path, feature files seeded, exact proof command + artifact path from step 4, any stand-in caveats or seed gaps, and point the user to `/verification-skill maintain` for periodic drift audits.
