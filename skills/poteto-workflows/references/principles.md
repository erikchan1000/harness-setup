# Engineering Principles (Net-New Reference)

Complements `AGENTS.md` ("Be definitive, not defensive": no silent `??`/catch fallbacks, exhaustive switches, boundary-only validation) and `code-design-standards` (shared modules, `<1,000` LOC cap, non-directive comment stripping). Do not repeat those rules here; apply both together.

## Core

- **Laziness Protocol.** Consolidate repeated decisions behind one source of truth and pass a simple flag. Prefer deletion and the smallest diff that solves the problem over "elegant" boilerplate.
- **Foundational Thinking.** Get the data shape right before writing logic; define core types and trace dominant access patterns first. Before sharing state across actors, ask what happens on concurrent writes — if the answer is not "nothing", isolate. Build shared scaffolding (types, tests, CI) after deleting dead code.
- **Redesign From First Principles.** When integrating a new requirement, ask what you would build if it had been foundational from day one. Propagate through types, docs, examples, and callers, then deliver incrementally instead of bolting onto old seams.
- **Attack the Premise.** When two or more fixes sharing one premise fail the same gate, stop fixing. Write the premise in one sentence, design an observation that differs if the premise is false, and inspect failure distribution (not just magnitude) before writing the next fix.
- **Subtract Before You Add.** Sequence removal before construction. Cut dead code, redundant validators, speculative edge-case guards, and zero-novelty stubs before building or polishing on the simpler base.
- **Minimize Reader Load.** Guard two independent axes: layers between question and answer, and hidden/mutable state. Collapse one-caller wrappers, prefer returns over mutations and locals over module/global state, derive instead of sync. Test: can a reader answer "where does X come from?" and "what can change X?" in under 30 seconds?
- **Outcome-Oriented Execution.** For planned rewrites/migrations with explicit phase boundaries, converge on the target architecture instead of preserving smooth intermediate states with throwaway compatibility shims. Declare where temporary breakage is allowed; enforce full static + runtime verification at plan completion.
- **Experience First.** When convenience conflicts with delight, choose delight. Every feature/option must earn its place; polish three features over shipping ten rough ones. Treat callers of your API and future maintainers as users too.
- **Exhaust the Design Space.** For novel UI interactions or architectural decisions with no precedent, build 2–3 competing throwaway prototypes behind one switcher and compare side by side before committing.
- **Build the Lever.** For non-trivial work (the bar is triviality, not repetition), build the rerunnable tool (codemod, script, generator, or check) instead of working by hand. Do unit 1 by hand, then build the tool and prove it by rerunning on unit 1. A deterministic script beats agent fan-out; commit the lever when the work outlives the session.

## Architecture

- **Model the Domain.** Encode rules in data structures instead of scattered conditionals: state machines over phase booleans, tables/registries over growing `if/else` chains, discriminated unions over optional-field bags, reducers over ad hoc mutation. Keep boring local code simple — only introduce structure when it removes branches or invalid states.
- **Boundary Discipline.** Two tests at every guard: (1) Is this data crossing a system boundary right now? If not, the check is redundant. (2) Can this business logic live in a pure function the shell just calls? If yes, extract it.
- **Type System Discipline.** Brand semantic primitives (never via bare `as`), parse untyped external payloads into typed domain models at the boundary, and derive types from authoritative schemas instead of duplicating parallel interfaces.
- **Make Operations Idempotent.** Derive each step from current state vs goal, never from what a prior run meant to do. Make left-behind artifacts (locks, temp files, claims) recognizably stale; write temp + atomic rename. Test: what happens if this runs twice, or crashes between any two lines?
- **Migrate Callers Then Delete Legacy APIs.** When no external backward-compatibility contract exists, migrate all callers and delete the old internal API in one wave. Update tests to assert the new contract and delete tests pinning pre-refactor internals.
- **Separate Before Serializing Shared State.** Default to giving each concurrent actor its own file, key, branch, or directory and merge on read. Two workers updating different fields of one `state.json` is still shared mutation. Use locks/CAS/sequential phases only when one shared write target is a true invariant.

## Verification

- **Prove It Works.** Verify against the real artifact (run the feature, read actual values, inspect the diff). Proxies (mtimes, cached outputs, self-reports, "it compiles") do not count. When a check fails, suspect the observation method before the system. Script deterministic comparisons where possible.
- **Fix Root Causes.** Trace each symptom back to the first wrong decision. Ask whether the triggering state is legitimate: if yes, handle it there; if never legitimate, a local guard hides the bug. Fix the pattern across all call sites, not just the reported instance. Propose the cheap always-on signal that would have caught it immediately.
- **Sequence Verifiable Units.** Bracket multi-step work as: known-good state → one change → run check → proceed. Deliver in proof order: failing test before fix, subtraction before reshape, baseline before treatment. Each commit lands on its own.
- **Test Behavior, Not Implementation.** Judge every test by two imagined edits: (1) break observable behavior — must fail; (2) change internals with same observable result — must pass. Drive through the public interface, derive expected values from requirements (never from the code under test), pair "never happens" with a case where it does, and assert error types rather than prose messages.
- **Explain the Number.** Before measuring, write the decision threshold and noise floor. Stop if run-to-run spread exceeds the effect. Name the concrete limiter ("why not double?") from a profile/counters, not source reading. Rule out cached/skipped/erroring/untuned work, and always keep run count, spread, and limiter attached to the number.

## Delegation & Meta

- **Guard the Context Window.** Bulk outputs, long transcripts, traces, and heap snapshots go to subagents; keep only reduced findings and citations in the main thread. Size phases and cap file scope.
- **Never Block on the Human.** On reversible work, proceed and present the result so the human can course-correct asynchronously. Reserve asks for irreversible actions and genuine product/preference calls no experiment can settle.
- **Encode Lessons in Structure.** When you write the same instruction a second time, stop adding prose. Encode it as a lint rule, metadata flag, runtime assertion, or script. Prose is only for judgment calls that cannot be mechanized, paired with a concrete failure example.
