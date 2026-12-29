# Mode: `maintain`

Periodic audit loop that keeps a project-local `verify-<app>` skill and its feature map honest against the live codebase and running app. The unit of rigor is each **feature**, not every prose sentence: audit every feature file from source and exercise every feature live.

## Outcomes

Declare exactly one outcome in the final report:

- **`clean`** — every feature received source and live coverage; nothing worth shipping. No branch, no PR.
- **`changed`** — one PR (or scoped diff, per repo PR policy) ships proven doc, harness, or feature-map corrections.
- **`blocked`** — coverage could not finish or a proven fix could not ship safely. Name the exact blocker.

## Strict Edit Scope

Edit **only** the verification skill's own directory (`SKILL.md`, `features/`, and harness scripts it owns). **Never edit product code** during a maintenance pass: if the app no longer behaves as mapped, classify it as either **doc drift** (intentional product change → fix the map) or a **product regression** (broken app behavior → report to the user, never paper over it in docs).

## Pass Sequence

### 0. Locate the target

Find the project-local verification skill containing Launch/Doctor/Drive sections and a `features/` map (e.g., `docs/skills/verify-*/`, `.agents/skills/verify-*/`, or `.cursor/skills/verify-*/`).
- Multiple candidates → ask the user which to audit.
- None found → stop and point to `/verification-skill create` rather than inventing one.

### 1. Index hygiene

Read `features/README.md` and glob sibling `features/*.md` files. Fix missing, extra, duplicate, or dead links cleanly.

### 2. Source wave (parallel read-only)

Spawn one read-only `research` subagent per feature file concurrently (`invoke_subagent` with `TypeName: "research"` or `run_workflow` `parallel(...)`). Instruct every worker:
- Do not edit files, do not run builds/tests, and do not drive the app (`VERIFY-AT-END`).
- Read the feature file and trace the relevant product source to answer: *"How does this user-facing feature work today?"*
- Return a compact block:
  1. **Feature summary** (current user-visible behavior)
  2. **Source entry points** (`file:line` for routes, commands, gates, handlers)
  3. **Likely drift** (specific claim vs. code citation, or `none`)
  4. **One concise live-verification recipe**

### 3. Reconcile

Wait for every feature worker to return:
- Merge overlapping live recipes into as few app states/sessions as practical.
- Spot-check cited drift in source; do not re-prove clean claims manually before the live pass.
- Sweep recent git history (`git log --stat`) for new user-facing routes, screens, flags, or commands missing from the map — require a concrete source path before calling a surface missing.

### 4. Live pass (serial in coordinator)

Required even when source looks clean. The coordinator owns all live driving (`concurrency = 1`), following the skill's own Launch model (one long-lived instance driven serially for servers/UIs, or a fresh isolated session per drive for short-lived CLIs).

Exercise every mapped feature at least once while holding **three non-negotiable invariants**:

1. **Health-check before trusting state:** run `doctor` before the first drive, on each fresh session when sessions are the unit, and again after any failed drive. When `doctor` cannot see a wedged UI state on a healthy process, reset to a known baseline or relaunch rather than hoping.
2. **Evidence survives cleanup:** confirm captured proof artifacts still exist at their named path after every cleanup; never assume.
3. **Zero leaked residue:** nothing started by a drive outlives its usefulness. Clean failed-iteration residue whether the session exited, wedged, or is shared (on a shared instance, clean the residue without killing the user's instance).

Handling failures during the live pass:
- **Doctor failure caused by skill drift:** fix under edit scope, restart only what the fix invalidated, and retry once before declaring `blocked`.
- **Unreachable feature:** mark `verified-unreachable` only with the concrete unmet prerequisite (auth, role, module entitlement, OS, external service) and the exact route/command attempted. If the feature map omitted that prerequisite, fix that as doc drift.
- **Harness fixes:** re-drive any fixed harness command live before shipping.
- **Final teardown:** run only after the final drive (including all re-proofs), confirming evidence survives.

### 5. Triage

Classify every discrepancy into one of three buckets:
- **Doc drift** (wrong or missing user-POV path, selector, precondition, or gotcha) → fix in the skill/map.
- **Harness gap** (app works, harness cannot drive it) → fix helper script (`chmod +x`, invocation documented in `SKILL.md`) and re-prove live.
- **Product gap / regression** (app itself is broken) → record with repro steps and evidence for the user; keep out of this change.

### 6. Ship or stop

- **`changed`:** re-read every modified file, verify links and helper permissions, and prepare one clean diff/PR (respecting repo PR policy).
- **`clean` or `blocked`:** make no PR; report the outcome, coverage, unreachable prerequisites, and any product regressions honestly.

Keep run notes (features covered, unreachable prerequisites, confirmed drift, outcome) in scratch storage (`<appDataDir>/brain/<conversation-id>/scratch/`); never commit scratch notes.
