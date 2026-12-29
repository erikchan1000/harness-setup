# Feature, Refactoring, Multi-Phase Plans, TDD & TypeScript Idioms

## 1. Feature

Plan, design, review, verify. Delegate implementation and stay in the lead.

1. **Trace the affected subsystem** and design the shape (data structure, state machine, or table/registry over scattered booleans).
2. **Write the 4-item throughput checkpoint** (keep every line; mark `n/a: <reason>` when inapplicable):
   - **Blocking first steps:** gates that run before fan-out.
   - **Independent workstreams:** disjoint files/services/layers that parallelize; shared writes serialize.
   - **Shared mutable state:** split target by default; serialize only for true invariants.
   - **Smallest safe decomposition:** if one worker is best, explain why.
3. **Delegate implementation** (`coder` on `Gemini Helium (High)` for clear specs, `deep-reasoner` on `inherit` for subtle logic) with exact file paths, named data shape, and success criteria. Keep review separation — never skip to typing everything yourself unless the edit is trivial. Obey `VERIFY-AT-END` for parallel worktrees.
4. **Verify on the matching surface.** Wrong-surface or "inconclusive" is not a pass.
5. **Rebase into small ordered commits** (each verifiable on its own). Stack follow-ups.
6. **Open a PR** per [shipping-and-pr.md](./shipping-and-pr.md#1-opening-a-pr).

Code-coupled work (one feature, one migration) gets one owner carrying the checkpoint inline (fanning out internally after blocking gates). Parent-level fan-out is for independent artifacts (audits, cross-subsystem investigations, competing experiments). Rewrite the checkpoint at phase boundaries.

**Report:** what was built, choices and rationale, throughput checkpoint, open decisions, design-alternatives table when applicable.

---

## 2. Refactoring

Structure changes; behavior does not. If cleanup reveals a bug or missing feature, split it out and ship the structural change first against the pinned contract.

1. **Pin behavior first.** Write a characterization test, snapshot, or equivalence harness before moving any structure. Typecheck and lint are not a pin.
2. **Name the missing structure** (`Model the Domain`). Boring clear local code stays untouched; reshape only to delete branches or invalid states.
3. **Name the target shape** (module layout, types, call graph as if built today).
4. **Subtract before adding.** Delete dead code, one-caller wrappers, redundant validators, and orphan references first. Revert speculative cleanups that "might help".
5. **Move in small behavior-preserving steps.** Migrate all callers and delete legacy internal APIs in the same wave — no shims or parallel old/new paths. Spot-check renames against strings, prose, and back-references. Delegate mechanical edits to `coder` (`VERIFY-AT-END` for parallel workers).
6. **Prove equivalence on the real artifact** (diff old-vs-new outputs, replay recorded baseline, or smoke run on matching surface).
7. **Check reader load.** If the diff does not measurably lower reader load (fewer layers or less mutable state), revert it.
8. **Commit in proof order:** subtraction commit → reshape commit → follow-on cleanup. Open a PR.

**Report:** structural change, pin used, equivalence proof, reader-load delta, kept vs reverted.

---

## 3. Multi-Phase / Multi-PR Plan

Deliverable is the plan file — do **not** implement. Skip planning if the change is 1–2 obvious files.

1. Settle empirical forks with a throwaway prototype first ([hillclimb-and-eval.md](./hillclimb-and-eval.md#4-prototype-throwaway-design-instrument)). Ask the user only about product/preference calls no run can settle.
2. Write the plan file containing:
   - Summary of what changes.
   - PR IDs in landing order + dependency graph (which branch from trunk, which stack, exact files each may touch).
   - One checkbox section per PR: depends on, files edited, the single change built, expected observable result, verification boxes.
3. **Tests alone never suffice.** Each PR needs:
   - **Unit** verification box.
   - **Live** verification box (real surface, concrete scenario, pass predicate).
   - **Perf** box (metric, probe, trunk baseline measured first, failing threshold).
   - Mark interaction-changing PRs as review-gated before merge.
4. Hand back the plan path and stop until explicit go.

**Report:** plan path, PR IDs + dependency graph, review-gated set, what stays unproven.

---

## 4. TDD Bug Fixes

Use when explicitly requested OR when a bug has a cheap, obvious local test target. **Skip** when setup requires broad harnesses, brittle mocks, slow E2E infra, or vague repros — prefer no new test over a bad test.

1. Identify intended vs current behavior and smallest observable reproduction.
2. Pick the narrowest existing unit/component/integration test target.
3. Write the smallest failing test encoding intended behavior (not implementation internals).
4. **Run it before fixing** and confirm it fails for the *intended* reason.
5. Apply the smallest production fix preserving nearby contracts.
6. Re-run the regression test to confirm green (and report verbatim failing-before + passing-after output).

**Guardrails:** Never weaken assertions or change tests to match broken code. Keep fixtures minimal. Make flaky reproductions deterministic. If no test is practical, use the closest executable regression check (targeted script, CLI repro, browser check, snapshot diff) and state why a unit test was skipped.

---

## 5. Key TypeScript Idioms

Supplement to `code-design-standards` and `AGENTS.md`:

| Pattern | Rule |
|---|---|
| **Discriminated unions** | Use literal `kind` discriminants instead of optional-field bags. |
| **Branded types** | Brand primitives with `& { readonly __brand: "X" }`; produce brands only from verifying type guards (`input is AgentId`), never bare `as`. |
| **Constructive modeling** | Make invalid shapes unconstructable (`[T, ...T[]]` for non-empty, `[T, T][]` for even length, `start` + `duration` for ranges). Keep plain `T[]` while operations stay total. |
| **Schemas over hand-guards** | Use the repo's runtime schema library (`z.infer`) over hand-rolled property-by-property guards; `unknown` over `any`. |
| **Narrowing hierarchy** | Discriminant `switch` > `in` > `typeof`/`instanceof` > verifying type guard > `as` (last resort, post-validation only). |
| **Exhaustiveness & `satisfies`** | `const _exhaustive: never = x;` in default arms; prefer `satisfies` over `as` to preserve literal types. |
| **Schema-derived types** | Reach for `Pick`/`Omit`/`Parameters`/`ReturnType`/`Awaited`/`typeof` before declaring parallel interfaces. |
| **Object args** | Pass options objects over positional args (skip on hot paths like tokenizers/parsers/per-frame render). |
| **Real tests & structured logs** | Prefer real primitives over mocks; no `console.log` in shipped code — use structured logging with debug IDs. |
