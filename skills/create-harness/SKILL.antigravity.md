---
name: create-harness
description: Multi-subagent harness for research -> fix -> verify tasks using run_workflow, role rosters, and serial verification. Use when building a harness or orchestrating parallel bug-fix workflows.
---

# Create Harness (Antigravity)

A **harness** is a structured team of subagents taking a complex task from
"improve X" to concrete findings to executed, tested fixes.

In Antigravity the harness keeps **no state in repo files**. The approved plan
is an Antigravity artifact (`<artifactDir>/<slug>-plan.md`), working prompts
and DAG JSON live in `<artifactDir>/scratch/`, findings and verdicts are
schema-enforced structured outputs returned by `run_workflow` (`agent(...,
schema=...)` via `finish`), transcripts live at
`<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl`,
and the final report goes to `<artifactDir>/report.md` and the PR body. The
orchestrator (you) owns the plan and every judgment; scheduling is driven
programmatically by `run_workflow`, not manual polling.

## When to use

Use a harness when the task is too big for one context window, decomposes into
research -> fix -> verify, and failures are recoverable. Skip it for
single-file edits, known fixes, or quick exploration (use built-in `research`).

**When to recommend Antigravity's `/swarm` or `/teamwork` instead:**
- Recommend **`/swarm`** (never call the `swarm` tool unprompted) when parallel
  workstreams need live peer-to-peer coordination on a shared board (e.g.
  negotiating coupled interfaces mid-flight, live author<->verifier ping-pong,
  or UI polish with the Swarm UI screenshot timeline) and heavier quota usage
  is acceptable.
- Recommend **`/teamwork`** for large, multi-milestone projects (hours to days,
  such as repo-wide migrations or greenfield subsystems) that warrant an
  upfront scoping interview and independent milestone audit gates.

## Harness mechanics (Antigravity)

