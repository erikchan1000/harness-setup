# Long-Horizon Orchestration Patterns & Templates

Concrete anti-patterns, reusable batch-runner code, severity rubrics, and milestone handoff checklists distilled from real multi-day agentic runs.

---

## 1. Anti-Patterns vs. Production Patterns (Real Wall-Time Impact)

| Anti-Pattern Observed | Typical Wall-Time Cost | Production Pattern |
|---|---|---|
| Leaving superseded bases/specs on disk during cleanup | 10–16 hrs (multi-iteration rework) | Physically delete/quarantine at Hour 0 + assert SHA-256 lockfile at startup |
| Handing whole tickets/subsystems (20–50 files) to 1–5 coarse workers | 4–12 hrs (long-tail stragglers & context thrash) | Break every milestone task into atomic file-disjoint micro-tasks (`1` unit or `3–8` files each) and distribute across `20–35+` parallel workers (+ depth-4 recursive sub-sharding) |
| Writing custom procedural rigging/curves before web research | 10–14 hrs (20+ trial-and-error rounds) | Research industry standards & pull open-source reference datasets before coding |
| Running 10-min serial builds to catch mechanical typos/clips | 5–8 hrs | Run `< 5s` pure-script pre-checks (schema, bbox, hash, targeted unit test) first |
| Hammering 20–50 jobs into an HTTP 429/503 API outage | 6–12 hrs | 1-job canary -> idempotent skip -> `abort_all` after 429 or 2 empty 503 batches -> backoff timer |
| Uploading `_v1`..`_v13` drafts to Paper/Figma/PRs mid-iteration | 4–8 hrs | Verify 100% locally on contact sheets/diff strips first; publish externally once |
| Idling independent Phase B/C work during Phase A serial tests | 3–6 hrs | Overlap serial `concurrency = 1` gates with zero-conflict read-only audits & prep |
| Running Gate 2 Rounds 5–8 on `2–4 px` faint AA specks | 5–8 hrs | Enforce **P0/P1 vs. P2** rubric; log residual P2 items to Linear after Round 2 |

---

## 2. Reusable Resilient Batch Workflow Pattern (Canary + Early-Abort + Idempotent Skip)

Use this control loop whenever fanning out rate-limited external APIs or image/video generation manifests:

```python
# 1. Idempotent pre-filter: never re-run already-landed valid outputs
pending = [
    j for j in jobs
    if not (os.path.isfile(j["output_path"]) and os.path.getsize(j["output_path"]) > 1024)
]

# 2. Outer abort flag breaks BOTH batch and retry loops on hard outage
abort_all = False
for attempt in range(MAX_RETRIES + 1):
    if not pending or abort_all:
        break
    next_pending = []
    consec_503_batches = 0

    for start in range(0, len(pending), BATCH_SIZE):
        chunk = pending[start : start + BATCH_SIZE]
        batch_res = await parallel(chunk, run_one)
        ok_n = sum(1 for r in batch_res if r.get("ok"))

        quota_hits = sum(
            1 for r in batch_res
            if not r.get("ok") and any(
                k in str(r.get("error", ""))
                for k in ("RESOURCE_EXHAUSTED", "quota exceeded", "quota will reset", "HTTP 429")
            )
        )
        cap_503_hits = sum(
            1 for r in batch_res
            if not r.get("ok") and any(
                k in str(r.get("error", ""))
                for k in ("HTTP 503", "UNAVAILABLE", "No capacity available")
            )
        )

        for job, r in zip(chunk, batch_res):
            results_by_id[job["id"]] = r
            if not r.get("ok"):
                next_pending.append(job)

        if quota_hits >= max(2, len(chunk) // 2):
            abort_all = True
            break

        consec_503_batches = consec_503_batches + 1 if (ok_n == 0 and cap_503_hits == len(chunk)) else 0
        if consec_503_batches >= 2:
            abort_all = True
            break

        if CHUNK_PAUSE_S > 0 and start + BATCH_SIZE < len(pending):
            await asyncio.sleep(CHUNK_PAUSE_S)

    pending = next_pending
    if pending and not abort_all and attempt < MAX_RETRIES:
        await asyncio.sleep(RETRY_BACKOFF_S)
```

When `abort_all` triggers:
1. Save a JSON report with `ok`, `failed`, and exact reset duration if provided by the server (e.g., `"Your quota will reset after 4m54s"`).
2. Schedule a one-shot timer (`schedule`) for `reset_seconds + 30` (or 15–30 min for 503 outages) that runs a **single 1-job canary** before resuming the remaining manifest.

---

## 3. Gate 2 Severity Triage Rubric (P0 / P1 / P2)

| Severity | Definition | Examples | Action |
|---|---|---|---|
| **P0 — Blocker** | Breaks build, tests, runtime, security, or core contract | Failing unit/widget/integration tests, crash/exception, silent fallback hiding broken state, out-of-scope repo mutation, missing required asset | **Must fix immediately** — blocks Gate 2 unconditionally |
| **P1 — Major Defect** | Clearly visible user-facing bug or broken feature | Clipped head/crown/hands in UI, frozen animation, inverted joints, bare-skin poke-through, visible Bedtime white halos, broken cutout, wrong canon base, misaligned eyewear/eyes | **Must fix to 0** — blocks Gate 2 until visually & statistically verified |
| **P2 — Minor Polish** | Subtle cosmetic nit rarely noticed at normal viewing scale | `<= 4 px` faint AA speck (`alpha < 100`) on an extreme secondary stress frame, minor inner-seam roughness behind torso, subtle non-blocking lint style preference | **Fix in Round 1–2 if fast; after Round 2, file as a Backlog issue in Linear with exact file/coordinates and ship cleanly** |

---

## 4. Milestone Closeout & Multi-Session Recovery Checklist

Before closing a phase or handing off across a quota reset / server restart:

1. **State Sync:** Update `PEERS.md` (exact status of every active/completed worker), `GATE_RESULT.md` (exact commands + counts), and `BRIEFING.md` (next 3 concrete actions).
2. **Issue Tracker Sync:** Move completed Linear issues to `Done` with a concise comment listing exact verification counts, commit SHAs, and proof artifact paths; move deferred P2 polish into `Backlog` issues.
3. **Clean Local Commits:** Group changes into reviewable logical commits (e.g., `feat(tooling): ...`, `feat(assets): ...`, `feat(app): ...`), run `git status` on the primary repo and any sibling worktrees to confirm zero bleed, and **never run `git push`** unless explicitly instructed by the user.
4. **Post-Restart Revival:** After any server restart or account re-auth, inspect `GATE_RESULT.md` and `git log -n 5` first — never re-run already-signed-off phases; resume strictly from the first incomplete step.
