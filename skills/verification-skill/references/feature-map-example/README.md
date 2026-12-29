# Notes verification map

This directory is the maintained source for verifying the user-facing behavior of Notes. Read the index before driving the app, then open only the feature file(s) matching the change under test.

## Baseline preconditions

- Launch Notes at `http://127.0.0.1:4173` with a disposable data directory.
- Set `NOTES_DATA_DIR=/tmp/notes-verify-$RUN_ID` so concurrent runs do not share state.
- Seed notes titled `Quarterly plan` (body: `Draft budget`) and `Grocery list`.
- Run `control-notes doctor` and confirm expected URL, data directory, and build revision.
- Never drive an instance not started by this verification run.

## Driving conventions

- Start every recipe from the baseline state unless its preconditions state otherwise.
- Prefer ARIA roles and accessible names over CSS selectors or DOM position.
- Treat every command as literal; keep quoted names and flags unchanged.
- Restore seeded data after mutations. Do not delete proof artifacts during cleanup.

## Proof and skip reporting

- Capture the user action and resulting state, not only the final screen.
- UI proof includes an ARIA snapshot and a screenshot with app identity visible.
- CLI proof includes command, stdout, stderr, and exit code.
- Mutation proof includes a read-only second view confirming persistence.
- Record feature ID and entry point with every artifact.
- Report unreachable paths with the attempted command and unmet precondition; never claim a skipped entry point was verified through another path.

## Feature entry contract

Each feature file starts with an H1 title and one sentence describing user-visible behavior, followed by four H2 sections in exact order:

1. `Sub-features` — short IDs with one line per behavior.
2. `How to get to it (user POV)` — every user entry point.
3. `Driving it with <harness>` — starts with `Preconditions:`, then labeled bullets pairing action, literal command, and observable result.
4. `Gotchas` — traps that can waste or invalidate a run.

## Features (sweep order)

- [Create a note](./create-note.md) — browser and CLI creation, cancellation, persistence, and cleanup.
- [Search notes](./search.md) — toolbar, keyboard, and CLI search with match, empty, and clear states.
