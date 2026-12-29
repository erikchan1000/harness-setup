---
name: long-horizon-orchestration
description: Playbook for multi-phase /teamwork and harness runs with micro-task parallel fan-out, canary batching, and recovery. Use for complex multi-wave projects.
license: MIT
---

# Long-Horizon Multi-Agent Orchestration

Plan, shard, verify, and recover complex multi-phase projects without burning hours on stale inputs, serial idle time, API outage loops, or uncapped QA churn.

Load the bundled reference on demand when you need concrete templates, reusable batch-runner code, or the P0/P1/P2 triage rubric:

| Need | Read |
|---|---|
| 66h -> 15h anti-patterns table, reusable canary/early-abort Python workflow skeleton, P0/P1/P2 severity rubric, and Linear/git milestone handoff checklist | `references/orchestration-patterns.md` |

---

## 1. Hour-0 Preflight Protocol (Prevent 50%+ of Rework Before Writing Code)

Execute these four steps before spawning implementation or generation workers:

1. **Physically Delete or Quarantine Stale Sources.**
   - Never leave superseded canon assets, draft schemas, old mocks, or legacy fixtures in active paths where parallel workers can silently read them.
   - Delete them outright or move them to an explicit `_archived/` directory outside the default search glob.
2. **Lock Authoritative Inputs by Hash or Explicit Contract.**
   - Record exact paths and SHA-256 hashes (or git SHAs / schema versions) of locked specs, hero references, or canonical schemas in one machine-checked lockfile (`canon_lock.json` / `SPEC.md`).
   - Make every generator, extractor, and verifier assert that lockfile at startup and fail in `< 1 second` on any mismatch.
3. **Research Industry Solutions & Pull Reference Data First.**
   - Before writing custom procedural code, rigging logic, animation curves, or complex migrations, search the web (`search_web` / `brave-search` / `context7`) for how production teams solve the problem and check for open-source reference datasets/libraries (e.g., MIT/CMU BVH motion clips, official SDK migration guides, reference schemas).
   - Pause dependent downstream workers until research completes, then broadcast findings to every worker in the wave.
4. **Author Upfront Invariant Verifiers & Synthetic Regression Probes.**
   - Define every hard invariant up front (correctness, schema parity, visual/halo/clipping bounds, performance budgets, forbidden paths) rather than adding checks reactively after each failed pass.
   - Validate the verifier itself with **synthetic regression probes** (deliberately corrupted inputs) proving every detector fails loudly before trusting a green pass.

---

## 2. Micro-Task Decomposition, Maximum Parallel Fan-Out & Serial-Overlap Scheduler

Wall-clock time on long `/teamwork` and harness runs is dominated by serial chains and coarse workers, not worker count. Apply this mandatory two-step loop to **every task in every milestone** (M1 through MN):

### Mandatory Two-Step Micro-Task Loop (Every Task, Every Milestone)
1. **Break Every Larger Task Into Atomic, File-Disjoint Micro-Tasks:**
   - Before spawning implementation workers for a milestone, decompose every ticket, domain, or subsystem into its smallest file-disjoint micro-tasks: 1 monolith/file/SCC/screen/page/N+1-fix per worker, or small homogeneous batches of `~3–8` files per worker.
   - **Never hand an entire ticket, domain, or 20–50 file sweep to 1–2 coarse workers**, and never collapse back to coarse workers in later milestones (M2/M3/M4).
2. **Distribute Micro-Tasks Across as Many Parallel Subagents as Possible:**
   - Fan out all file-disjoint micro-tasks simultaneously in one wave (targeting **20–35+ concurrent non-compiling workers per wave** on large milestones, or 1 worker per independent micro-task on smaller tasks).
   - **Recursive Sub-Sharding (Depth 4):** Any worker whose assigned slice still contains `>3` independent subtasks MUST recursively split and fan them out via `invoke_subagent` or `run_workflow` (`/teamwork` shell frames are transparent to depth accounting).

### Split Work Into Two Lanes
- **High-Concurrency Lane (20–35+ parallel micro-workers, depth-4 recursive sub-sharding):** Read-only codebase audits, architecture/spec mining, file-disjoint code edits, test authoring, asset extraction, Linear/doc updates, and independent cold-start code/visual reviews.
  - Assign strictly **file-disjoint ownership** (or isolated `branch`/`share` workspaces) so concurrent editors never race on the working tree.
  - Instruct every editing micro-worker: **never run local compilers, linters, heavy renders, or test suites** — verify syntax/diffs by inspection and hand off to the orchestrator (`VERIFY-AT-END`).
- **Strictly Serial Lane (`concurrency = 1`):** Compilers, typecheckers (`tsc`, `swiftc`, `flutter analyze`), heavy builds/renders (Blender, Xcode), asset exporters, and full test/golden suites. Never run two heavy suites concurrently on one workstation (causes RAM/swap thrashing and false timeouts).

### Overlap Serial Verification With Zero-Conflict Prep
Never idle the entire team behind a 5–15 minute serial build or test suite. While a serial gate runs, overlap strictly zero-conflict tracks in parallel:
- Read-only audits for the next milestone/phase.
- Authoring manifests, test specs, or scripts in separate paths/scratch directories.
- External research, billing/model checks, or issue-tracker documentation.
- Keep only repo-mutating workers that touch files read by the running build/test queued until the serial gate clears.

