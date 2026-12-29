# Arena Mode

Spawn N independent candidates against the exact same task contract, judge them blind across vendors, pick one coherent base, graft the strongest ideas from the losers by hand, and verify once serially.

Open a 6-phase checklist before launching anything: **Frame -> Fan out -> Cross-judge -> Pick -> Graft -> Verify**.

## Default Configuration

- **Contestants (`N >= 2`, default 3):** `gemini-4-neon-xhigh`, `claude-opus-5-5-high`, `claude-sonnet-5-5-high`. Use `inherit` (`gemini-4-neon-high`) for the orchestrator seat or when mirroring parent capability, and `Gemini Helium (High)` for fast generation-bound `coder` slices.
- **Cross-judge pool (default):** `claude-opus-5-5-high`, `gemini-4-neon-xhigh` — pick the **first approved slug from a different vendor family than the parent**.
- **Dropout & slug policy:** If a slug is rejected, swap to the nearest approved slug in the **same** vendor family (see [SKILL.md](../SKILL.md#approved-multi-model-panel)) and record the substitution. Keep at least 2 contestants. If a contestant produces no output, continue with `N - 1` and record the dropout.

## Phase A: Frame

Every candidate receives the **exact same task prompt** — the prompt is the contract.

1. **Define the artifact.** Name the exact output each candidate must deliver (file changes, prototype, module design, or spec).
2. **Write the rubric privately (3-6 gradeable criteria).** Keep the rubric **hidden from contestants** so they solve the problem rather than gaming criteria. Make every criterion concrete and scorable (e.g., "single owner for session lock state", "no silent fallback on malformed payload", "public API <= 4 methods"), not holistic ("feels clean").
3. **Select contestants.**
   - Mix vendor families for architectural/judgment-sensitive tasks.
   - Add more contestants when exploring multiple design directions.
   - Repeat one strong slug when variance/generation quality matters more than cross-vendor perspective.
4. **Isolate outputs (separate before serializing).**
   - Code changes: `Workspace: "branch"` (isolated clone) or `Workspace: "share"` (separate worktree) per contestant. Because `run_workflow` ephemeral `"branch"`/`"share"` workspaces are deleted when an agent finishes, have contestants emit their full patch/diff or save deliverables to `/tmp/arena-<slug>/candidate-<n>/` so Phase C–E can inspect and graft them after teardown.
   - Non-repo artifacts (specs, ADRs, standalone scripts): distinct paths `/tmp/arena-<slug>/candidate-<n>/`.
   - Never share a mutable output file, branch, or `state.json` across contestants.
5. **Anchor shared grounding.** Pass exact paths to specs, target files, or constraints so every candidate reasons from identical facts.

## Phase B: Fan Out (Blind & Parallel)

Spawn all N contestants in **one turn** via `invoke_subagent` (or `run_workflow` `parallel(...)`).

- **TypeName:** `"self"` for end-to-end tasks, `"coder"` (with `Gemini Helium (High)`) for scoped implementation from a concrete spec, or `"deep-reasoner"` for design/algorithm artifacts.
- **Blindness rule:** Do **not** include the rubric, other contestants' names, or hints about a preferred shape.
- **Required worker deliverables:**
  1. The artifact inside its isolated workspace/path.
  2. A short rationale naming: alternatives considered, what was rejected and why, and any invariant or edge case it prioritized.
- **Mandatory `VERIFY-AT-END` instruction in every contestant prompt:**
  > "Do NOT run heavy compilers, typecheckers, linters, builds, containers, or full test suites. Edit files, analyze code, and author tests only. The orchestrator runs verification once, serially, after all contestants finish."

Wait for all contestants to complete before moving to Phase C. Do not peek and steer one contestant with another's draft.

## Phase C: Cross-Judge (Blind, Read-Only, Cross-Vendor)

Spawn **one** read-only judge (`TypeName: "research"` or `run_workflow` read-only step with explicit `"Do NOT edit any files"` in the brief).

1. **Enforce cross-vendor independence:**
   - Determine parent vendor family (`gemini-*` vs `claude-*`).
   - Pick the first approved judge pool entry from a **different** vendor family.
   - An `inherit` entry mirrors the parent model and **never** serves as cross-judge.
   - If the parent's vendor cannot be determined, use the first approved pool slug and explicitly report: *"Vendor independence check did not run (parent vendor unknown)."*
   - If no cross-vendor slug succeeds, skip Phase C, record why, and rely on Phase D's rubric scoring.
2. **Anonymize labels:**
   - Present candidates strictly as `candidate-a`, `candidate-b`, `candidate-c` (randomized order, stripped of model slugs and identifying metadata).
   - Strip self-referential model mentions from rationales before passing them to the judge.
3. **Judge task & output schema:**
   - Read every anonymized candidate end to end.
   - Score **each criterion individually** (pass/partial/fail or 1-5) with exact `file:line` or section evidence.
   - Recommend **one base candidate** and name **up to 2 specific ideas per losing candidate** worth grafting.
   - Flag any candidate that violates a stated invariant or introduces hidden fallbacks.

## Phase D: Pick a Base

The orchestrator reads **every candidate end to end** before deciding — never pick from summaries alone.

1. Score every candidate **criterion by criterion** against the hidden rubric before reading the cross-judge's pick (prevents anchoring).
2. Compare your pick with the cross-judge's recommendation:
   - **Agreement:** High confidence; proceed to Phase E.
   - **Disagreement:** Treat as a bias or rubric-ambiguity alarm. Re-read both rationales and the exact contested code/design sections before breaking the tie. Explain why one argument wins.
3. **Selection principle:** Pick the base a future maintainer can extend most easily **without breaking invariants**.
4. **Tie-breaker:** Prefer the cleaner module boundary, smaller API surface, fewer branches, and smaller diff. Bias toward deletion over scaffolding.

## Phase E: Graft (Coherent Synthesis)

Walk each losing candidate once more strictly for high-leverage ideas (typically 1-2 per loser, not a Frankenstein merge).

- **Graft from first principles:** Fold each chosen idea in by hand so the final artifact reads under **one coherent mental model**. Update types, callers, comments, and rationales consistently — never paste mechanically across incompatible shapes.
- **Check convergence vs divergence:**
  - **Strong convergence** (all candidates arrived at the same core shape): high signal. Ship the consensus shape with minimal or no grafting and note the convergence.
  - **Wild divergence** (incompatible mental models or problem definitions): Phase A was under-specified. **Reframe and re-run** rather than averaging conflicting designs.

## Phase F: Verify (Serial, `concurrency = 1`)

Run verification **once, serially** on the synthesized artifact against the real target — never trust self-reports or proxies ("it compiles" is not enough).

- Execute typecheck, lint, build, and relevant test suites sequentially (one command/suite at a time; check memory pressure first on this 24 GB Mac).
- If verification finds a bug the arena missed:
  - **Missed graft:** a losing candidate already solved it -> return to Phase E and integrate cleanly.
  - **Flawed contract:** no candidate caught it -> Phase A missed an invariant or constraint -> re-frame and re-run.
  - Never paper over a failing invariant with a quick defensive fallback.

## Output Contract

Deliver **one synthesized artifact** plus a concise synthesis note:

- **Base chosen & why:** anonymized label, rubric scorecard summary, and maintainer/invariant rationale.
- **Cross-judge verdict:** agreement/disagreement (or explicit note that Phase C was skipped / vendor check did not run).
- **Grafts applied:** each grafted idea, its source candidate, and how it was reshaped to fit the base.
- **Rejected ideas & why:** notable alternatives left out.
- **Convergence / dropouts / substitutions:** any consensus shape, missing output, or slug swap.
- **Verification result:** exact serial commands run and outcomes.
