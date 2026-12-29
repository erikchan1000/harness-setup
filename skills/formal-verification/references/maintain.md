# Mode: `maintain`

Periodic audit loop that brings project-local formal, property-based, symbolic, and SMT verification checks back in sync after merges, refactors, or large autonomous sprints that skipped the check. The unit of rigor is each **check**, cleanly separating **verification drift** from **real product bugs**.

## Outcomes

Declare one outcome per check in the final report:

- **`in sync`** — no change since `sync_commit` alters verified behavior, and the check plus any trace/negative tests pass.
- **`updated`** — code changed, verification artifacts now match current code, the updated check still fails on a mutant, and passes.
- **`bug`** — verification matches current code and the code breaks the invariant (a check may be both `updated` and `bug`).
- **`blocked`** — the check could not be updated or executed safely; name the exact blocker.

## Strict Edit Scope

Edit **only** verification artifacts: models, PBT/SMT harnesses, policy proofs, negative/mutation tests, trace-validation bindings, and the project-local `formal-<area>/SKILL.md` itself. **Never edit product code** during maintenance unless explicitly asked. Never weaken an invariant, widen an exclusion, or drop an assertion to force a green run. Ship verification updates in their own separate commit or PR (respecting repo PR policy).

## Pass Sequence

### 0. Locate checks

Search the repo for project-local `formal-*/SKILL.md` skills (e.g., `docs/skills/formal-*/`, `.agents/skills/formal-*/`, or `.cursor/skills/formal-*/`) and any other skill that runs a model checker, SMT solver, symbolic executor, policy verifier, or stateful PBT harness against named source files.

For each check, collect:
- Plain-English property/invariant
- Covered files, functions, tables, or state fields
- Bounds and assumptions
- Exact command (plus trace-validation and negative/mutation test commands, if separate)
- `sync_commit`

Handling missing pieces:
- **No checks found** → stop and point to `/formal-verification create` rather than inventing one.
- **Missing `sync_commit`** → fall back to the last commit touching that check's verification files (`git log -n 1 --format=%H -- <paths>`) and state the fallback explicitly in the report.

### 1. Run as-is (serial in coordinator)

Before editing anything, run each check once serially (`concurrency = 1`) and record pass/fail plus any counterexample or trace output. Treat a pass on stale specs as provisional—it proves nothing until reconciled with current code—and do **not** classify failures as bugs or drift until step 4.

### 2. Parallel read-only diff & writer audit

When auditing multiple checks or areas, fan out read-only `research` subagents concurrently (`invoke_subagent` with `TypeName: "research"` or `run_workflow` `parallel(...)`). Instruct every worker:
- Do not edit files, and do not run compilers, typecheckers, linters, builds, or tests (`VERIFY-AT-END`).
- Diff covered files from `sync_commit..HEAD`, tracking renamed, moved, split, or deleted functions and changed constants, ranges, or rule tables.
- Grep the whole repo for **new** code paths writing the same guarded state, tables, columns, or fields (unmapped writers bypass the check silently).

Classify every discovered change into one of four buckets:
- **No effect** — verified by reading the code, never by trusting commit messages alone.
- **Verification drift** — atomicity split, renamed/moved symbol, new branch or writer, changed range or table binding.
- **Intentional promise change** — requires explicit evidence: updated tests, PR description, spec, or commit message stating the new guarantee.
- **Bug candidate** — behavior changed with no evidence the promise changed.

### 3. Update from code, not from result

Before rerunning, update models, harnesses, wrappers, and table bindings to match real current code—never reverse-engineer edits from whatever makes the previous run pass:
- **Change a property only for an evidenced intentional promise change.** Record the old wording, new wording, and exact evidence citation.
- **Preserve bounds and assumptions** unless code changes invalidated them; if any bound must be reduced, report the old and new bound and the reason explicitly.
- **Apply [`./guardrails.md`](./guardrails.md):** check for banned bypasses (`sorry`, `assume`, `ensures true`, `fc.pre(false)`, dropped assertions), verify precondition satisfiability / non-vacuity, and keep CI trace-validation bindings aligned with emitted logs or structured events.
- **Do not touch product code.** Leave bug candidates exposed so step 4 proves or refutes them honestly.

### 4. Serial rerun, mutant proof & replay (`concurrency = 1`)

Re-run every modified check (and any check paired with new code) serially in the coordinator:

- **If Pass:** prove the updated check can still fail.
  1. Confirm the permanent negative/mutation test still fails as expected (or update it only if its target symbol moved, keeping its bug intact).
  2. Break the **current** guarded code once in a temporary scratch edit (e.g., drop a guard, reorder a step, flip a boundary), verify the check catches it, then revert the scratch edit and confirm a clean baseline.
- **If Fail:** replay the counterexample or shrunk trace step-by-step against the real code.
  - **Impossible step** → verification error (the model or harness allows a transition the code forbids, or omits a real guard). Fix the verification artifact, report what was wrong, and repeat step 4.
  - **Valid step-by-step repro** → **real bug** (mark `bug`). Identify the introducing commit (`git log -S` / `git blame` / `git bisect` as needed), and capture plain-English steps, a one-sentence harm statement, and a minimal repro command. Do **not** commit fixes to product code.

### 5. Update skill & re-verify

For each check that is **not** `blocked`:
- Update covered files/functions, newly discovered writers, bounds/assumptions, exact commands, and plain-English invariants (only for evidenced promise changes) inside its `formal-<area>/SKILL.md`.
- Advance `sync_commit` to `HEAD` (never advance `sync_commit` for a `blocked` check).
- Confirm no scratch breaks remain in the working tree, then re-run the skill's exact documented command once as a cold agent would.

## Report

Return a concise per-check summary covering:
- **Outcome** (`in sync`, `updated`, `bug`, or `blocked`, noting exact blocker when blocked)
- **Commits inspected** (`<sync_commit>..HEAD`, flagging any fallback `sync_commit`)
- **Drift vs. intentional changes** (exact code citations; old/new wording and evidence for any promise change; any reduced bounds)
- **Rerun & mutant proof** (baseline rerun, permanent negative test, and scratch break caught & reverted)
- **Real bugs** (introducing commit, plain-English repro steps, one-sentence harm, minimal repro command)
- **Uncovered gaps / newly discovered writers** (paths outside current bounds or harness reach)

Keep verbose run notes, diffs, and raw traces in scratch storage (`<appDataDir>/brain/<conversation-id>/scratch/`); never commit scratch notes.
