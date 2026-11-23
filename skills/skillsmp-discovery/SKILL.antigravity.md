---
name: skillsmp-discovery
description: This skill should be used when the user asks to find, browse, compare, or install community skills from SkillsMP (skillsmp.com), or when a needed skill may already exist in a public marketplace.
license: MIT
---

# SkillsMP Discovery

Use this skill to discover and install community skills from SkillsMP into the
shared harness (`~/opencode-harness/skills/`) or directly into Antigravity,
opencode, Claude Code, or omp.

## When to use

- The user asks for a capability that might already exist as a public skill.
- The user asks to search SkillsMP by topic or use case.
- The user asks to install a community skill into Antigravity or the shared harness.

## Search workflow

`<skill-dir>` below is the absolute path of the directory containing this
`SKILL.md` (in Antigravity, `~/.gemini/config/skills/skillsmp-discovery`).
Substitute that absolute path wherever `<skill-dir>` appears in a command.

1. Search SkillsMP with:

```bash
python3 "<skill-dir>/scripts/skillsmp_search.py" --query "<search query>"
```

2. If `SKILL_MAP_API_KEY` is set, the script uses SkillsMP API endpoints.
3. If no API key is set (or API lookup fails), the script falls back to parsing SkillsMP search results via `r.jina.ai`.
4. Present top matches with repo, skill name, and short description.

## Install workflow

After the user chooses a result, install it into the shared source-of-truth
repo so every harness gets it (preferred), or directly into Antigravity:

**Recommended (shared across Antigravity, omp, Claude Code, opencode):**
```bash
python3 "<skill-dir>/scripts/skillsmp_install.py" \
  --repo "owner/repo" \
  --skill-name "skill-name" \
  --target-dir "$HOME/opencode-harness/skills"
cd "$HOME/opencode-harness" && ./install.sh --antigravity
# Re-run ./install.sh --omp, ./install.sh --claude, or ./install.sh for the other harnesses too.
```

**Antigravity-only direct install:**
```bash
python3 "<skill-dir>/scripts/skillsmp_install.py" \
  --repo "owner/repo" \
  --skill-name "skill-name" \
  --target-dir "$HOME/.gemini/config/skills"
```

Useful flags:

- `--dry-run` to preview what would be installed.
- `--overwrite` to replace an existing local copy.
- `--target-dir` to install to a non-default skills directory.

## Verify installation

- Antigravity: confirm `~/.gemini/config/skills/<name>/SKILL.md` exists (with YAML frontmatter containing `name` matching the folder and `description`).
- omp: confirm `${PI_CODING_AGENT_DIR:-$HOME/.omp/agent}/skills/<name>/SKILL.md` exists after `./install.sh --omp`.
- Claude Code: confirm `~/.claude/skills/<name>/SKILL.md` exists after `./install.sh --claude`.
- opencode: run `opencode debug skill` and confirm the skill appears in the discovered list.

## Notes

- Antigravity requires `SKILL.md` frontmatter with `name` (matching directory name) and `description`; inspect third-party skills and add frontmatter if missing before relying on them.
- Review third-party skill content before relying on it.
- If multiple skills are found in a repository, provide `--skill-name` to disambiguate.
