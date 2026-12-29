# harness-setup

The single source of truth for my multi-harness AI agent setup — **skills**,
**subagents**, **plugins**, **model routing**, **MCP servers**, and **policy
guardrails** — deployed from one repository via [`install.sh`](install.sh) to:

- **[OpenCode](https://opencode.ai)** (`./install.sh`)
- **[Claude Code](https://claude.com/claude-code)** (`./install.sh --claude`)
- **[omp (oh-my-pi)](https://github.com/can1357/oh-my-pi)** (`./install.sh --omp`)
- **[Google Antigravity](https://antigravity.google)** (`./install.sh --antigravity` or `--agy`)

Edit here, re-run the target installer (or build script), and changes stay
consistent across every harness.

The flagship is the **`create-harness`** skill — a multi-subagent orchestration
system that turns complex, ambiguous tasks into structured research,
dependency-aware parallel waves, and verified fixes — alongside a full toolkit
of engineering, archaeology, formal/live verification, design-system, motion,
and opt-in domain plugin packs.

## What's inside

### Core Skills (`skills/`)

All 15 core skills live in `skills/` and are installed globally across every
harness (with harness-adapted `SKILL.omp.md` / `SKILL.antigravity.md` variants
where tool surfaces differ):

| Skill | Purpose |
|-------|---------|
| [`arena-interrogate`](skills/arena-interrogate) | Blind multi-model arena bake-offs, adversarial proof-by-run review, and invariant-first architecture ADRs |
| [`code-design-standards`](skills/code-design-standards) | Modular reuse, explicit contracts, 1,000-line file caps, and non-directive comment stripping |
| [`codebase-archaeology`](skills/codebase-archaeology) | Evidence-first codebase archaeology (`how`, `why`, `recall`, `blast-radius`, `ketchup`) |
| [`create-harness`](skills/create-harness) | Multi-subagent orchestration: research → plan → parallel implement → verify (flagship, see below; has `SKILL.omp.md` & `SKILL.antigravity.md`) |
| [`formal-verification`](skills/formal-verification) | Manual meta-skill (`/formal-verification create\|maintain`) to scaffold and maintain project-local `formal-<area>` PBT/SMT/model-checking skills |
| [`long-horizon-orchestration`](skills/long-horizon-orchestration) | Playbook for multi-phase `/teamwork` and harness runs with micro-task parallel fan-out, canary batching, and recovery |
| [`motion-design`](skills/motion-design) | UI animation principles (timing, easing, choreography, Disney motion rules across CSS, Framer, GSAP, Lottie, springs) |
| [`poteto-workflows`](skills/poteto-workflows) | Execution playbooks for debugging, forensics, perf, PR shipping/babysitting (`watch-pr`, `worktree-audit.sh`), hillclimbs, evals, and refactoring |
| [`pr-review`](skills/pr-review) | AI-powered code review via PR-Agent CLI, running locally with BYOK keys (has `SKILL.antigravity.md`) |
| [`reputable-design-system`](skills/reputable-design-system) | Brand, design system, web/mobile UI, marks, imagery, 2D/vector assets, and web/mobile motion (GSAP, SwiftUI/SpriteKit/Flutter, Rive, Lottie) via blind-review hillclimbs (has `SKILL.antigravity.md`) |
| [`skill-creator`](skills/skill-creator) | Guide for authoring and updating modular skills across OpenCode, Claude Code, omp, and Antigravity (has `SKILL.antigravity.md`) |
| [`skillsmp-discovery`](skills/skillsmp-discovery) | Find, browse, compare, and install community skills from [SkillsMP](https://skillsmp.com) (has `SKILL.antigravity.md`) |
| [`thermo-nuclear-code-quality-review`](skills/thermo-nuclear-code-quality-review) | Strict maintainability audit for abstraction quality, giant files, and spaghetti-condition growth (has `SKILL.antigravity.md`) |
| [`thinking-tools`](skills/thinking-tools) | Manual thinking, writing, learning, and decision-log modes (`/thinking-tools <mode>`) with `scripts/log.sh` |
| [`verification-skill`](skills/verification-skill) | Manual meta-skill (`/verification-skill create\|maintain`) to scaffold and maintain project-local `verify-<app>` live verification skills & feature maps |

### Antigravity Domain Plugins (`antigravity/plugins/`)

To keep global sessions lean, domain-specific skills and niche MCP servers are
packaged as **6 disabled-by-default Antigravity plugins** symlinked into
`~/.gemini/config/plugins/` and enabled per project or session as needed:

| Plugin | Included Skills | Included MCP Servers |
|--------|-----------------|----------------------|
| [`design-ui`](antigravity/plugins/design-ui) | — | `paper`, `figma`, `mobbin` |
| [`game-art`](antigravity/plugins/game-art) | `2d-character-object-craft`, `2d-rigging-animation-craft`, `rive-2d-character-animation` | `blender`, `rive`, `rive-editor`, `lottiefiles`, `comfy-cloud` |
| [`healthcare`](antigravity/plugins/healthcare) | `fhir-ehr-mapping-playbook`, `hipaa-security-checklist`, `home-health-oasis-playbook` | — |
| [`mobile-ios`](antigravity/plugins/mobile-ios) | `activitykit`, `animations`, `flutter-taste-skill`, `mobile-native-feel`, `mobile-ui-refactor`, `testflight-deploy`, `widgetkit` | — |
| [`quant`](antigravity/plugins/quant) | `quant-strategy-research` | — |
| [`supabase-pack`](antigravity/plugins/supabase-pack) | `supabase`, `supabase-postgres-best-practices` | `supabase` |

### Agents (`agents/`)

The eight `harness-*` agents power the `create-harness` flagship (detailed
below). The rest are general-purpose and domain specialists (all 14 ship to
OpenCode, Claude Code, and omp; the 4 healthcare specialists are excluded from
global Antigravity builds to keep its roster lean):

| Agent | Role | Purpose |
|-------|------|---------|
| [`coder`](agents/coder.md) | `impl` | Implementation specialist — writes/edits/refactors from a clear spec |
| [`deep-reasoner`](agents/deep-reasoner.md) | `reason` | Hard-reasoning & debugging — root cause, algorithms, concurrency, tradeoffs |
| [`ehr-fhir-sync-architect`](agents/ehr-fhir-sync-architect.md) | `reason` | Design/implement/review EHR/FHIR integration for home-health charting |
| [`hipaa-privacy-reviewer`](agents/hipaa-privacy-reviewer.md) | `review` | Focused HIPAA/privacy/security review of PHI-handling code |
| [`home-health-scribe-architect`](agents/home-health-scribe-architect.md) | `reason` | Architecture for AI scribe systems in home-health workflows |
| [`scribe-test-engineer`](agents/scribe-test-engineer.md) | `test` | Unit/integration tests for AI scribe features with edge-case coverage |

### Config & Single Sources of Truth

- [`roles.yaml`](roles.yaml) — single source of truth for `role → model`,
  `agent → role`, and named presets (`anthropic`: Opus 5.5 for orchestration,
  research, reasoning, review; Sonnet 5.5 for implementation, testing,
  structured, task, and `smol` — no Haiku anywhere; `gemini`: Neon for
  high-reasoning roles and **Gemini Helium** for fast execution tiers).
- [`AGENTS.md`](AGENTS.md) — global engineering principles (*Be definitive, not
  defensive*, *Design & Paper mocking*) + OpenCode strength-based model routing
  and `VERIFY-AT-END` policy.
- [`opencode.jsonc`](opencode.jsonc) — OpenCode model routing,
  `subagent_depth: 3`, 20 scoped MCP servers (including `recraft`, `rive`, and
  `lottiefiles`), and plugins (`opencode-claude-auth`, `opencode-surplus`).
- [`plugins/mask-home.ts`](plugins/mask-home.ts) — OpenCode plugin masking the
  home directory path in prompts/outputs.
- [`antigravity/principles.md`](antigravity/principles.md),
  [`antigravity/routing.md`](antigravity/routing.md), and
  [`antigravity/tier_overrides.json`](antigravity/tier_overrides.json) —
  Antigravity-specific principles (with workflow & verification triggers),
  `/swarm` & `/teamwork` micro-task fan-out routing, and client-side Helium
  tier overrides.

## Flagship: the create-harness skill

A **harness** is a team of eight specialized AI subagents that work together through a five-phase loop:

1. **Scope** -- define the objective, boundaries, and done criteria
2. **Research** -- parallel codebase exploration producing structured findings
3. **Plan** -- deterministic DAG builder groups findings into dependency-aware waves
4. **Execute** -- parallel implementation with JIT prompt generation, pipeline runners, and two-tier failure recovery
5. **Wrap** -- serial end-of-run verification (`VERIFY-AT-END`) and final report

The system handles the hard parts of multi-agent orchestration: context isolation between agents, file-conflict detection, dependency ordering, warm/cold retry on failures, and persistent scratchpads for audit trails.

## Architecture

```
                    ┌──────────────┐
                    │  Orchestrator │  (parent agent running the skill)
                    └──────┬───────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
    ┌─────▼─────┐   ┌─────▼─────┐   ┌─────▼─────┐
    │  Research  │   │  Research  │   │  Research  │   Phase 1 (parallel)
    │  (area A)  │   │  (area B)  │   │  (area C)  │
    └─────┬──────┘   └─────┬──────┘   └─────┬──────┘
          └────────────────┼────────────────┘
                           │
                    ┌──────▼───────┐
                    │ DAG Builder   │  Phase 2 (deterministic)
                    │ (Python)      │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │  Wave 1    │  Wave 2    │  ...
              │            │            │
         ┌────┼────┐  ┌───┼───┐        │
         │    │    │  │   │   │        │
        F01  F02  F03 F04 F05          │  Phase 3 (wave-parallel)
         │    │    │  │   │   │        │
    Each harness-pipeline runner:      │
    prompt → impl → debug? → test      │
    (wave-level review gate after)     │
              └────────────────────────┘
                           │
                    ┌──────▼───────┐
                    │ Verify+Report │  Phase 4 (serial VERIFY-AT-END)
                    └──────────────┘
```

### The eight harness roles

| Role | Agent | Edits code? | Purpose |
|------|-------|-------------|---------|
| **Research** | `harness-research` | No | Explore codebase, produce structured findings with file:line refs |
| **Prompt author** | `harness-prompt` | No | Write self-contained implementation prompts per finding |
| **Pipeline runner** | `harness-pipeline` | No (orchestrates) | Own one finding's `impl → debug? → test` gate sequence & warm retries |
| **Implementation** | `harness-impl` | Yes | Execute one prompt, produce one focused diff |
| **Review** | `harness-review` | No | Wave-level PR-Agent review gate over merged wave diffs |
| **Debug** | `harness-debug` | No | Root-cause analysis when impl hits a blocker or regression |
| **Unit test** | `harness-test` | Yes | Write regression tests locking in the fix (orchestrator runs suites at end) |
| **Recovery** | `harness-recovery` | No | Rewrite failed prompts with narrower scope for cold retry |

### Key design decisions

- **JIT prompt generation**: Wave 2 prompts are written *after* Wave 1 completes, so they incorporate actual changes rather than stale hypotheses.
- **Two-tier failure recovery**: warm retry (resume via saved agent/conversation ID) preserves context; cold retry (`harness-recovery`) rewrites the prompt with narrower scope.
- **Deterministic DAG builder**: a Python script (not an LLM) computes wave ordering from dependency and file-overlap metadata (Markdown or JSON findings). No hallucinated schedules.
- **VERIFY-AT-END**: subagents never run compilers, typecheckers, linters, builds, or test suites; the orchestrator runs verification serially (`concurrency = 1`) once at the end to avoid exhausting a 24 GB laptop.
- **Scratchpad protocol**: every subagent writes to a UUID-keyed file as it works, creating an audit trail for recovery and wrap-up.

## Repository structure

```
harness-setup/
├── README.md
├── LICENSE
├── AGENTS.md               # Global principles + OpenCode model routing
├── opencode.jsonc          # OpenCode model routing, 20 MCP servers, plugins
├── roles.yaml              # Single source of truth for roles, pins & presets
├── install.sh              # Unified installer (--claude, --omp, --antigravity/--agy)
├── pyproject.toml          # Dev deps (pytest) for running tests
├── lib/link.sh             # Shared symlink/backup helpers
├── plugins/mask-home.ts    # OpenCode home-path masking plugin
│
├── skills/                 # 15 core skills (installed globally across harnesses)
│   ├── arena-interrogate/
│   ├── code-design-standards/
│   ├── codebase-archaeology/
│   ├── create-harness/     # Flagship orchestration (+ SKILL.omp.md, SKILL.antigravity.md)
│   │   ├── schemas/        # JSON schemas for findings, verdicts, recovery
│   │   ├── templates/      # objective / finding / impl-prompt / pipelines / scratchpad
│   │   ├── scripts/build_pipelines.py   # Deterministic DAG builder
│   │   └── examples/
│   ├── formal-verification/
│   ├── long-horizon-orchestration/
│   ├── motion-design/
│   ├── poteto-workflows/   # Playbooks + scripts/watch-pr & worktree-audit.sh
│   ├── pr-review/          # BYOK PR-Agent CLI (+ SKILL.antigravity.md)
│   ├── reputable-design-system/ # (+ SKILL.antigravity.md)
│   ├── skill-creator/      # (+ SKILL.antigravity.md)
│   ├── skillsmp-discovery/ # (+ SKILL.antigravity.md)
│   ├── thermo-nuclear-code-quality-review/ # (+ SKILL.antigravity.md)
│   ├── thinking-tools/
│   └── verification-skill/
│
├── agents/                 # 14 subagent sources of truth
│   ├── harness-{research,prompt,pipeline,impl,review,debug,test,recovery}.md
│   ├── coder.md            deep-reasoner.md
│   ├── ehr-fhir-sync-architect.md    hipaa-privacy-reviewer.md
│   └── home-health-scribe-architect.md  scribe-test-engineer.md
│
├── claude/                 # Claude Code build target & installer
│   ├── build.py            install.sh   mcp.sh   routing.md   settings.json
│   ├── CLAUDE.md           agents/*.md  (generated)
│
├── omp/                    # oh-my-pi build target, extension & Surplus catalog
│   ├── build.py            install.sh   mcp.py   merge_config.py   policy.py   surplus.py
│   ├── routing.md          AGENTS.md    RULES.md (generated)
│   ├── config.fragment.yml models.fragment.yml   mcp.json   agents/*.md (generated)
│   └── extension/          # omp policy & supermemory extensions
│
├── antigravity/            # Google Antigravity build target, hooks, MCP ports & plugins
│   ├── build.py            install.sh   mcp.py   merge_hooks.py   merge_settings.py
│   ├── principles.md       routing.md   tier_overrides.json
│   ├── AGENTS.md           agents/*.md  mcp_config.json   policy.json (generated)
│   ├── hooks/              # policy_guard.py (PreToolUse + PreInvocation), supermemory_hook.py
│   ├── hooks.json          settings.fragment.json
│   ├── mcp-servers/        # brave_search.sh, surplus_decisions_mcp.py, supermemory_mcp.py
│   └── plugins/            # 6 disabled-by-default domain packs
│       ├── design-ui/      game-art/    healthcare/
│       └── mobile-ios/     quant/       supabase-pack/
│
└── tests/                  # pytest suite across all 4 targets, hooks, policies & scripts
```

## Installation

### OpenCode (default)

```bash
./install.sh
```

Symlinks everything into `~/.config/opencode/` so the repo stays the single
source of truth and edits go live immediately:

- every dir in `skills/` → `~/.config/opencode/skills/<name>` (skills with
  `SKILL.omp.md` or `SKILL.antigravity.md` use a real directory of per-entry
  symlinks hiding those variant files)
- every file in `agents/` → `~/.config/opencode/agents/<name>.md`
- every file in `plugins/` → `~/.config/opencode/plugins/<name>.ts`
- `AGENTS.md` and `opencode.jsonc` → `~/.config/opencode/`

The script is idempotent (re-run after pulling updates). If a target already
exists as a real file/dir, it is backed up to `<target>.bak-<timestamp>` before
the symlink is created; existing symlinks are replaced in place.

### Claude Code

```bash
./install.sh --claude
```

The same repo also drives [Claude Code](https://claude.com/claude-code).
`agents/*.md`, `roles.yaml`, `AGENTS.md`, and `opencode.jsonc` stay the source
of truth, and `claude/` holds only what Claude Code needs on top of them:

| Path | What it is |
|------|------------|
| `claude/build.py` | Generates `claude/agents/*.md` and `claude/CLAUDE.md` from the shared sources. `tests/test_claude_build.py` fails when they are out of date. |
| `claude/agents/*.md` | **Generated** from `agents/*.md`: frontmatter mapped (`permission` → `disallowedTools`, pins from `roles.yaml` / `opencode.jsonc`), `Task`/`task_id` → `Agent`/`SendMessage`. |
| `claude/CLAUDE.md` | **Generated**: the principles section of `AGENTS.md` + `claude/routing.md` (the roster in Claude Code names). |
| `claude/routing.md` | Hand-written model routing for Claude Code. |
| `claude/settings.json` | Merged into `~/.claude/settings.json`: denies `codegraph init/index/uninit`, sets subagent depth. |
| `claude/mcp.sh` | Registers every MCP server from `opencode.jsonc` (including `recraft`, `rive`, `lottiefiles`) in user scope and project-local overrides. Skips existing servers; no secrets in config. |
| `claude/install.sh` | Runs all of the above; links `skills/*`, the agents, and `CLAUDE.md` into `~/.claude/`. |

After editing an agent, a pin, `AGENTS.md`, or `claude/routing.md`, re-run
`./install.sh --claude` (or `python3 claude/build.py`). Then run `/mcp` in
Claude Code to sign in to OAuth servers.

Claude Code differences from the OpenCode setup:

- **Per-agent MCP scoping is generated** from the `opencode.jsonc` allowlists
  into each agent's `disallowedTools`. Claude Code defers MCP tool schemas until
  a tool is used, so the scoping limits which (often write-capable) servers an
  agent may call rather than saving tokens.
- **`harness-pipeline`'s spawn allowlist is prompt-enforced.** Claude Code
  ignores `Agent(type)` restrictions inside subagents. Leaf roles still cannot
  spawn (`disallowedTools: Agent`). The `create-harness` skill's "Running under
  Claude Code" section has the full mapping.
- **Not ported:** `mask-home` (no hook rewrites built-in tool output) and
  `opencode-claude-auth` (not needed).
- **Supermemory (enabled projects only)** lives outside this repo: the
  `claude()` function in `~/.zshrc` loads a pinned copy of
  `supermemoryai/claude-supermemory` from `~/.claude/vendor/claude-supermemory`
  with `--plugin-dir`, only in the checkouts and worktrees of the projects
  listed in `_supermemory_projects` (`ai-scribe`, `ai-insurance`), sharing the
  Keychain key and container with OpenCode, omp, and Antigravity.

### omp (oh-my-pi)

```bash
./install.sh --omp
```

Installs into omp's agent dir, `~/.omp/agent/` (override with
`PI_CODING_AGENT_DIR=/some/dir ./install.sh --omp`). `omp/build.py` runs first
and regenerates the files below from `roles.yaml`, `agents/*.md`, `AGENTS.md`,
and `opencode.jsonc`:

| Source | Lands at |
|--------|----------|
| `omp/agents/*.md` | symlinks in `~/.omp/agent/agents/` |
| `omp/RULES.md`, `omp/AGENTS.md` | symlinks in `~/.omp/agent/` |
| `skills/<name>` | symlink `~/.omp/agent/skills/<name>` |
| `skills/create-harness` | a **copy** (real dir): omp uses `SKILL.omp.md` as its `SKILL.md`. Re-run `./install.sh --omp` after editing it. |
| `omp/config.fragment.yml` | merged into `~/.omp/agent/config.yml` (includes `gemini` preset with Gemini Helium fast tiers and `anthropic` preset) |
| `omp/models.fragment.yml` | `providers.surplus` merged into `~/.omp/agent/models.yml` |
| `omp/mcp.json` | merged into `~/.omp/agent/mcp.json` (including `recraft`, `rive`, `lottiefiles`) |
| `omp/extension/` | policy enforcement (`policy.json`, spawn & MCP scoping) and Supermemory extension |

Claude Code and OpenCode never see `SKILL.omp.md` or `SKILL.antigravity.md`:
their installers create a real directory of per-entry symlinks excluding variant
files.

`config.yml` is also written by omp itself (`/model`, `omp config set`), so it
is merged, not linked. Only `modelRoles`, `modelPresets`,
`task.maxRecursionDepth`, and `bash.patterns` (deny patterns placed first) are
touched; the existing file is backed up to `config.yml.bak-<timestamp>` first.

**Surplus Intelligence.** `omp/models.fragment.yml` declares the `surplus`
provider (`https://api.surplusintelligence.ai/v1`, `openai-completions`) with
every chat model from the public catalog (`GET /v1/models`, no key needed).
Refresh with `python3 omp/surplus.py refresh` and drift-check with
`python3 omp/surplus.py check`. Keys resolve at request time from
`$SURPLUS_API_KEY` or `~/.local/share/opencode/auth.json` (via `jq`); no secret
is written to disk.

omp's `enabledProviders` must not include `claude` or `opencode`, or omp also
loads those tools' skill and agent directories and sees every skill twice.

### Google Antigravity (`agy` / IDE / App)

```bash
./install.sh --antigravity   # or ./install.sh --agy
```

Installs into Antigravity's global customization root (`~/.gemini/config/`,
override with `ANTIGRAVITY_CONFIG_DIR`) and CLI settings
(`~/.gemini/antigravity-cli/settings.json`, override with
`ANTIGRAVITY_CLI_DIR`). `antigravity/build.py` runs first and regenerates all
artifacts from `agents/*.md`, `roles.yaml`, `antigravity/principles.md`,
`antigravity/routing.md`, `antigravity/tier_overrides.json`, `opencode.jsonc`,
and `claude/settings.json`. `antigravity/install.sh` also prunes broken symlinks
from `skills/`, `agents/`, and `plugins/` on every run.

| Source | Lands at |
|--------|----------|
| `antigravity/agents/*.md` | symlinks in `~/.gemini/config/agents/` (10 custom subagents: `coder`, `deep-reasoner`, and 8 `harness-*`; healthcare domain agents excluded; mapped to `inherit`/`flash`/`flash_lite`, never `pro`, with recursive depth-4 fan-out instructions) |
| `antigravity/AGENTS.md` | symlink at `~/.gemini/config/AGENTS.md` (`antigravity/principles.md` + `antigravity/routing.md`) |
| `skills/<name>` | symlink `~/.gemini/config/skills/<name>`, or adapted **copy** when `SKILL.antigravity.md` exists (`create-harness`, `pr-review`, `reputable-design-system`, `skill-creator`, `skillsmp-discovery`, `thermo-nuclear-code-quality-review`) |
| `antigravity/plugins/<name>` | symlinks in `~/.gemini/config/plugins/` (6 disabled-by-default domain packs: `design-ui`, `game-art`, `healthcare`, `mobile-ios`, `quant`, `supabase-pack`) |
| `antigravity/mcp_config.json` | merged into `~/.gemini/config/mcp_config.json` (10 global servers: `cloudflare`, `context7`, `supermemory-docs`, `linear`, `google-sheets` [disabled], `brave-search`, `cbinsights`, `recraft`, plus stdio ports `surplus-decisions` and `supermemory`; 9 niche servers live in plugins) |
| `antigravity/hooks.json` | merged into `~/.gemini/config/hooks.json` (`policy_guard.py` on `PreToolUse` + `PreInvocation`; `supermemory_hook.py` for project-scoped recall/capture) |
| `antigravity/policy.json` | generated policy consumed by `policy_guard.py` (MCP allowlists, spawn rules, recursion depth, model bans, and client-side tier overrides) |
| `antigravity/settings.fragment.json` | `permissions.deny` merged into `~/.gemini/antigravity-cli/settings.json` |

Antigravity architecture & guardrails (`policy_guard.py`):

- **Client-side Gemini Helium tier overrides:** `antigravity/tier_overrides.json`
  → `antigravity/policy.json` transparently rewrites `flash` → `Gemini Helium (High)`
  and `flash_lite` → `Gemini Helium (Low)` (and `/swarm` `flash` → `gemini-helium-high`,
  `flash_lite` → `gemini-helium-low`) via `PreToolUse` `overwrite`. Override or
  clear any tier locally with `null` in `~/.gemini/config/tier_overrides.json`.
- **Model & token-spend bans:** `PreInvocation` kill-switch terminates turns on
  Carbon-tier models; subagents, `run_workflow`, and `/swarm` block Carbon,
  Hydrogen, and `pro`. Coordinators must pass an explicit `model` on `swarm`
  `add`, while worker helpers inherit their parent's non-Carbon model.
- **Recursive fan-out & orchestration:** `task.maxRecursionDepth: 4` with zero
  concurrency cap; `/teamwork` shell frames (`teamwork`,
  `teamwork_orchestrator`) are transparent to depth counting, and read-only
  agents (`harness-debug`, `harness-research`, `harness-review`) may only spawn
  read-only targets. `create-harness` uses `run_workflow` (`agent(..., schema=...)`,
  `parallel()`, `pipeline()`, `workspace="branch"`) and `invoke_subagent`.
- **Scoped MCP access:** Main session sees all configured servers; every custom
  agent gets `brave-search` and `context7` for web research alongside its
  `opencode.jsonc` allowlist; `/swarm`, `/teamwork`, and built-in
  `research`/`self` may use all dev/read servers plus `comfy-cloud`, while
  spend/external-write servers (`cbinsights`, `cloudflare`, `figma`,
  `google-sheets`, `recraft`, `stripe`, `telnyx`) remain main-session-only.
- **Stdio ports & zero secrets in config:** `surplus_decisions_mcp.py` and
  `supermemory_mcp.py` + `supermemory_hook.py` mirror the omp extensions with
  the same Keychain item (`supermemory-api-key`), project scoping (`ai-scribe`,
  `ai-insurance` + worktrees), and `NO_MEMORY=1` opt-out. `brave-search` reads
  `~/.config/opencode/brave-api-key` via `brave_search.sh`; `figma` inherits
  `FIGMA_API_KEY` from the environment; OAuth servers authenticate via
  Antigravity's MCP flow.

## Usage

The harness activates automatically when you ask your agent to do something that matches a skill's trigger patterns:

- "Find bugs in the recording feature and fix them"
- "Audit the API routes for performance issues, then implement fixes"
- "Decompose this refactor into parallel tasks"

Or invoke skills explicitly (e.g., `/skill create-harness`, `/pr-review`,
`/formal-verification create`, `/verification-skill create`, `/thinking-tools <mode>`).

### Minimal `create-harness` example

```
You: "Find and fix correctness bugs in src/auth/"

Orchestrator:
  Phase 0 → writes plan/objective.md
  Phase 1 → spawns parallel research agents scoped to src/auth/
  Phase 2 → runs build_pipelines.py → plan/pipelines.md
  Phase 3 → Wave 1: generates prompts, runs harness-pipeline (impl + test) in parallel,
            then wave-level review gate
          → Wave 2: JIT prompts with Wave 1 context, runs remaining pipelines
  Phase 4 → runs serial VERIFY-AT-END checks, writes plan/report.md, surfaces summary
```

### PR Review skill

The `pr-review` skill provides AI-powered code review using
[PR-Agent](https://github.com/qodo-ai/pr-agent). It runs locally with your own
LLM API key (BYOK):

```
You: "/pr-review" or "review my changes"

Agent:
  1. Ensures PR-Agent is installed (isolated venv)
  2. Runs pr-agent review against local diff or PR URL
  3. Parses output into structured findings
  4. Presents results with severity, file, line, problem, fix
```

#### Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PR_AGENT_MODEL` | No | `anthropic/claude-opus-5-5` | LLM model |
| `OPENAI_KEY` | If using OpenAI | - | OpenAI API key |
| `ANTHROPIC_KEY` | If using Claude | - | Anthropic API key |

### The DAG builder

The `build_pipelines.py` script is the deterministic planner:

```bash
python skills/create-harness/scripts/build_pipelines.py \
  --findings plan/findings.md \
  --output   plan/pipelines.md \
  --title    "Auth module bugs"
```

It reads the findings table (or `--findings-json`), builds a dependency graph
from `Depends on` and `Touches files` metadata, detects cycles, and
topologically sorts into waves. Exit codes: 0 = success, 1 = validation error,
2 = parse error.

## Runtime artifacts

When a harness runs, it creates a `plan/` directory in the target repo (or
`<artifactDir>/scratch/` under Antigravity):

```
plan/
├── objective.md            # Phase 0 scope
├── findings.md             # Phase 1 aggregated findings table
├── pipelines.md            # Phase 2 wave plan
├── prompts/                # Phase 3a per-finding implementation prompts
│   ├── F01-auth-bypass.md
│   ├── F02-token-leak.md
│   └── F02.recovery-1.md   # Recovery prompt (if cold retry was needed)
├── scratch/                # Subagent working memory (gitignore recommended)
│   ├── research-auth-<uuid>.md
│   ├── impl-F01-<uuid>.md
│   └── test-F01-<uuid>.md
└── report.md               # Phase 4 summary
```

Recommended `.gitignore` addition:

```
plan/scratch/
```

## Requirements

- One or more supported harnesses: OpenCode, Claude Code, omp, or Google Antigravity (`agy`)
- Python 3.10+ (for build scripts, hooks, MCP stdio ports, `build_pipelines.py`, and `pr-review`)
- An LLM API key for `pr-review` (`OPENAI_KEY`, `ANTHROPIC_KEY`, etc.)
- `git` CLI (for `pr-review` local diff mode) and `gh` CLI (optional, for PR URL auto-detection and `watch-pr`)

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Verify generated target artifacts are in sync
python3 claude/build.py --check
python3 omp/build.py --check
python3 antigravity/build.py --check

# Run tests
pytest tests/ -v
```

## License

MIT
