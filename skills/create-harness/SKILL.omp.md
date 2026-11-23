---
name: create-harness
description: >-
  This skill should be used when building a multi-subagent harness for
  complex, multi-step tasks. It defines a role-based roster (research,
  prompt-author, pipeline runner, implementation, test, debug, review,
  recovery), a five-phase orchestration loop, push-based scheduling in which
  finished work releases its own dependents, just-in-time prompt generation,
  serial end-of-run verification, and two-tier failure recovery. Use when
  the task decomposes into research, fix, and verify steps, when failures
  are recoverable, or when the user mentions building a harness,
  orchestrating subagents, decomposing a large feature into parallel
  research + implementation + verification, or asks to "find bugs /
  improvement areas and fix them" across a codebase.
---

# Create Harness (omp)

A **harness** is a structured team of subagents that take a complex,
ambiguous task from "we want to improve X" to a list of concrete findings
to a pile of executed fixes that compile, run, and have tests behind them.

In omp the harness keeps **no state in repo files**. The approved plan is a
`local://` file, findings and verdicts are structured agent outputs read
through `agent://`, the work list is the `todo` tool, transcripts are
`history://`, and the report is the pull request body. The orchestrator
(you) owns the plan, the `todo` list, and every judgment. Scheduling is
pushed by completion events (see [Scheduling](#scheduling-push-not-poll)),
not driven by your polling.

## When to use this skill

Use a harness when **all** of these are true:

- The task is too big for one chat to hold in context end-to-end.
- The task naturally decomposes into research, fix, and verify.
- Failures during execution are recoverable (retryable with better
  instructions, not just escalate to the human).

Do not bother with a harness for single-file edits, tasks where the fix is
already known, or one-shot questions that just need exploration (use the
bundled `scout` agent for cheap search).

## Harness mechanics (omp)

| Need | omp primitive | Source |
|------|---------------|--------|
| Spawn agents | `task` tool, batch shape `{context, tasks:[{name?, agent, task, solutionSpace, isolated?}]}`. `context` is required and is rendered into every spawned agent's system prompt. | task.md:35-45 |
| Handle on an agent | Its agent id = the `name` you gave. Ids are session-unique: a repeated name becomes `Name-2`, `Name-3`. Record the ids the call actually returns. Runner children are dot-qualified, for example `PipelineF01.ImplF01`. | task.md:44,205 |
| Read a result | `read agent://<id>` (full output) or `read agent://<id>/<key>/<index>/...` (JSON extraction from the structured result). | task.md:95-96, read.md:93 |
| Warm retry | `write agent://<id>` with the retry text; revives a parked agent with its full prior context. | task.md:128,197 |
| What an agent did | `history://<id>` (concise transcript); bare `history://` lists registered agents. The agent's session file carries per-request timestamps. | task.md:97,197 |
| Push scheduling | In the `eval` tool, `agent()` returns an awaitable handle (`status`, `wait`, `send`, `output`); `workpool()` is a streaming pool of keep-alive agents; async jobs started in the kernel persist across turns and unwaited results auto-deliver. | eval.md |
| Nesting depth | `task.maxRecursionDepth`, set to 3 (default 2): 0 -> orchestrator -> runner -> leaf. | task-agent-discovery.md:328 |
| Who a runner may spawn | `spawns:` in the agent's frontmatter (CSV or array). Enforced; a denied spawn fails with `Cannot spawn '...'. Allowed: ...`. | task-agent-discovery.md:39,312-320 |
| Concurrency | `task.maxConcurrency`, default 32, caps `task` spawns and each `workpool()`; extra spawns queue. Eval `agent()` handles take no such slot (they count against `async.maxJobs`), so a driver enforces its own runner cap. | task.md:169, eval.md |
| Bundled fallbacks | `task` (general), `reviewer` (review), `scout` (cheap search). | task-agent-discovery.md:135 |
| Work list | `todo` tool (orchestrator only; subagents never get it). | todo.md:22-26,171 |
| Waiting | `wait` blocks for the next result; results also auto-deliver. | wait.md:11,20 |
| Skill directory | `skill://create-harness/...`; in `bash` it resolves to the directory. | skills.md:178-191 |
| Shared scratch files | `local://` root, shared with all subagents. | task.md:38,196 |

`harness-pipeline`'s allowlist is exactly:

```yaml
spawns: harness-impl, harness-test, harness-debug
```

`harness-review` is absent **by design**: review is a wave-level gate that
the orchestrator spawns itself, never a runner.

### Roster and roles

Agents name a **role**, never a model. The role pins live in the harness
config repo's `roles.yaml`; to change what a role runs, edit it there and
re-run the installer, or switch the live roles with `/modelpreset`.

| Agent | Role | Spawned by | Output | Why this role |
|-------|------|-----------|--------|---------------|
| `harness-research` | `research` | orchestrator | findings JSON (`findings.schema.json`) | Findings quality gates every later phase. It assigns severity and declares `depends_on` / `touches_files`, which is what the DAG builder schedules from. A missed bug is never fixed; a wrong `touches_files` schedules two conflicting diffs together. Do not downgrade it to the search tier. |
| `harness-prompt` | `structured` | orchestrator | one prompt file per finding | Templating a finding into a prompt needs no frontier reasoning and is high-volume. |
| `harness-pipeline` | `structured` | orchestrator | `pipeline-verdict.schema.json` | Sequences gates from explicit PASS/NEEDS_FIX verdicts; high-volume. Must never write code. |
| `harness-impl` | `impl` | pipeline | a diff + completion log | Focused implementation from a single prompt. |
| `harness-test` | `test` | pipeline | tests (not run) + fail-pre/pass-post argument | The code-writing role that proves the impl changed behaviour; gets the strongest implementation tier. |
| `harness-debug` | `reason` | pipeline | root-cause note, no edits | Root-cause analysis is one of the hardest reasoning jobs in the loop. |
| `harness-review` | `review` | orchestrator | `review-verdict.schema.json` | Security and correctness judgment, once per wave. |
| `harness-recovery` | `reason` | orchestrator | `recovery.schema.json` | Diagnosing why an agent failed is a judgment job; it is what turns a timeout into a smaller-scope retry. |

Never add a ninth role without a strong reason; diluting roles is how
harnesses go bad.

**Why the runner exists.** The orchestrator's context window, not
concurrency, is the scaling limit. `harness-pipeline` collapses four gate
transcripts per finding into one verdict and keeps each finding's retry loop
local, where the failure context is already in-window. "Coordinate, never
implement" is enforced in the runner's prompt and by its `spawns` allowlist.
The orchestrator therefore never spawns `harness-impl`, `harness-test` or
`harness-debug` directly.

## Scheduling: push, not poll

The DAG says what must come before what. It never says "everything stops
until the wave ends". Scheduling is **push**: finishing a unit of work is what
starts its dependents. The orchestrator does not poll, rescan from memory or
release work by hand, and its turns are spent on judgment.

**Mechanisms**, chosen by the shape of the work:

- **Dependency-driven spawning** (known graph). Each node is an async unit
  that awaits its upstream handles, and any resource it needs, then launches
  itself. A finding's chain (prompt, runner, in-budget retries) is one such
  unit, so a finding starts the moment its inputs exist and not when a
  sibling finishes.
- **Streaming pool** (open-ended items). New findings, follow-ups, review
  items and per-area fixes are pushed into a pool as they appear; workers take
  them as capacity frees. No orchestrator turn is spent per item.
- **Driver** (state). One long-lived async task holds `pending`, `running`,
  `done`, `failed`, the files each running unit owns, and the concurrency
  cap. On every completion it releases each dependent whose inputs are done
  and whose files are disjoint from running units, and records failures. It
  surfaces failures; it never interprets them. The graph to load is the
  `waves[].findings[]` list of `pipelines.json`, where `depends_on` is already
  the effective graph (explicit deps plus file-conflict edges).
- **Orchestrator turn** (judgment). Reserved for failures past budget,
  recovery diagnosis, review verdicts, plan changes, user decisions and the
  wrap. A delivery that needs none of these is not a reason to act.

omp supports all of this without prescribing code: eval `agent()` handles are
awaitable, `workpool()` is the streaming pool, async jobs in the eval kernel
persist across turns and auto-deliver, and `wait` blocks when nothing else
can proceed. Subagents get their own kernels and never inherit the driver's
state. Start the driver after plan approval.

**Fallback without a driver** (eval unavailable, or a graph too small to
justify one): treat every delivery as a scheduling event. Update state first
(the `todo` list or a `local://` state file, never memory), compute what the
delivery released, dispatch all of it in ONE batched call, and only then read
the result in detail. Recompute the ready set from state in code or from the
plan file on every delivery; a manual rescan from memory leaves ready work
undispatched.

**Ready** means: inputs exist (upstream DONE and committed), the prompt
exists, and the unit writes nothing that a running unit or a running
verification touches. Ready kinds: research on a slice or new finding; prompt
authoring for any finding whose spec is known; a pipeline runner; a review
gate; a fix agent per failing area; an integrator applying hotspot lines;
drafting (changelog, PR body, tracker comments); design mocks.

**Don't force it.** Wait when nothing is genuinely ready: every remaining unit
depends on a running result, a user decision, or a saturated resource (memory,
the single verification slot). Run the maximum parallelism the real work
allows, and no more: no make-work, no speculative code on undecided
questions, no duplicate verification, no second suite beside a running one.
Idle with an empty ready set is correct; idle with ready work is the bug.

**Verification is not a barrier.** While the orchestrator's typecheck or
suites run, dispatch everything that is repo-read-only or writes only
`local://`: prompts, research, drafting. Code-writing work goes to isolated
runners branched from a local commit of the tree under test; commit, do not
push until verified; verification fixes land on top.

**New work enters at once.** A review gate's findings, a runner's
`out_of_scope_followups`, a fix agent's discovery and a user's new ticket are
each deduplicated against the plan, classified (blocks current work, later,
or out of scope), and, if in scope, dispatched in the same turn.

**Confirm liveness; do not trust acknowledgements.** A "N spawned" reply does
not prove N agents run. After every dispatch confirm each id is live (`read
proc://`, or the driver checking handle status) within a minute.

**Diagnose a stall from timestamps before blaming the scheduler.** When
something looks hung, compare the start, last request and error times in the
agent's transcript or session file against the queue. Cap, queue and
scheduler are hypotheses until a timestamp supports them.

**The slowest dependency sets the wall time.** A provider rate limit or a slow
model silently dominates a run. Watch request counts and error stops from the
first batch. When throttled or slow, re-route rather than wait: change the
role pin (`/modelpreset`, `roles.yaml`), lower concurrency, or move the work
to another role. A parked agent keeps the model it was spawned with, so a warm
retry never changes its model; re-routing means a fresh spawn.

**Announce each dispatch** in one line: what was released, what it unblocks,
and a rough expected duration when long. The user can then see the work being
drained and tell a slow run from a stuck one.

## Methodology: five-phase loop

Phases 1-4 run only after the plan is approved (Phase 0).

```
- Phase 0 - Scope. Plan mode: write the plan, submit it for approval.
- Phase 1 - Research. One batched task call of harness-research agents.
- Phase 2 - Plan. build_pipelines.py -> waves -> todo list.
- Phase 3 - Execute, pushed by the DAG: prompt -> pipeline per finding,
            review gate per wave, retries, then the serial Verify step.
- Phase 4 - Wrap. Report into the PR body; close the todo list.
```

Waves group findings for review and reporting. They are not barriers: a
finding runs when its own dependencies are done.

### Phase 0 - Scope (plan mode)

1. Enter plan mode. Write `local://<slug>-plan.md` containing: the
   objective (one sentence), out of scope (temptations to resist), the
   definition of done, the failure budget per finding (default 2 retries),
   the repo's hotspot files and who owns them, where the serial Verify step
   sits, and the preconditions result below.
2. Submit it by writing the slug to `xd://propose`
   (resolve-tool-runtime.md:7,39). Plan approval rides only on that write.
3. Plan mode is read-only and rejects `isolated` (task.md:35,114), and
   approval may clear or compact the conversation. The plan file must
   therefore be self-contained. The approved-plan reference is handed to
   every subagent automatically (task.md:116,201); per-wave extras go in
   the batch `context` field.
4. Headless runs use `--plan-yolo --plan-yolo-into default`
   (cli-reference.md:133-134). `--plan-yolo` alone executes on the `smol`
   role, which would run every wave of the orchestrator on the cheapest
   model; `--plan-yolo-into default` keeps the orchestrator on the default
   role.

#### Preconditions - record the result in the plan

Verify before submitting; each one fails awkwardly mid-run if found late:

- `omp config get task.maxRecursionDepth` prints at least 2 (3 when an
  orchestrator runs as a subagent; task-agent-discovery.md:328; settings.md:48,69).
- `omp config get task.isolation.enabled` prints true and the repo is a git
  repo (task.md:35, 138-139).
- `omp config get async.enabled` prints true (settings.md:623).
- The `eval` tool is available for the push driver. If not, record
  `SCHEDULING=manual` and use the no-driver fallback.
- Every `harness-*` agent, as generated by the omp build, declares
  `model: "@<role>"`, and `harness-pipeline` declares the `spawns` line
  above. Exactly four agents also declare `structured: true` and an
  `output` schema: `harness-research`, `harness-pipeline`, `harness-review`
  and `harness-recovery`. The other four (`harness-impl`, `harness-test`,
  `harness-debug`, `harness-prompt`) correctly have neither. `structured:
  true` plus `output` is what gives those four agents `yield` and schema
  validation while `task.structured` is off; it does not unhide the
  caller-side `outputSchema`, which stays hidden while `task.structured` is
  off (task-agent-discovery.md:46,290). If any expected declaration is
  missing, stop and tell the user to re-run the installer.
- Review gate reachable: `gh auth status`, `git remote get-url origin`, and
  an LLM key for PR-Agent. If any fails, record `REVIEW_MODE=fallback` (the
  bundled `reviewer` agent with security-focused instructions) now; do not
  discover it at the first gate.
- A test runner exists (check `package.json`, `pyproject.toml`,
  `pubspec.yaml`), and the dependency and build-artifact state is current
  (no stale installs); a stale environment reads as a wall of code errors.

### Phase 1 - Research (parallel)

ONE batched `task` call: one item per slice, `agent: "harness-research"`,
non-overlapping scopes (three is usually right, never more than five), the
shared `context` pointing at the approved plan. Each yields JSON conforming
to `schemas/findings.schema.json`.

Give each slice its own id block in its `task` text: ResearchA numbers
F101, F102, ..., ResearchB F201, F202, ..., ResearchC F301, ... (the schema
pattern `^[A-Z]+\d+$` allows this). Tell each slice to number its findings
from its block and to use those ids in `depends_on`. Ids must be unique
across slices, because `build_pipelines.py` rejects a duplicate id (exit 2,
`Duplicate finding ID F01`). A cross-slice `depends_on` is not possible (a
slice cannot know another slice's ids); the script derives cross-slice
ordering from `touches_files` overlaps.

Every finding declares `depends_on` and `touches_files`. Do not drop
legitimate findings to hit a line target. Hand every slice the research rules
of the [minimal-depth decision
tree](#minimal-depth-decision-tree-applies-to-every-run) verbatim. Optionally
deduplicate and pre-filter findings with the `decision` tool before exporting
(see [Jev decision calls](#jev-decision-calls-the-decision-tool)).

Read fields with JSON-path reads, for example
`read agent://ResearchA/findings/0/depends_on` (task.md:96). Never paste
findings back into your own context.

### Phase 2 - Plan (deterministic)

The structured result of each research agent is persisted as a sidecar
`<id>.json` next to `<id>.md` in the session artifacts directory
(task.md:94-95). `realpath agent://<id>` in `bash` prints the physical path
of the `.md` (bash.md:196), so export the findings and build the plan.
A slice that found nothing yields `{"findings": []}`, which is valid. If
every slice is empty, research has answered the objective with "nothing to
fix": do not run the script (it exits 2 on a zero total), skip Phase 3, and
go straight to Phase 4 reporting that result. Otherwise:

```bash
d=$(dirname "$(realpath agent://ResearchA)")
python3 skill://create-harness/scripts/build_pipelines.py \
  --findings-json "$d/ResearchA.json" "$d/ResearchB.json" "$d/ResearchC.json" \
  --format json --output local://pipelines.json
```

The script emits `{title, waves:[{findings:[...]}], todo_init}`. Edges come
from explicit `depends_on` AND file-conflict overlaps in `touches_files`;
waves are topologically sorted (higher severity first, more dependents
first, smaller scope first). It exits non-zero on validation failures:

- **Cycle detected**: a `depends_on` is wrong, or two findings should merge.
  Re-examine the findings; this is a research output bug.
- **Shared files in one wave**: a script bug, since it should have pushed
  one finding later.

Then initialize the work list from the emitted `todo_init`: call `todo` with
`{op:"init", list:[...]}` exactly as emitted. Waves are phases (`Wave N`);
each task content is an exact, unique string of the form
`F01 - <title>` with an ASCII hyphen-minus separator (todo.md:22,162).
`todo` lookups are exact string matches, so copy the strings from
`todo_init` rather than retyping them.

### Minimal-depth decision tree (applies to every run)

Wall-clock time is set by **depth** (the length of the longest dependency
chain), not width, because independent units run side by side. Each extra
level adds a full prompt, runner and review cycle. Design the findings so the
chain is as short as possible and as wide as the work allows. Target **at
most three waves**; a deeper plan must be justified line by line from the
depth report.

**Rules for research (put them in every `harness-research` task):**

1. **`depends_on` is for consumption only.** A finding depends on another only
   when it reads a type, column, function, route or file that the other one
   creates. "Logically after", "same area" or "nicer in this order" is not a
   dependency.
2. **Contract first.** When several findings consume one new shared contract
   (shared types and schemas, a migration, an API shape), carve the contract
   out as ONE small finding of its own, with no consumers. Every consumer then
   depends only on it, which gives depth 2 however many consumers there are.
   Never let a consumer finding also own the contract.
3. **Split by file ownership.** One finding owns each file. If two findings
   need the same non-hotspot file, either merge them (the change is one unit)
   or split the shared edit into its own finding, which both then depend on.
4. **Hotspots stay out of `touches_files`.** A hotspot is a file many
   findings touch with a one-line, mechanical edit: route registration,
   barrel exports, the migration journal, the changelog, an index of
   decisions. Name the repo's hotspots in the plan. A finding lists the exact
   line it needs in its `description`, never in `touches_files`. Runners never
   edit hotspots; they are integrator-owned: one integrator (a `task` agent,
   or the orchestrator for a few lines) applies the lines after the work
   merges. A hotspot in `touches_files` serialises every finding that names
   it.
5. **Order-sensitive artefacts are hotspots or contract.** Migrations take
   sequential numbers, so only the contract finding writes one. If two
   migrations are genuinely needed, they both belong to the contract finding.

**Rules for the orchestrator (Phase 2):**

- `build_pipelines.py` orders same-layer file conflicts so that the finding
  heading the longer explicit chain runs first. It emits a `depth` report:
  `critical_path`, `conflict_links` (links on that path that exist only
  because of shared files) and `hotspots` (files three or more findings
  touch).
- **Read the depth report before Phase 3.** For every `conflict_link` and
  `hotspot`, do one of: merge the findings, split out the shared edit, or turn
  the file into an integrator-owned hotspot. Re-run the script. Only real
  `depends_on` links should remain on the critical path. Rewriting
  `depends_on` or `touches_files` in the exported JSON is the orchestrator's
  job; record each change in the plan file.
- Width is bounded only by what the machine can carry (about six concurrent
  isolated runners on a laptop). Units beyond the cap queue inside the driver
  or batch: that adds time within the level, never a level or a review gate.
- Do not shrink the tree by deleting work. Flatten it by restructuring
  findings, never by deferring them.

### Phase 3 - Execute (pushed by the DAG)

The orchestrator spawns exactly two kinds of agent before the review gate:
prompt authors and pipeline runners. Each unit below is released by the
scheduler described above, the moment its inputs exist.

**(a) JIT prompts.** `agent: "harness-prompt"`, `name: "PromptF0N"` per
finding. Each writes its prompt to `local://prompts/F0N-<slug>.md` (the
`local://` root is shared with subagents, task.md:38,196) and returns the
path. Author a prompt as soon as the finding's spec is known, even while its
predecessors are still running. When a predecessor's landed result changes a
contract the prompt relies on, refresh it with `write agent://PromptF0N`
rather than re-spawning. Each prompt includes the verbatim rule: "Subagents
NEVER run anything that compiles, type-checks, lints, builds or executes
tests: no test files (not even your own), no tsc/eslint/pytest/vitest/jest,
no builds, no containers. Write the code and tests, then verify by reading
your diff. The orchestrator runs typecheck, lint and all suites ONCE at the
end and routes failures back to you." When a review flags a class of bug,
every later prompt gets that class as an explicit checklist item. Repos may
publish a suite-cost table in their `AGENTS.md`; pass it into every prompt.

**(b) Review channel.** Push the wave's branch and create or update a draft
PR (`gh pr create --draft` first time, `git push` later), or honour
`REVIEW_MODE=fallback`.

**(c) Pipelines.** `agent: "harness-pipeline"`, `name: "PipelineF0N"`,
`isolated: true`, one per finding, so same-level findings implement in
parallel without racing the working tree (task.md:35,138-139). Merge-back is
governed by `task.isolation.merge` and `task.isolation.apply`; a conflict or
failed merge surfaces in the task result and recovery artifacts are preserved
(task.md:117,203). Each runner yields `schemas/pipeline-verdict.schema.json`.
Always use the ids the call actually returned (they may be uniquified;
children are prefixed by their parent id, for example
`PipelineF01.ImplF01`). Read verdicts with `read agent://PipelineF0N/status`
and `/blocker`.

- **Isolated runners branch from committed state.** An uncommitted tree is
  invisible to them. Commit landed work before releasing its dependents, and
  tell every runner not to write outside its own worktree: edits to the main
  tree are not in its diff and collide with the merge-back.
- **DONE means implemented and self-reviewed, not verified.** The verdict
  schema rejects `DONE` unless `tests.result` is `"pass"` or `"not_run"`;
  `fail` is never DONE. `not_run` is the default: tests were written, not
  executed (`passed`/`total` 0, `added` = tests written). `pass` is allowed
  only if the orchestrator itself ran the finding's tests. A runner whose
  result fails that validation violated its contract: treat it as BLOCKED and
  retry it under (e).
- **Cap and serialise.** Cap concurrent runners to what the machine carries
  (each isolated worktree plus its language servers costs RAM). Serialise
  findings that generate migrations or any other shared, order-sensitive
  artefact.
- **Keep `todo` current** as verdicts arrive: `done` on the finding's task
  for DONE; `block` with a `reason` for BLOCKED (todo.md:24-26).

**(d) Review gate, once per wave.** When every runner of the wave has
returned, spawn `harness-review` from the orchestrator (never from a runner)
with the PR URL, the wave's findings, and the union of changed files. It
yields `schemas/review-verdict.schema.json`. Review runs once per wave over
the whole diff, never per finding: N reviews of the same diff each flag the
others' changes as noise. Dependents do not wait for the gate; if it returns
blocking items that change something they consumed, retry the affected units.
PR-Agent needs a REAL GitHub PR; local
dummy URLs are rejected. Always pass `CONFIG__MAX_MODEL_TOKENS=400000`
through to the review run, because the default silently prunes a large
diff, and ask the review agent to confirm the focus files were in the
reviewed diff.

- PASS: `todo` `done` on `phase: "Wave N"`.
- NEEDS_FIX: for each finding with blocking items, retry that finding's
  runner under (e) with the items, then re-run the gate. Advisory items go
  in the report and do not block.
- BLOCKED: fall back to the bundled `reviewer` agent with explicit
  security-focused instructions.

**(e) Retries.**

One rule. Pipeline runners are spawned `isolated: true` and are retried
**cold**: a failed or NEEDS_FIX runner gets a fresh runner. omp can revive
isolated agents with their workspace (task.md:54,126), but whether a second
patch capture re-applies cleanly after the first one merged is unverified,
so a fresh runner is the safe retry. A non-isolated agent (for example
`harness-prompt` or `harness-research`) is retried **warm**.

- **Warm** (non-isolated agents only) = `write agent://<returned id>` with
  the failure text, then `wait`. It revives the parked agent with full prior
  context (task.md:128,197). A run that dies instantly on a transient
  provider error before any edit is retried warm.
- **Cold** (every isolated runner) = spawn `harness-recovery` with `task` text
  naming the failed agent id and telling it to read `history://<failed-id>`
  (task.md:97,197). It yields `schemas/recovery.schema.json`.
  `revised_prompt_path` is a `local://prompts/F0N.recovery-N.md` string, or
  `null` only when `failure_mode` is `genuinely_blocked`; in that case
  escalate to the human and do not respawn. Otherwise spawn a fresh runner
  (new `name`, for example `PipelineF0N-r1`, isolated) on the revised prompt.
  For a NEEDS_FIX with no failure to diagnose, skip `harness-recovery`: the
  fresh runner's `task` text carries the review items. The budget per finding
  comes from the plan file.
- A finding BLOCKED past its budget is deferred, with its dependents, by
  default: `todo` `drop` with a one-line reason.

#### Test authoring gate

Mandatory for every finding and it lives inside the runner. The gate checks
that tests were AUTHORED, not that they ran: every finding must ship tests
that fail on pre-fix code and pass on post-fix code, argued from the diff
(the test agent records the argument per test), and that cover the edge
cases in the finding. Neither the orchestrator nor a runner may mark a
finding done without tests written for it, skip the step to save time, or
release dependents while a finding has impl done but tests not written.
Execution happens in the Verify step, by the orchestrator alone: a
finding's tests are `not_run` until then. If tests cannot be written (pure
infrastructure), the test agent documents why and gives a manual checklist;
note the exception in the report.

#### Verify (VERIFY-AT-END): a serial, orchestrator-owned plan step

Verification is a first-class step in the plan, not an afterthought. Because
runners execute nothing, "DONE" is unverified until this step runs.

- **No subagent runs anything.** No subagent (impl, test, pipeline runner,
  debug, recovery, prompt author, coder, fix agent, integrator) executes
  ANYTHING that compiles, type-checks, lints, builds or runs tests: no test
  files (not even the ones it wrote), no `tsc`/`eslint`/`flutter
  analyze`/`mypy`/`pytest`/`vitest`/`jest`, no builds, no containers. They
  write code and tests, then verify by reading their own diff (imports used,
  types consistent with the code they call, fixtures match schemas). The only
  exception is a build step another package needs in order to import the
  change. Put the verbatim rule in every subagent prompt; agents otherwise
  "helpfully" run everything, and parallel checks across isolated worktrees
  exhaust a laptop.
- **Between units:** nothing, beyond `git status` / diff sanity. A
  single-package typecheck is allowed only when downstream prompts depend on
  types an earlier unit introduced, and only after checking memory pressure.
  Where unverified work would poison later work, the plan places an earlier
  Verify node; otherwise Verify runs once, after every subagent has finished.
- **Order, one machine task at a time.** (1) Check environment first:
  dependency installs, generated code and build artefacts current. A wall of
  errors is usually environment, not code. (2) Typecheck and lint once per
  package. (3) The full suites once each. Check memory pressure before each.
- **Route failures by area.** Group failures by area; one fix agent per area.
  Areas with disjoint files may be fixed in parallel, because fix agents only
  edit. The orchestrator re-runs just the failing files or the typecheck after
  each fix, repeats until green, then pushes and lets CI arbitrate. A red CI is
  fixed in one batch, not one push per test.
- **Fix at the cause, with care.** Never fix type or lint errors by a bulk
  text replacement across the codebase; use targeted edits or structural
  tools, and read-check the diff of any multi-site change before moving on.
- **No waste.** Never re-run a green suite to double-check, never mirror full
  CI per wave, and never run revert-and-rerun mutation probes against slow
  suites; reason from the diff.
- Only the orchestrator flips `tests.result` to `pass`, and only for findings
  whose tests it ran itself.

### Phase 4 - Wrap

- Run the Verify step if it has not yet run, and only then render the report.
- Render the report from verdict JSON read via `agent://` paths (finding id,
  title, `files_changed`, `tests`, `warm_retries`, `spillover`, review items)
  into markdown at `local://report.md`. Pass it as the PR body:
  `gh pr edit --body-file` (or `gh pr create --body-file`). Resolve the
  `local://` path with `realpath` first if the tool needs a physical path.
- Close the work list: `todo` `done` on remaining phases, `drop` on deferred
  findings with a one-line reason, and `append` a `Wrap` phase (todo.md:29).
- Record decisions the way the repo's `AGENTS.md` says, in the lightest form
  that survives the run: what changed goes in the PR body, and each
  non-obvious decision from the completion logs becomes one memory if the
  repo uses one. Write an ADR or changelog entry only when the repo's rules
  require one for that kind of change, not one per finding.
- Surface the report to the user with a short summary.

## Jev decision calls (the `decision` tool)

Optional. When the `surplus-decisions` extension is loaded (verify `/tools`
lists `decision`), the orchestrator has a `decision` tool for closed-set
judgments over a `state`, cheaper than an LLM round-trip plus JSON parse. The
model it uses is a tool setting, not a harness choice.

- **Orchestrator only**, on structured output it already holds. Subagents
  never call it; their outputs stay deterministic.
- **Uses**, in priority order: semantic dedup of finding pairs that overlap in
  `touches_files` (collapse above a high threshold, keep the higher
  severity); a false-positive pre-filter before findings enter the DAG
  (a veto, never a rewrite of the researcher's severity); and triage of review
  items into blocking, advisory and nit before re-running a gate.
- **Advisory and fail-open.** It never overrides a structured verdict or a
  deterministic step, never runs inside `build_pipelines.py`, and is not a
  security boundary. A missing key or an error means "no opinion": fall
  through to the existing path.
- **Batch, don't loop.** One `state` carries many findings and questions.

```js
decision({
  state: "F101: <summary>\nF302: <summary>",
  questions: [{ name: "same", type: "noul",
    instructions: "Are these two findings the same root cause?" }]
})
```

## Schemas and scripts

Schemas live at `skill://create-harness/schemas/`: `findings.schema.json`,
`pipeline-verdict.schema.json`, `review-verdict.schema.json`,
`recovery.schema.json`. The DAG builder is
`skill://create-harness/scripts/build_pipelines.py`. The orchestrator spawns
`harness-research`, `harness-prompt`, `harness-pipeline`, `harness-review` and
`harness-recovery`; only `harness-pipeline` spawns `harness-impl`,
`harness-test` and `harness-debug`, enforced by the `spawns` allowlist and
needing `task.maxRecursionDepth` of at least 2 (3 when an orchestrator runs as a subagent).

## Anti-patterns to avoid

1. **The parent doing the work itself.** If the parent writes code instead of
   orchestrating, that is a chat, not a harness.
2. **One mega-subagent doing research, implementation and tests.** It loses
   the context isolation that is the point.
3. **Hand-writing prompts** instead of a prompt author per finding.
4. **Serial-by-default or parallel-without-a-graph.** One finding per level
   means dependencies were over-declared; parallel findings that touch the
   same file race their diffs and one loses.
5. **Polling or manual rescans.** If you are scanning for ready work, the
   scheduler is not pushing. Fix the driver, or fall back to handling every
   delivery as an event.
6. **Idling with ready work, or forcing work that is not ready.** Both are
   scheduling bugs.
7. **Trusting acknowledgements.** "N spawned" and a runner's "DONE" are
   claims; confirm liveness and verify.
8. **No recovery role.** Every harness eventually has a subagent that times
   out, runs out of tokens, or returns empty.
9. **Cold-retrying a non-isolated agent, or warm-retrying an isolated one.**
10. **Findings without severity, file:line, `depends_on`, `touches_files`.**
    The DAG builder cannot schedule them and the prompt author has nothing to
    anchor on.
11. **Skipping the Verify step.** "It compiles" is not "it works", and "tests
    written" is not "tests pass".
12. **Spawning `harness-impl` / `harness-test` / `harness-debug` from the
    orchestrator.** It pulls every gate transcript into your context and
    drops the per-finding retry loop.
13. **Raising `task.maxRecursionDepth` past 3 "for parallelism."** Depth is
    not a concurrency knob; extra depth buys unbounded multiplicative
    fan-out (2 suffices for a top-level orchestrator; 3 allows a delegated orchestrator).
14. **Reviewing per finding instead of per wave.**
15. **Re-pasting agent output into your own context** instead of reading
    `agent://<id>/<path>` for just the field you need.
16. **Runners or agents editing hotspot files**, or **bulk text replacement to
    silence errors.**

## Closing checklist

- [ ] The plan was approved and still matches what was actually done
- [ ] Every `todo` task is closed (`done`, or `drop` with a reason)
- [ ] Every finding has a verdict with tests authored (fail-pre/pass-post by
      argument), or a documented exception for untestable findings
- [ ] Every wave got exactly one review pass that ended PASS (or a recorded
      fallback review)
- [ ] The Verify step ran serially (environment check, typecheck and lint per
      package, then the full suites) and is green. No subagent ran anything;
      fix agents only edited
- [ ] The PR body contains the report, including deferred findings with a
      one-line rationale
- [ ] Decisions recorded per the repo's `AGENTS.md`

## Where omp differs

1. **No export-agent-output-to-file tool.** The closest real mechanism is
   the `<id>.json` sidecar located via `realpath agent://<id>`
   (bash.md:196, read.md:92).
2. **`isolated` is unavailable in plan mode** (task.md:35), so Phase 0 cannot
   dry-run an isolated spawn.
3. **`todo` is orchestrator-only** (todo.md:171); runners cannot tick their
   own tasks. The driver's state is the scheduling truth; the orchestrator
   mirrors it into `todo` for the user.
4. **Isolated runners are retried cold.** omp can revive them with their
   workspace (task.md:54,126), but a second patch capture after the first
   one merged is unverified, so a fresh runner is the safe retry.
5. **`harness-review` needs a real PR.** There is no local-diff review mode;
   without a pushable remote the gate degrades to the bundled `reviewer`.
6. **Push scheduling needs the `eval` tool** and a started driver. Plan mode
   is read-only, so start the driver after approval.
