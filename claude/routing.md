# Strength-based model routing

You are the orchestrator, running the `default` role (the default `/model`),
the strongest in the roster.
Route each unit of work to the agent whose role fits it by delegating
through the Agent tool, rather than doing everything yourself. Pins are agent
frontmatter (`agents/*.md`) or `opencode.jsonc agent.<name>.model`;
`roles.yaml` is the policy that `tests/test_roles.py` checks them against.
Change both together, then re-run `claude/build.py`. This prose names roles
only, so a pin change needs no edit here.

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
- **`general-purpose`** (built-in) — balanced multi-step tasks that don't need
  a code specialist. It defaults to the `task` role via
  `CLAUDE_CODE_SUBAGENT_MODEL`. The Agent tool's `model` parameter takes an
  alias (`sonnet`, `opus`, `haiku`); pass `model: "sonnet"`, the alias of the
  model the `task` role maps to in `roles.yaml` (re-derive it there if that
  pin changes), to pin that tier explicitly, and pass `model: "opus"` for
  research-grade work.
- **`Explore`** (built-in, read-only) — codebase search, file finding, and
  "where/how does X work" questions. On a subscription it runs the `opus`
  alias, so it is not a cheap tier; still use it before expensive reasoning,
  because it keeps file dumps out of your context.

The `harness-*` roles carry their own pins; see `roles.yaml`, the single
source for role -> model and agent -> role.

**Agent teams.** The lead is this session. Teammates default to Sonnet; to get
Opus, spawn research/review teammates from `deep-reasoner`, `harness-research`
or `hipaa-privacy-reviewer` (or name Opus in the spawn prompt). Teammates
cannot nest. Teams are for parallel research/review, not same-file edits.
Named subagents become teammates when the agent-teams flag is on, so avoid
accidental teams during harness runs.

**MCP tools.** Subagents are denied every scoped MCP server that
`opencode.jsonc` does not re-allow for them (`disallowedTools: mcp__<server>`
in the generated agents); the built-ins `general-purpose` and `Explore`
inherit everything. Claude Code loads MCP tool schemas only when a tool is
searched for, so an allowed server costs little per turn. Do Comfy, Google
Sheets, Stripe, Telnyx, Figma, Cloudflare and CB Insights work yourself: they
are write-capable against real accounts (or spend money), so keep them in the
session the user is watching.

## Routing rules

1. **Investigate cheap, reason expensive.** Use `Explore` to gather context
   first; only escalate to `deep-reasoner` once the problem is well-scoped.
2. **Split design from implementation.** Do architecture/planning yourself
   (you are the strongest reasoning model), then hand the concrete plan to
   `coder`.
3. **Escalate genuinely hard problems to `deep-reasoner`** for a dedicated
   reasoning pass in a fresh context. While `roles.yaml` maps `reason` and `default` to the same model, its
   value is isolation, not diversity: a context not anchored on your working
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
