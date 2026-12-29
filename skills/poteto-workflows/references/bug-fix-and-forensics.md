# Bug Fix, Investigation, Forensics & Performance

## 1. Bug Fix

Every shipped line must trace to runtime evidence. Belt-and-suspenders that "might help" is a hypothesis, not a fix — revert what evidence refutes.

1. **Reproduce on the matching surface.** Drive Playwright / Chrome DevTools MCP or direct CLI via `run_command` yourself. Ask the user only with a specific reason the surface cannot reach the target. If it won't trigger directly, tighten conditions or instrument until it fires.
2. **Binary-search the cause.** Seed hypotheses from a subsystem trace and `git log`/`git blame` regression history. Each pass, take the split eliminating the most remaining space, gather runtime evidence, and eliminate. Confirm the surviving *mechanism* at runtime before planning the fix.
3. **Plan and implement.** If the fix crosses a function boundary, design the contract first. Delegate implementation to `coder` (`Gemini Helium (High)`) or `deep-reasoner` (`inherit`) with a narrow scope and explicit root-cause mechanism.
4. **Verify on the same surface.** Confirm the original repro now passes. Unit tests prove branch behavior, not bug absence. Wrong-surface or "inconclusive" is not a pass.
5. **Sequence commits.** When a cheap local test path exists, land the failing regression test first and the fix on top (see [feature-and-refactor.md](./feature-and-refactor.md#4-tdd-bug-fixes)). Skip forcing a test if setup is brittle or expensive.
6. **Open a PR** per [shipping-and-pr.md](./shipping-and-pr.md#1-opening-a-pr).

**Report:** what was broken, root cause, fix, matching-surface verification, and verbatim failing-then-passing repro output.

---

## 2. Investigation (Read-Only)

Produces a cited explanation or recommendation, never a code change.

1. Trace the code paths in question and git history for motivation questions.
2. Record `throughput checkpoint: n/a, read-only investigation`.
3. Output either:
   - Explanation: **Overview / Key Concepts / How It Works / Where Things Live / Gotchas**, or
   - Decision: concrete recommendation + **Tradeoffs table**.
4. For "are we sure?" questions, give real judgment with evidence and push back when the premise is wrong.
5. If a code change is needed afterward, hand back to the user and re-route to Bug Fix or Feature.

---

## 3. Runtime Forensics (Live Process)

Instrument the running process; do not theorize from source. Deliverable is a cited diagnosis, not a fix.

1. **Capture live signal on the matching surface:** CPU profile for spinning, heap snapshot for leaks, CDP trace for visual glitches.
2. **Reduce bulk in a subagent** (`Guard the Context Window`): hot-path function, retainer chain to GC root, or loop firing without input. Keep only the reduced finding in the main thread.
3. **Prove the mechanism live.** Inject instrumentation via CDP eval or hotfix the running process without reloading to confirm the hypothesis cheaply.
4. **Map to source:** file, symbol, and exact line allocating or scheduling.
5. Mark `throughput checkpoint: n/a, read-only forensics`. Hand back to Bug Fix or Perf Issue once known.

**Report:** signal captured, reduced finding, live proof, source location, artifact paths.

---

## 4. Trace Forensics (Existing Capture)

Analyze a fixed artifact (`.cpuprofile`, `.json.gz`, spindump, `.heapsnapshot`); do not re-run it.

1. Load with the right parser inside a subagent so raw dumps stay out of main context.
2. **Convert to queryable form first** (e.g., dump samples/frames/nodes into SQLite) before reading.
3. Query hot frames and walk the call tree; for leaks, follow retainer chain to GC root; for spindumps, find the thread stuck on-CPU/blocked and its wait reason.
4. **Attribute to source** via the artifact's own symbols. Unmapped frames are not yet a diagnosis — resolve symbols or state explicitly that the artifact lacks them.
5. If a paired before/after capture exists, diff both to confirm. Otherwise label the finding as strongest supported hypothesis, not confirmed cause.
6. Route to Bug Fix or Perf Issue once diagnosed.

**Report:** artifact + format, reduced finding, source location, artifact paths, paired-capture status.

---

## 5. Perf Issue

Tie every fix to a measurement. Do not estimate perf ceilings from reading source.

1. Capture a baseline on the matching surface. Vet the baseline — and every subsequent run — with the Benchmark Checklist below.
2. **Apply performance mantras in order, cheapest first** (stop when an earlier mantra hits the target):
   1. Don't do it (drop unused work).
   2. Do it, but don't do it again (cache/reuse).
   3. Do it less (batch/reduce frequency).
   4. Do it later (defer off critical path).
   5. Do it when they're not looking (idle/background).
   6. Do it concurrently (parallelize independent work).
   7. Do it cheaper (algorithmic / micro-optimization).
3. Plan from the trace, delegate implementation, review diff, and capture a post-fix trace. Verify each attempt before trying the next.
4. Parse and diff artifacts (e.g., JSON to SQLite). Flag inconclusive or wrong-surface runs.
5. Cite the primary measurement in the PR. For sustained multi-iteration improvement against a target, route to [hillclimb-and-eval.md](./hillclimb-and-eval.md#1-hillclimb).

**Report:** baseline number, post-fix number, delta, limiter, artifact path.

---

## 6. Benchmark Checklist

Run before trusting, reporting, or acting on any perf number. For a quick ballpark requested by the user, one run is enough — still check items 4 and 7 and state it was a single run. Never pick between options from a ballpark.

### Pre-run
- Write down the exact claim you want to ship (e.g., "export is 30% faster at p50 on 60k rows").
- Inspect the measurement script: what it times, counts, and ignores.
- Check host load (`uptime`) and core count (`nproc` / `sysctl -n hw.ncpu`). If busy and uncontrollable, interleave A/B runs so both see the same noise, and disclose it.

### Seven Gates (answer with run evidence, not guesses)
1. **Why not double? (Limiter)** Profile in a separate un-reported run (`top`, `pidstat`, `node --cpu-prof`, `py-spy`, `perf`, `strace -c`). Check whether the load generator saturated first. If a change didn't move the number, the limiter explains why.
2. **Was it tuned?** Run every side with production flags, release builds, realistic batching/pools, and matching cache warmth/versions/data. If one side is untuned, you compared configs, not implementations. Do not pick a winner from an untuned run.
3. **Did it break limits?** Sanity-check arithmetic against disk/network bandwidth, core capacity, and Amdahl's law (removing a 10% slice yields at most ~11% total speedup). Numbers past physical limits measured a cache, no-op, or bug.
4. **Did it error?** Count failures/non-2xx responses and verify output correctness, not just presence. Rejections are often fast; retries/timeouts are slow.
5. **Does it reproduce?** Run ≥5 alternating trials per side (`A, B, A, B, ...`). Report median and range. Gaps smaller than run-to-run spread are "no measurable difference" (use rank-sum/stats for close calls).
6. **Does it matter?** Measure the end-to-end user-waited path alongside any micro benchmark and report the micro slice as a share of the whole.
7. **Did it even happen?** Verify work executed inside the timed region (requests hit server, rows written, bytes read, result consumed). Watch for uniterated generators, unawaited promises, JIT-eliminated results, and timeouts.

### Reporting Format
- Lead with verdict: `faster`, `slower`, `no measurable difference`, or `inconclusive`.
- Include metric + unit, run count, spread/range, and limiter (e.g., `p50 41 ms → 33 ms, median of 7 runs/side, range 32–35 ms after, bound by JSON parsing on 1 core`).
- Mark `inconclusive` if the limiter is unknown, a side was untuned, or gates 4/7 were unchecked — name the gap.
- Keep PR bodies to one primary number; link raw runs/range/limiter in an artifact or notes file.