---

## 3. Sub-5-Second Pre-Checks & Single-Shot External Publishing

### Fail Fast Before Heavy Serial Runs
Before launching a multi-minute Blender render, full Flutter test suite, or multi-package build, run fast (`< 5s`) pure-script pre-checks that catch 80% of mechanical errors immediately:
- Syntax & import checks (`py_compile`, JSON schema validation, lockfile hash check).
- Geometry, bounding-box, safe-envelope, weight-sum, or contract assertions.
- Targeted unit tests for only the changed module before invoking the full suite.

### Verify Locally First; Publish Externally Once
Never iterate `_v1` -> `_v2` -> ... -> `_v13` directly against external design boards (Paper, Figma), PRs, or production buckets:
1. Render consolidated local contact sheets / diff strips / preview artifacts.
2. Pass all automated verifiers AND cold-start visual inspection locally.
3. Publish to external boards or upload final artifacts **once** (with cache-busted filenames if an external tool caches by filename).

---

## 4. Resilient External & Rate-Limited Batching

For any multi-item external API, image/video generation, or rate-limited workflow (full Python skeleton in `references/orchestration-patterns.md`):

1. **Run a 1-Job Canary First.** Never fire a 20–50 job manifest blindly into an unknown quota window or server capacity outage. Verify 1 job succeeds end-to-end first.
2. **Make Every Batch Idempotent.** Check whether each target output file already exists (`size > 1024 bytes`) and skip completed items automatically so retries never re-pay for landed outputs.
3. **Chunk With Pauses & Abort Early on 429 / 503.**
   - Run small chunks (`batch_size = 3–5`, `chunk_pause_s = 6–10`) with per-job timeouts (`150–300s`).
   - Set an outer `abort_all = True` flag to break out of **both** batch and retry loops immediately on `HTTP 429` (`RESOURCE_EXHAUSTED`) or **2 consecutive zero-success `HTTP 503` batches**.
4. **Schedule Backoff Timers Instead of Spinning.** When a 429 reset time or 503 capacity dip hits, schedule a clean one-shot timer (`schedule`) to run a 1-job canary after backoff rather than hammering the endpoint for 30 minutes.
5. **Respect Spend & Safety Gates.** Confirm exact credit/cost estimates before spending paid credits, and sanitize reference inputs (e.g., clothed-below-neck anchors for head/hair generation) so automated safety filters do not stall batches.

---

## 5. Two-Stage Cold-Start QA & P0/P1 vs. P2 Cap

Combine deterministic verification with independent cold-start review, while preventing diminishing-returns polish loops:

### Gate 1 — Deterministic Serial Verification
- Run all linters, typecheckers, contract/parity verifiers, unit/integration tests, and golden checks serially on the untouched final tree.
- Record exact commands, exit codes, pass/fail counts, and artifact paths in `GATE_RESULT.md`.

### Gate 2 — Cold-Start Independent Reviewer & Challenger
- Spawn fresh-context reviewers (and for visual/UI/animation work, inspect rendered multi-frame contact sheets and screen goldens via `read_file`) who did **not** author the implementation.
- Pair qualitative review with a **Challenger** that runs targeted empirical probes against edge cases and boundary conditions.

### Severity Triage Cap (Stop Unbounded Rebuild Loops)
Classify every Gate 2 finding before triggering another serial rebuild cycle:
- **P0 (Blocker) & P1 (Major Defect):** Broken tests, data/state corruption, security/privacy risk, visual clipping, mesh warping, backward joints, body poke-through, visible halos, frozen animations, wrong assets. **Must fix to 0 before sign-off.**
- **P2 (Minor Polish):** Tiny cosmetic blemishes (`<= 4 px` faint AA specks on extreme secondary frames, micro-nits that do not affect usability or primary screens). **Fix in Round 1–2 if cheap; after Round 2, log residual P2 items to Linear/issue tracker and ship cleanly** instead of burning Rounds 5–8 of 30-minute serial rebuilds.

---

## 6. Multi-Session Continuity, Milestone Commits & Recovery

Long runs cross quota windows, context compactions, and server restarts. Keep state durable on disk:

- **Persistent State Folder:** Maintain compact, always-current files (`ORIGINAL_REQUEST.md`, `BRIEFING.md`, `SPEC.md`, `PEERS.md`, `GATE_RESULT.md`) so a fresh orchestrator can resume from exact completed milestones without redoing verified work.
- **Clean Milestone Local Commits:** Once a major phase passes Gate 1 + Gate 2, group changes into clean, logical local commits (e.g., tooling/rig, assets, app runtime) and update Linear/issue tracker statuses (`Backlog` -> `In Progress` -> `Done`) with exact proof metrics.
- **Hard Guardrails:** Never run `git push` unless explicitly authorized by the user; never mutate sibling worktrees or out-of-scope repos; preserve `.blend1`/backup artifacts when recovering from accidental GUI overwrites.
