# Search notes

Search lets a user find notes by title or body text, open a matching note, and distinguish no matches from an unavailable search.

## Sub-features

- `search-open` opens search from each supported browser entry point.
- `search-match` returns title and body matches without mutating note data.
- `search-open-result` opens a matching result in the note editor.
- `search-empty` shows a clear empty state when no notes match.
- `search-clear` restores the recent-notes view.
- `search-cli` returns matching notes from the terminal.

## How to get to it (user POV)

- Choose the `Search` button in the browser toolbar.
- Press `/` in the browser while focus is outside an editable field.
- Run `notes search <query>` in a terminal.

## Driving it with control-notes

Preconditions:

- Notes is healthy at `http://127.0.0.1:4173` and `control-notes doctor` passes.
- Seeded note `Quarterly plan` contains body text `Draft budget`.

- **Toolbar entry.** Run `control-notes browser click --role button --name "Search"`. Dialog `Search notes` opens with focus in its searchbox.
- **Keyboard entry.** Close the dialog, focus the page, and run `control-notes browser press --key "/"`. The same dialog opens without typing `/`.
- **Title & body match.** Fill `quarterly`, verify `Quarterly plan` appears and `Grocery list` does not; replace with `budget` and verify `Quarterly plan` stays with a body excerpt.
- **Open result.** Click link `Quarterly plan`; dialog closes and editor heading reads `Quarterly plan`.
- **Empty & clear states.** Reopen search, fill `volcano`, confirm status `No matching notes`; click `Clear search`, confirm searchbox clears and `Recent notes` returns.
- **CLI match & miss.** Run `control-notes cli -- notes search "quarterly" --format json` (exit `0`, contains `Quarterly plan`) and `notes search "volcano" --format json` (exit `0`, stdout `[]`).
- **Proof.** Capture `artifacts/search/results.aria.txt` and `artifacts/search/results.png` showing Notes, the query, and `Quarterly plan`.

## Gotchas

- Pressing `/` inside an input types `/` instead of opening search.
- Results debounce; wait for the results list or empty status, never a fixed sleep.
- Archived notes are excluded unless `Include archived` is toggled.
- CLI defaults to human output; always pass `--format json` for assertions.