| Need | Antigravity primitive |
|------|----------------------|
| Push-based DAG & fan-out | `run_workflow` Python script with `agent(prompt, schema=..., role=..., type_name=..., workspace=..., model=...)`, `parallel()`, `pipeline()`, `phase()`, and `asyncio` task graphs. |
| Direct subagent | `invoke_subagent(TypeName="<agent>", Role="<title>", Prompt="...", Workspace="inherit"\|"branch"\|"share")`. Returns `conversationId`; completions notify reactively — never poll. |
| Structured schemas | Pass JSON schemas from `~/.gemini/config/skills/create-harness/schemas/*.schema.json` directly as `schema=...` in `run_workflow`'s `agent(...)` (validated via `finish`). |
| Warm retry | In `run_workflow`, stateful `a = agent(...)` then `await a(retry_prompt)`. Outside `run_workflow`, `send_message(Recipient="<conversationId>", Message="...")`. |
| Audit transcript | Read `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (`transcript_full.jsonl` when truncated), or `await trajectory(...)` in `run_workflow`. |
| Isolation | `workspace="branch"` (isolated clone) or `workspace="share"` (shared worktree). |
| Nesting & concurrency | Recursive fan-out up to **depth 3** (`task.maxRecursionDepth: 3` in `policy.json`) with **no concurrency or agent-count cap**; every custom subagent has `invoke_subagent`, `manage_subagents`, and `run_workflow` (`/teamwork` shell frames `teamwork`/`teamwork_orchestrator` are transparent to depth accounting; read-only agents may only spawn read-only subagents). |
| Plan approval | `write_file` at `<artifactDir>/<slug>-plan.md` with `ArtifactMetadata={"UserFacing": true, "RequestFeedback": true, "Summary": "..."}`. |
| Spawn, model & MCP guard | `~/.gemini/config/hooks.json` (`policy_guard.py`, `PreToolUse` on `run_command`, `invoke_subagent`, `run_workflow`, `swarm`, `call_mcp_tool`, `list_resources`, `read_resource`, plus `PreInvocation`) enforces `maxRecursionDepth: 3` (with zero concurrency cap), keeps read-only subagents restricted to read-only children, allows only `harness-pipeline` to spawn `harness-impl`/`harness-test`/`harness-debug`, blocks Carbon models and `model="pro"` in workflows, requires explicit `model` on coordinator `swarm add` (while letting `/swarm` workers omit it for helpers), enforces per-agent MCP allowlists on named harness agents, and allows dev/read MCP servers in `/swarm`, `/teamwork`, and built-in subagents (keeping spend/external-write servers main-only). |
| Bundled fallbacks | `research` (read-only search), `self` (full config), `image-generator`. |
| Scratch files | `<artifactDir>/scratch/` (prompts, `pipelines.json`, research JSONs). |
| Scripts, schemas & templates | `~/.gemini/config/skills/create-harness/{scripts/build_pipelines.py,schemas/*.schema.json,templates/*.md}`. |
| Decision tool | Optional `decision` tool via `surplus-decisions` MCP server (`gpt-6-luna` default; `jev-1.13` optional). |

`harness-pipeline`'s allowed children are strictly `harness-impl, harness-test, harness-debug`.
`harness-review` is absent **by design**: review is a wave-level gate spawned only by the orchestrator.

### Roster and roles

Role pins live in `roles.yaml` and map to Antigravity tiers (`inherit` for workhorse/Neon roles; fast-tier agents require explicit `Model="Gemini Helium (High)"` on `invoke_subagent`, enforced by `policy_guard.py`) via `./install.sh --antigravity`.

| Agent | Role | Tier | Spawned by | Output schema | Purpose |
|-------|------|------|------------|---------------|---------|
| `harness-research` | `research` | `inherit` | orchestrator | `findings.schema.json` | Scoped audit with `file:line`, severity, `depends_on`, `touches_files`. Never downgrade tier. |
| `harness-prompt` | `structured` | `flash` | orchestrator | `<scratch>/prompts/F0N-*.md` | Self-contained implementation prompt per finding. |
| `harness-pipeline` | `structured` | `flash` | orchestrator | `pipeline-verdict.schema.json` | Sequences impl -> debug? -> test-authoring; no edit/write tools. |
| `harness-impl` | `impl` | `flash` | pipeline | diff + completion log | Focused implementation from one prompt. |
| `harness-test` | `test` | `inherit` | pipeline | tests (not run) + diff argument | Regression & edge-case tests; strongest workhorse tier. |
| `harness-debug` | `reason` | `inherit` | pipeline | root-cause note (read-only) | Hard root-cause diagnosis without edits. |
| `harness-review` | `review` | `inherit` | orchestrator | `review-verdict.schema.json` | Wave-level PR-Agent security & correctness gate (`pr-review` skill attached). |
| `harness-recovery` | `reason` | `inherit` | orchestrator | `recovery.schema.json` | Diagnoses failed transcript and writes narrower prompt. |

**Why the runner exists.** The orchestrator's context window is the scaling
limit. `harness-pipeline` collapses gate transcripts per finding into one
verdict and keeps retries local. The orchestrator never spawns `harness-impl`,
`harness-test`, or `harness-debug` directly.

## Scheduling: push, not poll

The DAG specifies dependencies, not wave-wide stalls: finishing a finding
releases its dependents immediately.

- **Programmatic DAG driver (`run_workflow`).** Write `<artifactDir>/scratch/driver.py`
  and run it via `run_workflow`. Load `<artifactDir>/scratch/pipelines.json`
  (`waves[].findings[]`, where `depends_on` includes explicit deps and
  file-conflict edges). Gate each finding on `asyncio.Event`s for its upstream
  dependencies with no fixed runner concurrency cap (size fan-out to the DAG).
- **Maximize width on independent work.** Prefer fine-grained, file-disjoint
  shards (1 agent per independent file, screen, module, or asset family —
  typically 6–15+ concurrent non-compiling agents) over coarse mega-workers;
  any worker owning >3 independent subtasks may recursively fan out up to depth
  3 (`task.maxRecursionDepth: 3`). Keep local builds/typechecks/tests strictly
  serial (`concurrency = 1`) in Verify so RAM never thrashes.
- **Batch fan-out.** Use `parallel(items, fn)` in `run_workflow` for Phase 1
  research and independent batches.
- **Reactive wakeup.** Outside `run_workflow`, stop calling tools after
  `invoke_subagent`; never poll `manage_subagents` in a loop.
- **Fallback (1-3 findings).** Persist state in `<artifactDir>/scratch/state.json`
  (never memory), compute ready findings on each completion, and dispatch them
  in one turn.
- **Verification is not a barrier.** While typecheck/suites run, dispatch
  read-only or scratch-only work (research, prompts, drafting). Code-writing
  runners use `workspace="branch"` from committed state; commit landed work
  before releasing dependents, and never push until verified.
- **New work enters at once.** Deduplicate review findings, `spillover`, and
  new tickets against the plan and dispatch in-scope items immediately.
- **Diagnose stalls from timestamps & re-route throttled tiers.** Inspect
  `transcript.jsonl` timestamps before blaming scheduling; when a model tier is
  rate-limited or slow, lower concurrency or override `model=` on fresh spawns.
- **Announce each dispatch** in one line: what was released and what it unblocks.

## Methodology: five-phase loop

```text
Phase 0 - Scope:    Plan artifact (RequestFeedback=true) -> wait for approval.
Phase 1 - Research: One run_workflow parallel() batch of harness-research.
Phase 2 - Plan:     build_pipelines.py -> <scratch>/pipelines.json -> depth check.
Phase 3 - Execute:  DAG-pushed prompt -> pipeline -> wave review -> retries -> serial Verify.
Phase 4 - Wrap:     <artifactDir>/report.md + PR body + durable memories.
```

### Phase 0 - Scope

Write a self-contained plan artifact at `<artifactDir>/<slug>-plan.md`
(`UserFacing: true`, `RequestFeedback: true`) containing: objective, out of
scope, definition of done, failure budget (default 2 retries), repo hotspot
files, placement of the serial Verify step, and precondition results:

- `~/.gemini/config/agents/harness-*.md` (all 8 roles) installed; otherwise tell
  the user to run `~/opencode-harness/install.sh --antigravity`.
- Clean git repo (`workspace="branch"` branches from committed HEAD).
- `~/.gemini/config/skills/create-harness/{schemas,scripts,templates}/` present.
- Review gate check (`gh auth status`, `git remote get-url origin`, PR-Agent
  API key); if any fails, record `REVIEW_MODE=fallback` (`deep-reasoner`
  security-focused diff review).
- Test runner and dependencies current (no stale installs).

### Phase 1 - Research (parallel)

Run one `run_workflow` script using `parallel()` over non-overlapping slices
matching the task's natural modules (`type_name="harness-research"`,
`schema=findings_schema`, `workspace="inherit"`). Assign disjoint ID blocks per slice (`F101+`, `F201+`,
`F301+`) so `build_pipelines.py` never hits duplicate IDs; cross-slice ordering
comes from `touches_files`. Pass the minimal-depth rules below verbatim to
every slice. Save each slice's JSON to `<scratch>/research-<slice>.json` and
log only counts/IDs (never paste full findings into orchestrator context).

### Phase 2 - Plan (deterministic)

If every slice returned `{"findings": []}`, skip Phase 3 and report that in
Phase 4. Otherwise run:

```bash
python3 ~/.gemini/config/skills/create-harness/scripts/build_pipelines.py \
  --findings-json "<scratch>/research-A.json" "<scratch>/research-B.json" \
  --format json --output "<scratch>/pipelines.json"
```

Non-zero exits indicate a cycle (fix `depends_on` or merge findings) or a
script bug (shared files in one wave).

### Minimal-depth decision tree (applies to every run)

Wall-clock time is governed by **depth**, not width. Target **at most three
waves**; justify deeper plans line by line from the `depth` report.

**Rules for research (put in every `harness-research` prompt):**

1. **`depends_on` is for consumption only.** Depend on another finding only
   when consuming a type, column, function, route, or file it creates.
2. **Contract first.** Carve shared contracts (types, schemas, migrations, API
   shapes) into ONE small contract finding with no consumers so all consumers
   fan out at depth 2.
3. **Split by file ownership.** One finding owns each non-hotspot file; merge
   or extract shared edits.
4. **Hotspots stay out of `touches_files`.** Mechanical multi-finding files
   (route registration, barrel exports, migration journal, changelog) go in
   `description` only and are applied once by an integrator or orchestrator.
5. **Order-sensitive artefacts** (sequential migrations) belong solely to the
   contract finding.

**Rules for the orchestrator (Phase 2):** inspect `depth` (`critical_path`,
`conflict_links`, `hotspots`) in `<scratch>/pipelines.json`. Eliminate every
`conflict_link` and `hotspot` by merging, splitting, or designating a hotspot,
then re-run `build_pipelines.py`. Record edits in the plan artifact. Flatten by
restructuring, never by deleting/deferring work.

### Phase 3 - Execute (pushed by the DAG)

**(a) JIT prompts.** Spawn `harness-prompt` per finding ->
`<scratch>/prompts/F0N-<slug>.md` as soon as the spec is known. If an upstream
contract changes, warm-update the prompt author (`send_message` or stateful
workflow agent). When a review flags a class of bug, add it as a checklist item
in later prompts; pass any repo suite-cost table from `AGENTS.md`. Every prompt
MUST include verbatim: `"Subagents NEVER run anything that compiles,
type-checks, lints, builds or executes tests: no test files (not even your
own), no tsc/eslint/pytest/vitest/jest, no builds, no containers. Write the
code and tests, then verify by reading your diff. The orchestrator runs
typecheck, lint and all suites ONCE at the end and routes failures back to
you."`

**(b) Review channel.** Push the wave branch and create/update a draft PR
(`gh pr create --draft`, then `git push`), or use `REVIEW_MODE=fallback`.

**(c) Pipelines.** Spawn `harness-pipeline` with `workspace="branch"` (or
`"share"`) and `schema=pipeline_verdict_schema` across all ready findings in
parallel. Commit landed changes before releasing dependents, and tell runners
never to write outside their own worktree.

- **DONE means implemented and self-reviewed, not verified.** The schema
  rejects `DONE` unless `tests.result` is `"pass"` or `"not_run"` (`fail` is
  never `DONE`). Default is `"not_run"` (`passed`/`total` = 0, `added` = tests
  written). Only the orchestrator flips `tests.result` to `"pass"` after
  running tests in Verify.

**(d) Review gate, once per wave.** After all wave runners return and merge,
spawn `harness-review` from the orchestrator with the PR URL (or local branch
if `REVIEW_MODE=fallback` is not set and running PR-Agent `--local`), wave
findings, and union of changed files (`schema=review_verdict_schema`). Pass
`CONFIG__MAX_MODEL_TOKENS=400000` and verify focus files were reviewed. `PASS`
closes the wave; `NEEDS_FIX` retries affected runners under (e) and re-runs
the gate; `BLOCKED` falls back to `deep-reasoner` security review.

**(e) Retries.**

- **Non-isolated agents (`harness-prompt`, `harness-research`) -> warm retry**
  via `send_message` or stateful `run_workflow` turn.
- **Isolated runners (`harness-pipeline`) -> cold retry** on a fresh branch.
  Spawn `harness-recovery` with the failed `conversationId` and transcript path
  (`schema=recovery_schema`). If `diagnosis.failure_mode == "genuinely_blocked"`
  (`revised_prompt_path: null`), escalate to the user. Otherwise spawn a fresh
  isolated `harness-pipeline` on `<scratch>/prompts/F0N.recovery-N.md`. For
  `NEEDS_FIX` without failure diagnosis, skip `harness-recovery` and pass the
  review items directly to the fresh runner.
- Past failure budget -> defer finding and its dependents with a one-line
  rationale.

#### Test authoring gate

Owned by `harness-pipeline` and mandatory for every finding. Checks that tests
were AUTHORED (failing pre-fix, passing post-fix by diff argument, covering
edge cases), NOT executed (`tests.result = "not_run"`). Untestable pure-infra
findings require a documented reason and manual checklist.

#### Verify (VERIFY-AT-END): serial, orchestrator-owned

- **No subagent runs anything.** Subagents NEVER run anything that compiles,
  type-checks, lints, builds or executes tests: no test files (not even your
  own), no `tsc`/`eslint`/`flutter analyze`/`mypy`/`pytest`/`vitest`/`jest`, no
  builds, no containers (only exception: building a shared workspace `dist`
  another package imports). Put the verbatim rule in every subagent prompt.
- **Between units:** `git status`/diff sanity only (a single-package typecheck
  only when downstream prompts depend on new types and memory allows).
- **Order, one task at a time:** (1) verify env/deps/generated code; (2)
  typecheck + lint once per package; (3) full suites once each (check memory
  pressure first).
- **Route failures by area:** one `coder` fix agent per area (disjoint files in
  parallel; fix agents only edit). Orchestrator re-runs only failing
  files/typecheck until green, then pushes for CI. Never use bulk text
  replacements to silence errors, and never re-run a green suite.

### Phase 4 - Wrap

1. Run Verify if not yet run, then write `<artifactDir>/report.md`
   (`UserFacing: true`) summarizing verdicts, changed files, test results,
   review outcomes, spillover, and deferred items.
2. Update the PR body: `gh pr edit --body-file "<artifactDir>/report.md"` (or
   `gh pr create --body-file`).
3. Record durable non-obvious decisions per the repo's `AGENTS.md` (and via the
   `supermemory` MCP tool if enabled).

## Jev decision calls (the `decision` MCP tool)

Optional. When `surplus-decisions` MCP is connected, the orchestrator (never
subagents) may call `decision` (`gpt-6-luna` default; `model: "jev-1.13"`
optional) for closed-set triage: semantic dedup of overlapping findings,
false-positive veto before Phase 2, and review-item triage
(`blocking`/`advisory`/`nit`). Advisory and fail-open; batch questions in one
`state`.

```json
{
  "state": "F101: <summary>\nF302: <summary>",
  "questions": [
    {"name": "same", "type": "noul", "instructions": "Same root cause?"}
  ]
}
```

## Anti-patterns to avoid

1. Orchestrator editing code directly instead of delegating.
2. Mega-subagents combining research, impl, and tests.
3. Hand-writing prompts instead of `harness-prompt`.
4. Over-declared serial deps or ungraphed parallel writes to the same file.
5. Polling `manage_subagents` in a loop instead of `run_workflow` / reactive notifications.
6. Cold-retrying non-isolated agents or warm-retrying isolated runners.
7. Skipping Verify, or letting subagents run typecheck/tests in parallel worktrees.
8. Spawning `harness-impl`/`harness-test`/`harness-debug` from the orchestrator.
9. Reviewing per finding instead of once per wave.
10. Dumping full subagent outputs into orchestrator context instead of `<scratch>/` files.
11. Runners editing hotspot files, or bulk-replace fixes.

## Closing checklist

- [ ] Plan artifact approved and matches final scope
- [ ] Every finding has a verdict with authored tests (fail-pre/pass-post argument) or documented exception
- [ ] Every wave had one review pass ending PASS (or recorded fallback)
- [ ] Serial Verify ran and passed; no subagent ran builds/typechecks/tests
- [ ] Report written to `<artifactDir>/report.md` and PR body (including deferred rationale)
- [ ] Durable decisions recorded per `AGENTS.md`
