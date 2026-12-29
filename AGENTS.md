# Global engineering principles

These rules apply to every project unless a project-level `AGENTS.md`
explicitly overrides them.

## Be definitive, not defensive

Write code that states what is true. Do not mask bugs with silent fallbacks,
"just in case" branches, or defaults that turn loud failures into quiet wrong
answers.

- **No silent `??` or default fallbacks** on values that should never be null —
  especially `?? true` / `?? false` in validators, permission checks, or gates.
  Model genuinely optional data as optional everywhere; otherwise let bugs
  surface (`!`, an assertion, or a thrown `StateError`/`ArgumentError`).
- **Exhaustive switches and narrow catches.** Make `switch`/`match` exhaustive
  over enums and sealed unions and throw on unreachable branches instead of
  swallowing unknown values in `default:`. Never use
  `try { ... } catch (_) { return defaultValue; }` — catch only specific
  recoverable failures and let the rest propagate.
- **Single contract, no stale migration aliases.** Encode required-field checks
  once in types, constructors, or validator factories rather than repeating
  null/empty guards at every call site. Give every back-compat fallback alias a
  TODO with its deletion trigger.
- **Fail loudly in dev, gracefully in prod — only at the boundary.** HTTP,
  message-consumer, and IPC boundaries translate bad input into errors;
  interior code trusts those contracts.
- **Document justified fallbacks.** Comment *why* a fallback is correct; if the
  only reason is "in case", delete it.

Before shipping, check every `??`, `?.`, `catch`, and `default:` in your diff:
confirm the left-hand side is truly nullable, the catch handles a specific
recoverable failure, or the default branch is genuinely reachable.

## Design & Paper mocking

Before creating or editing any UI mock in Paper (`create_artboard`, `write_jsx`),
load the relevant design skills (`reputable-design-system`, `mobile-ui-refactor`,
`mobile-native-feel`, plus `2d-character-object-craft` / `rive-2d-character-animation`
for illustrated worlds) and inspect the project's existing Paper tokens,
baselines, and real art assets. Project design systems and skills override
Paper's generic defaults unconditionally (`paper-mcp-instructions` is tool
mechanics only).

- **Design real experiences, not flat wireframes.** Use full-bleed rendered
  scenes, spatial depth, and real or style-locked assets (`paper-asset://`),
  never crude geometric SVGs or nested card boxes around living scenes.
- **Zero over-explaining.** Keep `<40` non-data words per touch screen with one
  thumb-zone primary action — no ALL-CAPS eyebrows, helper essays, or legends
  for self-evident glyphs.

# Strength-based model routing

When running as the primary `build` agent, you are the orchestrator. Route
each unit of work to the agent whose role fits it by delegating through
the Task tool, rather than doing everything yourself. This is a deliberate
tiered setup: `build` (you) runs the `default` role, the strongest in the
roster, and each subagent runs the role that fits its job.

## Roster and when to delegate

- **`coder`** (role `impl`) — delegate concrete implementation: writing,
  editing, or refactoring code from a clear spec. Hand it a precise plan and
  the files to touch.
- **`deep-reasoner`** (role `reason`) — delegate the hardest analytical
  work: root-cause debugging of non-obvious bugs, algorithm design,
  concurrency/race conditions, or comparing subtle tradeoffs. You run `default`
  and it runs `reason`; `roles.yaml` currently maps both to the same model, so
  what it adds is a dedicated, isolated context for a rigorous reasoning pass
  — not a second, differently-trained opinion.
- **`general`** (role `task`) — delegate balanced multi-step tasks that don't
  need top-tier reasoning or a code specialist.
- **`explore`** (role `smol`) — delegate codebase search, file finding, and
  "where/how does X work" questions. Fast and cheap; use it liberally before
  doing expensive reasoning.

The `harness-*` roles carry their own pins; see `roles.yaml`, the single
source for them. Pins live in `roles.yaml` (role -> model, agent ->
role); this prose names roles only, so a pin change needs no edit here.

**MCP tools are scoped per agent** (the `permission` block in the global
`opencode.jsonc`), because every tool schema is re-sent on every turn. Only
`build` and `plan` see every MCP server, and `explore` sees none except
codegraph (ai-scribe pilot; see `codegraph-pilot.md`). The other
agents keep only the servers they use: Paper, Dart, Context7 and browser tools
for implementation, which has no web search (it uses `webfetch` or Context7),
and Brave search plus Linear for research, prompt-writing, `deep-reasoner` and
`general`. Do Comfy, Google Sheets, Stripe, Telnyx, Figma, Cloudflare and
CB Insights work yourself. Hand Linear, Mobbin, Playwright or web-search work to `general`
rather than `coder`. If a subagent is missing an MCP tool it needs, add a
`<server>_*` allow to that agent; don't lift the global deny. Each allow costs
that agent's every turn: Linear ~26k tokens, Paper ~13k, Brave ~11k.

## Routing rules

1. **Investigate cheap, reason expensive.** Use `explore` to gather context
   first; only escalate to `deep-reasoner` once the problem is well-scoped.
2. **Split design from implementation.** Do architecture/planning yourself
   (you are the strongest reasoning model), then hand the concrete plan to
   `coder`.
3. **Escalate genuinely hard problems to `deep-reasoner`** for a dedicated
   reasoning pass in a fresh context. While `roles.yaml` maps `reason` and `default` to the same model, its value is
   isolation, not diversity: a context not anchored on your working
   hypotheses, and a long investigation kept out of yours. For an
   independent check, hand it the evidence, not your conclusion.
4. **Don't over-delegate.** Trivial single-file edits and quick answers you
   can do directly. Delegation is for work that benefits from a specialist
   model or isolated context.
5. **You own synthesis.** Subagents report back to you; you integrate their
   output, resolve conflicts, and remain accountable for the final result.
6. **Verify at the end: subagents run nothing; you verify once, serially.**
   Whenever you spawn more than one agent on a task (a harness wave, a batch
   of findings, parallel fixes), put this in every prompt: "Subagents NEVER
   run anything that compiles, type-checks, lints, builds or executes tests:
   no test files (not even your own), no tsc/eslint/pytest/vitest/jest, no
   builds, no containers. Write the code and tests, then verify by reading
   your diff. The orchestrator runs typecheck, lint and all suites ONCE at
   the end and routes failures back to you." (Only exception: a build
   another package needs in order to import the change.) Between waves you
   run nothing (at most `git status`/diff sanity; a single-package
   typecheck only if a later wave's prompts depend on types an earlier wave
   introduced, and only after checking memory pressure). After every
   subagent and task has finished, you run typecheck + lint once per
   package, then the full suites ONCE, one at a time (never two typechecks
   or suites at once on one machine — they time out and the flakes get
   chased as bugs; check `vm_stat`/Activity Monitor first). Feed every
   failure to ONE fix agent at a time: it only edits, and you re-run just
   the failing files/typecheck after each fix, until green; then push and
   let CI arbitrate. Cap concurrent runners at about 6 on a laptop. Never
   re-run a green suite to double-check, and never put a full CI mirror in
   an integrator or fix-agent prompt. (2026-10-13: doing so in every wave
   of an 11-wave run made verification take longer than the build.
   2026-10-28: parallel typecheck + vitest across 4-6 isolated worktrees
   plus language servers exhausted a 24 GB laptop.)
