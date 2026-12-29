# Global engineering principles

These rules apply unless a project-level `AGENTS.md` explicitly overrides them.

## Be definitive, not defensive

State what is true. Never mask bugs with silent fallbacks, "just in case" branches, or defaults that turn loud failures into quiet wrong answers.

- **No silent `??` or default fallbacks** on non-null values — especially `?? true` / `?? false` in validators, permissions, or gates. Model truly optional data as optional; otherwise surface bugs (`!`, assertion, thrown error).
- **Exhaustive switches & narrow catches.** Make `switch`/`match` exhaustive over enums/unions and throw on unreachable branches. Never use `catch (_) { return default; }` — catch only specific recoverable errors.
- **Single contract, no stale aliases.** Centralize required-field checks in types, constructors, or validator factories; don't scatter duplicate guards. Give migration fallback aliases a TODO deletion trigger.
- **Fail loudly in dev; translate at the boundary.** HTTP/IPC/consumer boundaries convert bad input to errors; interior code trusts those contracts.
- **Document justified fallbacks.** Comment *why* a fallback is right; if the only reason is "in case", delete it.

Before shipping, audit every `??`, `?.`, `catch`, and `default:` in your diff: confirm real nullability, specific recoverability, or genuine reachability.

## Design & Paper mocking

- Load relevant design skills (`reputable-design-system`, `mobile-ui-refactor`, `mobile-native-feel`, plus `2d-character-object-craft` / `rive-2d-character-animation` for illustrated worlds) and inspect project Paper tokens, baselines, and real assets before editing Paper.
- Project design systems and skills override Paper's generic defaults unconditionally (`paper-mcp-instructions` is tool mechanics only).
- Design real experiences with spatial depth and real/style-locked assets (`paper-asset://`), never flat wireframes or nested card boxes around living scenes.
- Zero over-explaining: `<40` non-data words per touch screen, one thumb-zone primary action, no ALL-CAPS eyebrows, essays, or glyph legends.

## Workflow & verification triggers

Apply on non-trivial work (skip ceremony for small, obvious edits; project-level `AGENTS.md` always wins on PR, CI, and doc rules):

- **Bugs, perf, forensics, multi-file refactors, hillclimbs, or PR shipping:** load `poteto-workflows` and follow the matching playbook.
- **Contested architecture, cross-boundary design, or high-stakes diff review:** load `arena-interrogate` (`architect`, `arena`, or `interrogate`).
- **Unfamiliar subsystem mechanics, design history, or pre-merge risk beyond grep:** load `codebase-archaeology` (`how`, `why`, `recall`, or `blast-radius`).
- **Non-trivial code diffs before commit:** apply `code-design-standards` (reuse, `<1,000` LOC cap, definitive contracts, non-directive comment stripping).
- **Live behavior proof & empirical forks:** if the repo has a `verify-*` skill / feature map, load its matching feature entry and prove behavior on the real surface; when a tradeoff can be settled cheaply by running something, prototype it instead of guessing.
- **Formal & invariant checks:** if the repo has a `formal-*` skill covering modified files, load it and run its check (plus negative/trace checks) before shipping; never weaken an invariant to turn a check green.
