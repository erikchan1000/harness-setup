---
name: arena-interrogate
description: "Run blind multi-model arena bake-offs, adversarial proof-by-run review, or invariant-first architecture ADRs. Use for high-stakes designs, diffs, or competing implementations."
---

# Arena, Interrogate & Architect

Three disciplined workflows for high-stakes engineering decisions where a single draft, an unchallenged diff, or a rushed shape would lock in expensive mistakes.

## Mode Router

Pick one mode from the request, then read its reference file before launching work.

| Mode | Trigger phrases | What it produces | Read first |
| --- | --- | --- | --- |
| **arena** | `arena`, "arena this", "bake-off", "compete N approaches", competing implementations/designs | One synthesized artifact + synthesis note (base, cross-judge verdict, grafts, rejections, serial verification) | [references/arena.md](./references/arena.md) |
| **interrogate** | `interrogate`, "adversarial review", "stress test", "find blind spots", "break this", "challenge this" | Verified findings report only (no fixes applied): intent, proven failures with commands/output, dropped counts | [references/interrogate.md](./references/interrogate.md) |
| **architect** | `architect`, "architect this", "design this", "ADR", "sketch the shape", non-trivial structural change | Invariant-first design with 2+ distinct shapes, tradeoff matrix, chosen contracts, and ADR | [references/architect.md](./references/architect.md) |

**Escalation path:** Start with `architect` to frame invariants and shapes. If the shapes are contested, novel, or carry high rework cost, escalate to `arena` to build and compare them blind. After implementation, run `interrogate` to stress-test the diff with executable proof before shipping.

## Shared Native Tooling & Model Policy

### Approved Multi-Model Panel

Use **only** these approved model slugs when fanning out contestants, adversaries, or judges:

| Slug | Vendor family | Typical role |
| --- | --- | --- |
| `inherit` (`gemini-4-neon-high`) | `gemini-*` | Orchestrator default, `research`, `deep-reasoner`, `self` |
| `gemini-4-neon-xhigh` | `gemini-*` | High-depth reasoning contestant, adversary, or cross-judge |
| `claude-opus-5-5-high` | `claude-*` | Cross-vendor contestant, adversary, or cross-judge |
| `claude-sonnet-5-5-high` | `claude-*` | Fast cross-vendor contestant or adversary |
| `Gemini Helium (High)` | `gemini-*` | Fast implementation (`coder`) contestant or mechanical slice |

**Vendor family rule:** Match longest prefix (`gemini-*`, `claude-*`); for any other approved slug, take text before the first hyphen. Never substitute an unapproved tier slug. If a dispatch rejects a slug, fall back to the nearest valid approved slug in the **same** vendor family, keep at least two runners, and record the substitution in the final report.

### Dispatch Primitives

- **`invoke_subagent`**: Parallel or interactive single agents. Set `TypeName` to `"self"`, `"deep-reasoner"`, `"research"`, or `"coder"`, `Model` to an approved slug (or omit for `inherit`), and `Workspace` to `"branch"` (isolated clone) or `"share"` (separate worktree) whenever agents edit files.
- **`run_workflow`**: Scripted fan-out with `parallel(...)`, `pipeline(...)`, `phase(...)`, and schema-enforced verdicts via `agent(prompt, schema=..., type_name=..., workspace=..., model=...)`.

```python
# Minimal blind fan-out pattern (run_workflow)
panel = [
    "gemini-4-neon-xhigh",
    "claude-opus-5-5-high",
    "claude-sonnet-5-5-high",
]
phase("fan-out")
candidates = await parallel(
    panel,
    lambda slug: agent(
        prompt=task_brief,
        type_name="self",
        workspace="branch",
        model=slug,
    )(),
)
# Judge runs only after all candidates finish, read-only, cross-vendor, anonymized labels
```

For single interactive spawns in one turn, invoke `invoke_subagent` N times in parallel:

- Contestant/adversary: `TypeName: "self"`, `Workspace: "branch"` (or `"share"`), `Model: "<approved-slug>"`
- Read-only cross-judge: `TypeName: "research"`, `Workspace: "inherit"`, `Model: "<other-vendor-slug>"`
- System-tracing scout (`architect`): `TypeName: "research"`, `Workspace: "inherit"`

## Mode Comparison

| Aspect | `arena` | `interrogate` | `architect` |
| --- | --- | --- | --- |
| Primary goal | One best synthesized artifact | Union of repro-proven bugs | Locked invariants, shapes & ADR |
| Modifies code? | In isolated branches, then orchestrator synthesizes | **No** (report only) | **No** (design first; revisit during impl) |
| Parallel isolation | `Workspace: "branch"` / `"share"` or `/tmp/arena-<slug>/candidate-<n>/` | `Workspace: "branch"` / `"share"` (with uncommitted changes copied) | Read-only `research` scouts across modules |
| Cross-vendor judge | Yes (blind, anonymized labels) | No (union of proven findings) | Optional (escalate to `arena` if contested) |
| Serial verify (`concurrency = 1`) | Full typecheck/lint/build/tests on synthesized result | Replay every reported repro command verbatim | Verification gate defined in ADR for impl phase |
| Exit condition | Verified synthesis + synthesis note | All vectors probed, zero unverified claims | Chosen shape + tradeoff matrix + ADR |

## Non-Negotiable Rules

1. **Separate before serializing shared state.** Give every parallel contestant or adversary its own `Workspace: "branch"` / `"share"` or unique output directory (`/tmp/arena-<slug>/candidate-<n>/`). Never let concurrent workers mutate the same file, branch, or JSON state file; merge only in the read/synthesis phase.
2. **VERIFY-AT-END (24 GB Mac safety).** Parallel workers edit files, analyze code, author tests, and (in `interrogate`) run only lightweight targeted repro probes. They must **never** run heavy compilers, typecheckers, linters, builds, containers, or full test suites concurrently. The orchestrator runs verification **once, serially (`concurrency = 1`)**, after all parallel workers complete.
3. **Blindness and anti-bias.** Arena contestants never see the judging rubric or peer outputs. Cross-judges never come from the parent orchestrator's vendor family and score anonymized labels (`candidate-a`, `candidate-b`, ...) rather than model names.
4. **Proof over opinion.** In `interrogate`, a finding survives only if a real command output proves wrong behavior that breaks the stated intent. Style, naming, and hypothetical future risks are dropped.
5. **Definitive contracts over defensive fallbacks.** Across all three modes, favor explicit types, single state ownership, exhaustive switches, and failing loudly at invariants instead of papering over uncertainty with silent defaults.
6. **Subagent hygiene.** Embed this line in every parallel worker prompt:
   > "Do NOT run heavy compilers, typecheckers, linters, builds, containers, or full test suites. The orchestrator runs verification once, serially, after all workers finish."

## Quick Mode Selection Checklist

- Need **one best artifact** built by combining the strongest ideas from independent attempts? -> **arena**
- Need to **break an existing diff, PR, or plan** and keep only repro-proven bugs? -> **interrogate**
- Need **types, module boundaries, invariants, and an ADR** before writing code? -> **architect**
- Contesting two architectures and unsure which wins? -> **architect** (draft invariants) -> **arena** (blind prototypes) -> **interrogate** (break winner)

## References

- [references/arena.md](./references/arena.md) — Blind parallel competition, cross-vendor judging, grafting, and serial verification.
- [references/interrogate.md](./references/interrogate.md) — Adversarial multi-angle review, attack-vector checklist, stop conditions, and repro verification.
- [references/architect.md](./references/architect.md) — First-principles domain modeling, invariant-first design, tradeoff matrix, and ADR template.
