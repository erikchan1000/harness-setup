# Question-First Verification Tool Router

Route by the **verification question** and the **project language**, not by hype or favorite prover.

## Routing Principle

1. **Lowest-cost, lowest-drift tool wins.** Pick the lowest tier that directly answers the question against real code or generated traces.
2. **Prefer push-button automation.** Choose property-based testing (PBT), SMT solvers, symbolic execution, and trace-validated model checkers over interactive tactic provers. (In cross-language LLM benchmarks like *VeriCoding*, SMT/auto-active workflows dramatically outperform interactive tactics: e.g., Dafny 82% vs. Verus 44% vs. Lean 4 27%.)
3. **Code-as-model first.** Never hand-model a pure function in a separate proof language when a code-level PBT, SMT, or symbolic check can run directly on the real implementation.
4. **Separate model checking from production drift.** If a Tier 3/4 standalone model is used, pair it with CI trace validation (structured JSON logs or MBT trace replay) so the spec cannot silently rot.
5. **Fast structural baseline first.** Before reaching for any formal tool, keep exhaustive union matching (e.g., TS `ts-pattern` / Rust `match` / Dart sealed classes) and boundary schema validation (Zod/Pydantic/JSON Schema) in place.

---

## Tiered Decision Matrix

| Tier & Question | Primary Default Tools (by Language) | Spec–Code Bridge | Escape Hatch (only when default falls short) |
| :--- | :--- | :--- | :--- |
| **Tier 1 — Zero Drift, Highest ROI**<br>Stateful transitions, async races, concurrency interleavings, crash/offline recovery | **TS/JS:** `fast-check` v4 (`fc.commands` + `fc.scheduler()` + `fc.scheduledModelRun`)<br>**Python:** `Hypothesis` (`RuleBasedStateMachine` + `HypoFuzz`)<br>**Dart/Flutter:** `kiri_check` (`^1.4.0`, stateful + shrinking; *not* `glados`)<br>**Go:** `rapid`<br>**Rust:** `proptest`<br>**Java/JVM:** `jqwik` | Runs directly on real code. Shrinks failing inputs and event sequences to minimal deterministic repros (`{ seed, path }` / `.hypothesis/`). Wrap async SUT promises via `s.schedule()` in TS; drive pure cores or per-run loops in Python (`RuleBasedStateMachine` is sync). | Tier 3 (**Quint** / **FizzBee**) when explicit liveness (`always eventually`), unbounded interleavings, or crash-restart protocols exceed test-harness coverage. |
| **Tier 1 — Zero Drift**<br>HTTP API contracts, schema bypasses, unhandled 500s, multi-tenant BOLA/IDOR | **Any language with OpenAPI:** `Schemathesis` v4 (phased `examples` → `coverage` → `fuzzing` → `stateful`; automatic link inference) | Hits live routes directly; emits minimal HTTP call chain + `curl` repro. Inject dual-tenant auth headers in a custom `APIWorkflow` state machine for BOLA checks. | Policy proofs in Tier 2 (**Z3** / **Cedar**) if authz failures keep leaking across endpoints. |
| **Tier 1 — Zero Drift**<br>Web/TUI UI invariants, multi-step flows, trapped modals, uncaught errors | **Web/TUI LTL fuzzing:** **Bombadil** (Antithesis open-source CDP fuzzer; temporal-logic properties over arbitrary user actions)<br>**Executable TS statecharts:** **XState v5 + `@xstate/graph`** (`getShortestPaths`/`getSimplePaths` driving Vitest/Playwright; use `@statelyai/test` for newer Stately/v6; *not* deprecated `@xstate/test`) | Zero drift: Bombadil drives the real browser via CDP; XState *is* the production state machine (or generates shared event paths for non-TS clients like Flutter integration tests). | Raw TLA+ with `/statechart` Mermaid view (Tier 4) only when design-time multi-actor UI+backend diagrams are needed before code exists. |
| **Tier 1 — Zero Drift**<br>Outbox retries, leases, idempotency, long-running workflows, clock/network faults | **In-process DST (any lang):** `VirtualClock` priority queue + seeded PRNG (`pure-rand` / `random.Random`) + fault-injecting I/O shim (drop, duplicate, reorder, crash)<br>**Temporal workflows:** `Replayer` + time-skipping `WorkflowEnvironment` | Runs real protocol core over faked I/O seams; 1,000s of simulated hours in <2s with exact seed replay. Add dev/test runtime invariant assertions ("TigerStyle") at state/tenant boundaries. | Antithesis (commercial hypervisor DST) *only* when multi-container full-stack chaos justifies external compute and license cost. |
| **Tier 2 — Push-Button SMT / Symbolic**<br>Decision/rule tables, billing/domain math, completeness, non-overlap, bounds | **Direct SMT:** `z3-solver` (Python & npm WASM — call `killThreads(api.em)` on Node exit) or `cvc5` over live JSON/code rule tables (`QF_LIA`/`QF_LRA`/`QF_BV`) | Generates assertions directly from live rule tables — zero hand-copied spec. Proves completeness (no gaps), non-overlap (no double-match), conservation, and monotonicity. | **Dafny** (multi-target codegen) or **Rust + Kani** (shared kernel) if maintaining duplicate rule engines across 3+ languages becomes a recurring drift tax. |
| **Tier 2 — Push-Button Symbolic**<br>Pure Python algorithms, boundary cutoffs, `Decimal` edge cases, refactor equivalence | **Python:** **CrossHair** (+ `icontract`/`deal`, `hypothesis-crosshair`, `crosshair diffbehavior old_fn new_fn`) | Runs concolic Z3 execution directly on typed pure Python functions. Pure Python only (opaque to C extensions like NumPy/Pandas and DB I/O). | Direct Z3 encoding if solver timeouts hit complex branches, or Dual-Oracle PBT. |
| **Tier 2 — Zero Drift**<br>Complex pure logic equivalence & algebraic laws (no exact formula needed) | **Any language (with Tier 1 PBT):** **Dual-Oracle Differential Testing** (dead-simple brute-force reference oracle vs. production code) & **Metamorphic Testing** (idempotency, permutation invariance, monotonicity, tenant non-interference) | Runs real production implementation against an independent simple oracle across 10k+ generated inputs; shrunk counterexample pinpoints exact divergence. | **CrossHair `diffbehavior`** (Python) or SMT equivalence check (Z3/`cvc5`) when random sampling misses razor-thin magic cutoffs. |
| **Tier 2 — Policy Verification**<br>RBAC / ABAC, multi-tenant isolation, entitlement matrices, privilege escalation | **Zero-refactor default:** Direct **Z3** policy-matrix proofs over existing permission tables<br>**Target runtime + verified policy:** **AWS Cedar** (`cedar-policy` + `cedar-policy-symcc`; Lean-verified SMT soundness without writing Lean; native `@cedar-policy/cedar-wasm`, `cedarpy`, Rust, Java) | Z3 checks exported policy matrices in CI. Cedar unifies runtime enforcement and CI proofs (`check_implies`, `check_equivalent`, `check_disjoint`, `check_never_errors`). Cedar is stateless/loop-free: host fetches entity attributes. | **Alloy 6** (Tier 4) for deeply relational, temporal access-control graphs (delegation, break-glass, transitive revocation chains). |
| **Tier 3 — Model Checking + Trace Validation**<br>Distributed protocols, multi-service/multi-device sync, crashes, consensus-lite, liveness | **Primary:** **Quint** (typed TS/Rust-like TLA+ semantics; `quint-llm-kit` agent skills; fast no-JVM `quint typecheck` + `quint run` simulator; Apalache/TLC via `quint verify`)<br>**Lightweight Pythonic alt:** **FizzBee** (zero-JVM static binary; Starlark syntax; `atomic`/`serial`, implicit crash/network faults, `fair` liveness, native Mermaid diagrams, `fizzbee-mbt`) | **Quint:** Export/consume **ITF (`.itf.json`)** traces against structured JSON logs or MBT test drivers (`quint run --mbt --out-itf=...`).<br>**FizzBee:** `fizz mbt-scaffold --lang ts\|py\|go\|java\|rust` (Go most mature; watch Starlark quirks: no `del`, `import`, `is`, tuple unpacking, or `self.x = other.fn()`). | **Raw TLA+** (Tier 4) only when stakeholder-facing Mermaid diagrams (`/statechart`) or existing TLA+ expertise outweighs Quint's static typechecking and JSON trace ergonomics. |

