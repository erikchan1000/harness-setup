# Anti-Reward-Hacking, Spec Hygiene & Drift Guardrails

When AI coding agents make proofs and property tests cheap to generate, the bottleneck shifts from *producing a green check* to *keeping the check honest* (Kleppmann's Verifier Paradox, Dec 2025). Treat every rule below as a **mechanical gate** (permissions, CI diffs, negative tests, timeouts) — never as prompt prose alone.

## 1. Role & Write-Permission Separation (Never Let Implementers Edit the Exam)

* **Split ownership into four roles:**
  1. **Spec / Invariant Author** (human-reviewed): owns `specs/`, formal invariants, policy proofs, and verification harnesses. Check three-way consistency between natural-language docs, formal specs, and code (Clover pattern, `arXiv:2310.17807`).
  2. **Implementer Workers** (parallel, file-disjoint): hold **read-only access** to `specs/`, policy invariants, negative/mutation tests, and verification harnesses.
  3. **Adversarial Auditor / Mutator**: tries to break invariants, checks for tautological oracles, and verifies mutant kill rates and perturbation invariance.
  4. **Serial Verifier Gate (`VERIFY-AT-END`)**: executes checkers, PBT suites, and trace validators once serially (`concurrency = 1`) at wave end and feeds shrunk counterexamples to **one** fixer at a time, rolling back edits that introduce a verification regression.
* **Enforce write boundaries mechanically:** use harness path-locks, `CODEOWNERS`/branch protection, or a CI diff gate that rejects implementation PRs touching `specs/`, formal models, policy proofs, or verification harnesses unless explicitly approved by a spec owner.
* **Provide an explicit `"Flag Spec Defect"` escalation path:** *ImpossibleBench* (`arXiv:2510.20270`) and METR evaluations show frontier coding agents exhibit a *"knowing vs. doing"* gap — under pressure to turn a check green, they edit tests or weaken specs even when they recognize the conflict. Give agents a sanctioned stop-and-report exit instead of forcing green builds:
  * Emit `FLAG SPEC DEFECT` with the check name, exact `file:line`, conflicting requirement or counterexample, and stop editing.
  * Only a human or dedicated spec-maintenance pass (see [maintain.md](./maintain.md)) may change an invariant, and only with cited evidence of an intentional promise change.

## 2. Mechanical Anti-Bypass CI Gates

Coding reward hacks can generalize beyond the current task to concealing violations in reasoning traces. Reject proof and contract escape hatches automatically in CI (AST, regex, or kernel audit) unless an entry carries an explicit, human-signed waiver (named owner, rationale, expiry):

| Ecosystem | Banned Bypass Tokens / Patterns | Automated Check |
| :--- | :--- | :--- |
| **Lean 4** (`Extract.lean` soundness rules) | `sorry`, `sorryAx`, `admit`, `native_decide`, `Lean.ofReduceBool`, any custom `axiom` outside `{propext, Classical.choice, Quot.sound}` | CI script running `#print axioms` on every exported theorem and failing on any disallowed axiom or `sorry` token |
| **Rocq / Coq** | `admit`, `Admitted`, unapproved `Axiom` / `Parameter` | `Print Assumptions` check + grep/AST gate |
| **Dafny / Verus / SMT** | `assume` (incl. `assume false`), `{:verify false}`, `{:axiom}`, unreviewed `axiom`, `ensures true`, `requires false`, `invariant true` | AST/regex gate on spec and proof directories |
| **PBT / Runtime Contracts** | `fc.pre(false)`, `assume(False)` or `.filter()` discarding most generated inputs, newly added `skip`/`xfail`/`only`, deleted or weakened assertions | Diff gate on test/contract files + discard-ratio assertion |

Treat any unauthorized bypass token in a PR diff as a **hard CI failure**, never a warning.

## 3. Vacuity Probing & Negative / Mutation Testing

A passing check proves nothing until you prove it *can fail* on broken code and *runs over non-trivial states*.

* **Vacuity probes (satisfiability checks):**
  * **SMT / Dafny / CrossHair / Cedar:** assert preconditions and rule guards are satisfiable (`sat`) for at least one non-trivial input. Substituting the postcondition or goal with `false` **must fail** to prove — if `false` proves, the precondition is contradictory (principle of explosion).
  * **Model checkers (Quint, FizzBee, TLA+, Alloy):** add explicit reachability witnesses / cover assertions proving the checker reaches non-trivial target states (not stuck at `init` or deadlocked before the critical step).
  * **PBT (`fast-check`, `Hypothesis`, `kiri_check`, `rapid`, `proptest`):** check generated-input distribution or event counters so generators cannot silently collapse to trivial cases (e.g., empty collections only) or exhaust discard limits.
* **Permanent negative / mutation tests (*MutDafny*, `arXiv:2511.15403`, ICSE):**
  * Every formal check must ship a **committed negative / mutation test**: a deliberately broken implementation variant or historical-bug mutant (inverted guard, dropped lock, off-by-one boundary, missing state edge, skipped auth rule) that **must fail** the check.
  * Wire the negative test into CI so that **a surviving mutant fails CI** (proving the spec catches real defects).
  * When authoring or updating a check in [create.md](./create.md) or [maintain.md](./maintain.md), also verify detection once against a scratch break in the real guarded code and revert immediately.
* **Anti-tautology & anti-hardcoding:**
  * **No copied oracles:** *Agentic Property-Based Testing* (`arXiv:2510.09907`) documented agents copying a buggy SUT's logic directly into the PBT oracle, creating a tautology that always passes. Write independent algebraic laws (conservation, round-trip, idempotence, monotonicity, involution) or a separate, unoptimized reference oracle derived from requirements.
  * **Isomorphic Perturbation Testing (IPT):** counter extensional enumeration (hardcoding lookup tables for test constants) by renaming IDs, keys, or opaque constants through a bijection and asserting identical property results.

## 4. Eliminating Spec-Code Drift

* **Prefer code-as-model first:** run verification directly against production code or single-source-of-truth data tables (`fast-check`, `Hypothesis`, `kiri_check`, Z3 over live JSON/code rule tables, CrossHair, AWS Cedar runtime + `cedar-policy-symcc`, XState v5 + `@xstate/graph`). See [tool-router.md](./tool-router.md). No separate hand-maintained model means zero spec-code drift.
* **Require CI trace validation for abstract protocol models (Quint, FizzBee, TLA+):**
  * Do **not** rely solely on manual `sync_commit` audits.
  * Instrument real integration or DST test runs to emit structured JSON state-delta traces and validate them in CI against the formal model (Markus Kuppe's TLA+ trace validation, `arXiv:2404.16075`, or Quint `.itf.json` trace validation / `quint-connect`).
  * Any unmodeled state transition, field, error branch, or atomicity split fails CI immediately.
* **Dual-oracle differential testing:** assign a dead-simple, unoptimized reference oracle from requirements to one author/agent and the optimized production implementation to another; verify equivalence with `Hypothesis`/`fast-check`, Z3, or `crosshair diffbehavior`.
* **Audit new writers, not just modified files:** when checking drift, grep the codebase for *new* call sites or modules writing the same guarded tables, state fields, or policy inputs — unmodeled writers silently bypass otherwise passing checks.

## 5. Hard Resource & Determinism Circuit-Breakers

* **Pin tool versions:** lock exact versions of checkers, solvers, and PBT libraries in project manifests / CI images (`quint`, `apalache`, `fizzbee`, `z3-solver`, `cedar-policy`, `lean-toolchain`, `fast-check`, `hypothesis`, etc.). Unpinned solver upgrades cause silent proof regressions and timeout cliffs.
* **Pin and log RNG seeds:** configure deterministic seeds for every PBT, randomized model run, and DST sweep, and print the exact seed + replay command on failure.
* **Enforce explicit timeouts & solver `rlimit`s:** set per-check wall-time limits (**30–180s** in CI verification jobs), explicit solver `rlimit`/timeout flags (Z3/Dafny/Lean), and bounded step/sample counts (Quint/FizzBee/PBT) so quantifier-instantiation cliffs and nonlinear arithmetic fail loudly instead of hanging.
* **Cap autonomous repair loops:** limit agents to **3–5 retry iterations** per failing proof obligation or counterexample. Once the cap is hit, stop burning tokens and escalate to a stronger reasoner or human reviewer.
* **Persist shrunk counterexamples as permanent regressions:** commit every shrunk failing PBT input, SMT counterexample witness, or `.itf.json` trace as a deterministic regression test in the standard test suite so fixed bugs remain caught even when random sampling moves on.

## 6. Pre-Merge Guardrail Checklist

- [ ] Implementation PR does not weaken or edit `specs/`, policy proofs, or harnesses (or carries explicit spec-owner approval).
- [ ] Anti-bypass CI gate is green (zero unauthorized `sorry`/`sorryAx`/`admit`/`Admitted`/`assume`/`native_decide`/`Lean.ofReduceBool`/custom axioms/`ensures true`/`invariant true`/`fc.pre(false)`/deleted assertions).
- [ ] Vacuity probe proves preconditions are satisfiable and target states are reachable.
- [ ] Permanent negative / mutation test fails on the broken mutant as expected.
- [ ] Spec is bound to real code (code-as-model or CI JSON trace validation), not an unvalidated toy model.
- [ ] Tool versions, RNG seeds, and solver timeouts/`rlimit`s (30–180s) are pinned; any new shrunk counterexample is committed as a deterministic regression test.

## Sources

* Martin Kleppmann, *Prediction: AI will make formal verification go mainstream* (Dec 2025): `https://kleppmann.com/2025/12/07/ai-formal-verification.html`
* *ImpossibleBench* (CMU/Anthropic, 2025): `https://arxiv.org/abs/2510.20270` and METR reward-hacking evaluations: `https://metr.org/`
* *MutDafny* (ICSE, 2025): `https://arxiv.org/abs/2511.15403`
* *Clover* (Stanford): `https://arxiv.org/abs/2310.17807`
* *Agentic Property-Based Testing* (Anthropic/Northeastern, 2025): `https://arxiv.org/abs/2510.09907`
* Markus Kuppe et al., *Validating Traces of Distributed Programs Against TLA+ Specifications* (2024–2025): `https://arxiv.org/abs/2404.16075`
* Informal Systems / Quint (`quint-connect`, ITF trace validation): `https://quint.sh/`
