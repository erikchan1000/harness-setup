# Hillclimb, Evals, Visual Parity & Prototyping

## 1. Hillclimb

Sustained iterative improvement of one measurable metric against a target (for a one-off fix, use Bug Fix or Perf Issue). Core rule: **one change, one measurement, keep or revert.**

1. **Ground workload & lock predicate.** Trace the target, name realistic workload dimensions (size, history, state, concurrency), and pick a case that reproduces the symptom. Fix one metric, direction, and a checkable stop predicate pairing a target with a minimum attempt floor (e.g., `≥50% better than baseline AND ≥10 iterations`) so lucky early wins don't end the run early.
2. **Build, prove, and freeze the harness.** Run contrasting workloads to confirm sensitivity. Vet the harness with the Benchmark Checklist ([bug-fix-and-forensics.md](./bug-fix-and-forensics.md#6-benchmark-checklist)) before freezing; print error count and work-done count on every run. Record baseline metric (median of N) and a green regression gate before editing anything.
3. **Maintain `decision.tsv` outside git** (gitignored): `id | hypothesis | change | before | after | delta | tests | verdict | note`. Read it before every attempt.
4. **Form architectural hypotheses** naming a specific mechanism (for perf, order by the 7 performance mantras from [bug-fix-and-forensics.md](./bug-fix-and-forensics.md#5-perf-issue)).
5. **Loop one hypothesis per iteration:**
   - Delegate scoped edits to `coder` / `deep-reasoner` (parallel independent hypotheses get separate `Workspace: "branch"`/`"share"` worktrees, obeying `VERIFY-AT-END`).
   - Run the frozen harness and regression gate serially (`concurrency = 1`) in the parent.
   - Keep only if the metric clears noise AND the gate stays green; otherwise revert completely. One commit per kept win (`git add <files>`, never `-A`). Log every row (kept or reverted).
6. **Break plateaus.** After several rejects in a row, pivot category, combine near-misses, re-read source, or try a bolder change. Correctness and simplicity outrank the number: revert wins that break behavior, keep simplifications that hold the number.
7. **Stop only when the predicate is met** or remaining ideas are marginal; never relax the predicate. Surface dead ends rather than spinning.
8. **Open a PR** with accepted commits stacked in landing order.

**Report:** metric + target, baseline → final (% delta), kept vs reverted counts, one line per kept fix, `decision.tsv` path, next best untried idea.

---

## 2. Eval (Blinded Experiments)

Scale design to the change: skip full evals for mechanical fixes. Use only controls that can change the merge decision.

### Blinding Non-Negotiables
- Never put `eval`, `test`, `judge`, `experiment`, `rubric`, `score`, `compare`, `benchmark`, `candidate`, or `arena` in any dir, file, or prompt a candidate sees.
- Candidate prompts must look like organic user requests (goal only, no meta, no chain-eliciting cues asking which skills/principles were used).
- Sanitize dir/slug names; never reveal other candidates exist.
- Judges see sanitized labels only (never model names). Comparing two sets: one judge scores both on one scale; for pairwise judging, swap A/B order across two passes (flips count as ties) and check for verbosity bias.

### Steps
1. **Frame and preregister.** Freeze variants, tasks, deterministic checks, 3–6 criterion subjective rubric, exclusion rule, and promote threshold before running. Pair variant vs unmodified control on identical `(task, model)` cells. Add a negative-control task if over-triggering/bloat is a risk. Run ablations for multi-part edits.
2. **Sanitized environments.** One isolated dir per candidate with organic project context.
3. **Organic prompts & pilot.** Pilot baseline once to eliminate ceiling/floor effects before scaling.
4. **Spawn parallel candidates.** Run `k ≥ 2` independent trials per cell when variance could flip the verdict (report spread / `pass^k`). Dispatch/packing runs on `coder` (`Gemini Helium (High)`). Enforce `VERIFY-AT-END` — heavy builds/tests run serially in the parent.
5. **Deterministic grading first, then blind judge.** Skip the judge when deterministic checks decide the outcome. Use a cross-vendor model as judge when available.
6. **Verify adherence from transcripts, not self-report.** Inspect only conversation IDs created by this run at `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (`transcript_full.jsonl` for truncated lines). Never glob unrelated brain dirs. Confirm treatment read the variant and control had zero contamination. Report intention-to-treat totals before any per-protocol slice.
7. **Read every candidate output end to end.** Disagreement with the judge flags bias or rubric ambiguity. Include blinded baseline-vs-variant pairs when prose/judgment matters.

**Report:** variant, checks/rubric, per-candidate notes, judge verdict, blinded pairs, synthesis, and promote/trim/reject recommendation.

---

## 3. Visual Parity

Pixel-exact equivalence. The baseline is the spec — never edit it.

1. **Establish baseline first (blocking prerequisite).** Capture screenshots across all states before any migration (plus target when matching two implementations). No baseline = no parity claim.
2. **Anti-shortcut rules:** no harness modifications, no baseline tampering, no restructuring components just to pass a diff. Stop and ask if the baseline looks wrong.
3. **Migrate one component at a time.** Shared primitives migrate first as a blocking phase; independent components parallelize in separate worktrees (one owner each).
4. **Verify via image diff** on the matching surface (Playwright / Chrome DevTools MCP). Any nonzero pixel delta is a fail — investigate and iterate until diff is zero.
5. **Open a PR** per component or safe batch.

**Report:** migrated components, diff result per component, baseline harness path, remaining work.

---

## 4. Prototype (Throwaway Design Instrument)

The one workflow where "smallest change" and heavy verification invert: speed over polish, throwaway code, zero tests/abstractions. The real build follows Feature.

1. **Scope the decision** (layout, interaction, density, timing, or empirical fork). No decision = no prototype; route to Feature.
2. **Gather references** if the design space is open (moodboard of themes/palettes/layouts); skip when direction is set.
3. **Build in an isolated scratch dir** separate from production source (e.g., vanilla HTML/CSS/JS or minimal script exercising the exact question).
4. **Put competing alternatives behind one switcher** (buttons or keypress), each variant labeled.
5. **Verify by observation on the matching surface:** screenshot + drive interactions (Playwright / Chrome DevTools MCP) for visual forks; print timing/output for behavioral forks.
6. **Recommend & hand off** to Feature for the real build. State plainly that the prototype is throwaway.

**Report:** variants explored, visual/timing evidence, tradeoffs, recommendation, scratch path.