---

## Tier 4 — Top-Tier Escape Hatches (Explicit Justification Required)

Require written justification (why Tiers 1–3 cannot answer the question and who will maintain the spec) before adopting any tool below:

| Tool | When Justified | Real Cost / Operational Constraints |
| :--- | :--- | :--- |
| **Dafny** | Pure, stable, mission-critical kernel shared across multiple languages (compiles to Python, JS, Go, C#). Best LLM vericoding track record (82% *VeriCoding*). | Z3 quantifier instability (small refactors can trigger timeouts); no native `.d.ts`; runtime marshaling (`BigInt`/seqs/maps) and FFI trust boundary. Pin versions and set solver `rlimit`. |
| **Rust + Kani** | Shared pure kernel compiled via `wasm-pack` / `PyO3` (or native Rust repo) needing push-button bounded model checking (overflow, panics, bounds, invariants). | Foreign Rust toolchain + build/release glue for non-Rust repos; bounded loop unrolling can hit state explosion. |
| **Alloy 6** | Complex relational + temporal graph/revocation models (multi-hop org/role hierarchies, break-glass, delegation over time) via Electrum LTL. | Design-level only (weak TS/Python spec–code bridge); requires JVM fat JAR; LLMs occasionally omit frame conditions for unchanged `var` relations. |
| **Raw TLA+ (+ TLC)** | Existing team TLA+ expertise, or stakeholder-readable Mermaid statecharts generated via lowering pipelines (e.g., Lauren Tan's `pstack` `/statechart` view highlighting failing paths in red/yellow). | Poor zero-shot LLM semantic accuracy vs. typed Quint; verbose TLC state dumps; **mandatory CI trace validation** against structured JSON logs to prevent spec rot. |
| **Lean 4** | *Only* stable foundational math, layout/virtualization engines, cryptography, compilers, or verifier kernels (e.g., verifying a policy compiler itself). **Never** for fast-churning SaaS CRUD or business logic. | ~27% LLM synthesis rate (*VeriCoding*), steep tactic-loop token burn, slow elaboration, poor TS/Python extraction. Requires strict CI axiom/`sorry` audit gate (e.g., `Extract.lean` checking only standard axioms). |

---

## Fast Routing Sequence

When picking a tool for a new `formal-<area>` check, stop at the **first** match:

1. Pure function, rule table, or billing math? → **Tier 2** (`z3-solver` / `cvc5` on live tables, `CrossHair` for Python, Dual-Oracle PBT).
2. Authz, RBAC/ABAC, or tenant isolation? → **Tier 2** (Z3 matrix check now; **AWS Cedar** + `cedar-policy-symcc` for runtime-enforced target).
3. Stateful API, async race, offline queue, or UI flow? → **Tier 1** (`fast-check` + `fc.scheduler`, `Hypothesis`, `kiri_check`, `rapid`, `proptest`, `Schemathesis` v4, **Bombadil**, **XState v5 + `@xstate/graph`**).
4. Multi-service/multi-device protocol with crashes, retries, ordering, or liveness? → **Tier 1** in-process DST / Temporal `Replayer` first; escalate to **Tier 3** (**Quint** or **FizzBee**) + CI trace validation.
5. Still uncovered after 1–4? → Document why and select the narrowest **Tier 4** escape hatch.

---

## CI Lane Placement Guide

Pin or log seeds on **every** randomized/symbolic run, cap solver timeouts, and promote every shrunk counterexample to a permanent deterministic regression test.

| Lane | Budget | What Runs Here |
| :--- | :--- | :--- |
| **PR / Merge Queue** (fast, deterministic) | `<5s/file`, fixed seed, bounded depth | Bounded PBT (`numRuns: 100–200`), `z3-solver`/`cvc5` rule-table & policy-matrix checks, `cedar-policy-symcc` checks, `quint typecheck` + `quint run` (no JVM), Temporal `Replayer`, `XState` `@xstate/graph` checks, fast `CrossHair` spot checks, `Schemathesis` stateless smoke, short in-process DST. |
| **Nightly / Scheduled** (deep, exploratory) | Minutes to hours, logged random seeds | Deep stateful `Schemathesis` v4 (`--max-time`, cross-tenant BOLA), `HypoFuzz` coverage-guided fuzzing, **Bombadil** CDP UI exploration, deep `CrossHair` per-function budgets, `quint verify` (**Apalache** / **TLC** exhaustive), Alloy 6 larger scopes, high-seed DST sweeps. |

---

## Tools to Avoid by Default

- **Lean 4, Rocq (Coq), Idris 2, F\*, LiquidHaskell** for general application/SaaS code — high tactic/annotation burden and severe drift under weekly product changes (use only under Tier 4 justification).
- **Stateright** in non-Rust repositories — its killer feature is verifying deployed Rust actors; in TS/Python/Go/Dart shops it pays the Rust borrow-checker tax with no runtime bridge.
- **P** in non-.NET/JVM repositories — requires .NET 8 + Java 11+ (or Docker) and targets C#/Java/C codegen; Quint (+ JSON trace validation) captures ~90% of its value with lighter ergonomics.
- **SPIN, UPPAAL, Ivy** unless a niche trigger applies — SPIN explodes on rich data structures; Ivy demands human-guided inductive invariants for unbounded consensus; UPPAAL is reserved strictly for continuous real-time clock/deadline automata (GUI-first XML is poor for agents).
- **Deprecated / stagnant packages:** `@xstate/test` (deprecated for XState v4 → use `@xstate/graph` on v5 or `@statelyai/test`), `glados` (stagnant Dart PBT → use `kiri_check` or `dartproptest`), and unmaintained academic TS refinement checkers (RefinedTS/RSC).
- **Unvalidated standalone specs** (TLA+, Quint, FizzBee, or Alloy with no trace check, MBT adapter, or codegen) — they drift out of sync within weeks and turn into formal-methods theater.
