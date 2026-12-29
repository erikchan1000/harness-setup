# Architect Mode

Design types, signatures, invariants, and module boundaries from first principles **before** writing code — then stay in the loop while implementation fills in.

## When to Use vs Escalate

- **Run `architect` directly** when shaping a non-trivial feature, refactor, or API where jumping straight to code would lock in the wrong abstraction.
- **Escalate to `arena` ([arena.md](./arena.md))** when the design is large, novel (no codebase precedent), or contested between incompatible shapes. Use `architect` to define invariants and problem framing first, then throw the competing shapes into a blind `arena`.

## Step 1: Trace Every Touched System

Before proposing any shape, inspect the real codebase (fan out read-only `TypeName: "research"` subagents in parallel when the change crosses multiple modules or repos):

1. List every caller, callee, data store, wire boundary, config flag, and lifecycle hook the change touches.
2. Identify existing state owners and pain points — specifically look for **repeating workarounds** (if the same patch or sync guard keeps appearing, plan a first-principles redesign instead of one more patch).
3. Separate **boundary code** (HTTP/IPC/message/DB parsing where unexpected inputs are translated into explicit errors) from **interior code** (which trusts validated contracts).

## Step 2: Model the Domain & Lock Invariants

Encode rules in data structures so invalid states are unrepresentable and branches disappear.

- Reach for:
  - A **state machine / discriminated union** instead of scattered phase booleans that must stay in sync.
  - A **typed domain model** instead of loose primitive parameters or stringly-typed maps.
  - A **registry / exhaustive switch** instead of duplicated `if/else` chains across files.
  - A **normalized collection / index / reducer** when access or mutation patterns justify it.
- Do **not** force abstraction: keep boring local code when the shape is clear, flat, and unlikely to grow. Distrust any layer that adds indirection without deleting branches or invalid states.

Write down the **non-negotiable invariants** explicitly (typically 3-7 bullets):

- **Single state owner:** every mutable piece of state has exactly one writer/owner.
- **One way per task:** no parallel legacy and new code paths without an explicit migration deletion trigger.
- **Minimal caller knowledge:** callers depend on small contracts, not internal representation or ordering tricks.
- **Definitive failure contract:** required fields are non-nullable; unknown enum/union cases throw/error explicitly; no silent defaults masking broken state.
- **Concurrency & idempotency:** state whether operations are safe under retry, cancellation, or parallel execution (prefer separating independent state over locking shared state).

## Step 3: Sketch Two (or More) Distinct Shapes

Draft at least **2 genuinely different** structural shapes (not minor renames of the same design). For each shape, sketch:

1. **Types & signatures** (exact interfaces, enums/unions, input/output contracts, nullability).
2. **Module boundaries & ownership** (which module owns what state, what stays hidden).
3. **Failure & edge-case flow** (what fails loudly, where errors are caught/translated).
4. **Minimal change / migration path** (what gets deleted or consolidated — subtract before adding).

Apply a first-principles test: *"If this requirement had been a foundational assumption from day one, what would we build?"*

## Step 4: Tradeoff Matrix

Compare every candidate shape side by side on concrete criteria. Replace vague pros/cons with grounded ratings and exact structural reasons:

| Criterion | Shape A: `<name>` | Shape B: `<name>` |
| --- | --- | --- |
| Invariants enforced by types (unrepresentable invalid states) | | |
| Single owner / mutation surface | | |
| Caller API size & cognitive load | | |
| Blast radius (files/callers touched) | | |
| Failure semantics (loud vs silent, recovery boundary) | | |
| Concurrency / idempotency story | | |
| Reversibility & future extension cost | | |

**Decision rule:** Pick the shape where each piece of state has one owner, each task has one way to do it, and callers need to know the least. When two feel tied, prefer the smaller API, fewer branches, and easier deletion/diff.

## Step 5: ADR Output Template

Produce a crisp, durable Architecture Decision Record (compact, zero filler):

```markdown
# ADR: <Short Decision Title>

- **Status:** Proposed | Accepted | Superseded by <link>
- **Scope:** <modules / packages / APIs>

## Context & Intent
<2-4 sentences: problem statement, constraints, and why patching failed or why shape matters now.>

## Invariants
1. <Invariant + how it is enforced structurally>
2. ...

## Options Considered
- **Shape A — <name>:** <key types, ownership, boundary>
- **Shape B — <name>:** <key types, ownership, boundary>

<Include filled Tradeoff Matrix table>

## Decision
<Chosen shape, exact types/signatures, module boundaries, and single-owner state map.>

## Rejected Alternatives & Why
- **Shape X:** <concrete flaw or cost that disqualified it>

## Consequences & Deletion Triggers
- <Accepted trade-offs and risks>
- <Any temporary compatibility alias + exact trigger to delete it>

## Verification Gate
- <Exact invariants/tests/probes to verify serially once implemented>
```

## Step 6: Stay in the Loop During Implementation

An ADR is a living contract until implementation lands, not fire-and-forget documentation.

- When implementing (or delegating to `coder` / `arena`), hand over the exact invariants, types, and verification gate.
- **Stop and redesign** if implementation discovers:
  - A second boolean/flag that must stay in sync with an existing one.
  - The same guard or workaround repeated at 2+ call sites.
  - A caller forced to know internal state transitions or call order.
- Update the ADR immediately when a real constraint changes a decision so docs and code never diverge.
