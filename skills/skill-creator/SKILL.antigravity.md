---
name: skill-creator
description: Guide for creating effective skills. This skill should be used when users want to create a new skill (or update an existing skill) that extends agent capabilities with specialized knowledge, workflows, or tool integrations.
license: MIT
---

# Skill Creator

This skill provides guidance for creating effective skills across the shared
`~/opencode-harness` toolbox (Antigravity, omp, Claude Code, and OpenCode).

## About Skills

Skills are modular, self-contained packages that extend agent capabilities by providing
specialized knowledge, workflows, and tools. Think of them as "onboarding guides" for specific
domains or tasks — they transform a general-purpose agent into a specialized agent
equipped with procedural knowledge that no model can fully possess.

### What Skills Provide

1. Specialized workflows - Multi-step procedures for specific domains
2. Tool integrations - Instructions for working with specific file formats or APIs
3. Domain expertise - Company-specific knowledge, schemas, business logic
4. Bundled resources - Scripts, references, and assets for complex and repetitive tasks

### Anatomy of a Skill

Every skill consists of a required `SKILL.md` file and optional bundled resources:

```text
skill-name/
|-- SKILL.md (required)
|   |-- YAML frontmatter metadata (required)
|   |   |-- name: (required, matches folder name)
|   |   `-- description: (required)
|   `-- Markdown instructions (required)
|-- SKILL.antigravity.md (optional — only if Antigravity-specific primitives are needed)
|-- SKILL.omp.md (optional — only if omp-specific primitives are needed)
`-- Bundled Resources (optional)
    |-- scripts/          - Executable code (Python/Bash/etc.)
    |-- references/       - Documentation intended to be loaded into context as needed
    `-- assets/           - Files used in output (templates, icons, fonts, etc.)
```

#### SKILL.md (required)

**Metadata Quality:** The `name` and `description` in YAML frontmatter determine when the agent activates the skill. Be specific about what the skill does and when to use it. Use third-person phrasing (e.g. "This skill should be used when...").

#### Bundled Resources (optional)

- **Scripts (`scripts/`)**: Executable code for deterministic or repeatedly rewritten steps.
- **References (`references/`)**: Detailed docs loaded on demand so `SKILL.md` stays lean (Antigravity truncates `SKILL.md` bodies past **24,000 bytes**, so keep every `SKILL.md` / `SKILL.antigravity.md` body under 24 KB).
- **Assets (`assets/`)**: Templates, schemas, or static files used in outputs rather than loaded into context.

### Progressive Disclosure Design Principle

1. **Metadata (name + description)** - Always in context (~100 words)
2. **SKILL.md body** - Loaded on demand when the skill triggers
3. **Bundled resources** - Read or executed only as needed

## Skill Creation Process

### Step 1: Understanding the Skill with Concrete Examples

Clarify concrete usage examples and trigger phrases before authoring. Avoid asking too many questions at once.

### Step 2: Planning the Reusable Skill Contents

For each example, identify reusable `scripts/`, `references/`, and `assets/` that avoid repeating boilerplate or loading bulky docs unnecessarily.

### Step 3: Initializing the Skill

1. Run `mkdir -p ~/opencode-harness/skills/<skill-name>` (lowercase-hyphenated).
2. Create `~/opencode-harness/skills/<skill-name>/SKILL.md` with YAML frontmatter (`name` identical to the directory name, and `description`).
3. Create `scripts/`, `references/`, and `assets/` only if needed.
4. If the skill uses harness-specific primitives (e.g. `run_workflow` / `invoke_subagent` in Antigravity vs `eval` / `agent://` in omp), also create `SKILL.antigravity.md` (and/or `SKILL.omp.md`).

**Where skills live:** Always create and edit skills under `~/opencode-harness/skills/<skill-name>/`, the single source of truth. Then run:

- `./install.sh --antigravity` (installs into `~/.gemini/config/skills/`, copying `SKILL.antigravity.md` as `SKILL.md` when present)
- `./install.sh --omp` (installs into `~/.omp/agent/skills/`)
- `./install.sh --claude` (installs into `~/.claude/skills/`)
- `./install.sh` (installs into `~/.config/opencode/skills/`)

Never write skills directly into `~/.gemini/config/skills`, `~/.omp/agent/skills`, `~/.claude/skills`, or `~/.config/opencode/skills`.

### Step 4: Edit the Skill

Write instructions in **imperative/infinitive form** (verb-first instructions). Focus on non-obvious procedures, domain details, and exact paths to bundled `scripts/`, `references/`, and `assets/`.

### Step 5: Validating and Installing a Skill

1. Confirm `SKILL.md` (and any `SKILL.antigravity.md`) frontmatter has both `name` and `description`.
2. Confirm `name` equals the skill directory name.
3. Confirm every `scripts/`, `references/`, and `assets/` path mentioned exists.
4. Run `./install.sh --antigravity` (plus `./install.sh --omp`, `./install.sh --claude`, `./install.sh` as needed) from `~/opencode-harness`.

### Step 6: Iterate

Test the skill on real tasks, notice friction or ambiguity, update the source under `~/opencode-harness/skills/<skill-name>/`, and re-run the installer if the skill uses a copied variant (`SKILL.antigravity.md` / `SKILL.omp.md`).
