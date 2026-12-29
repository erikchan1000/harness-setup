# Create a note

Create note lets a user save a titled note from the browser or CLI, cancel an unfinished draft, and confirm the saved note from a second user-facing view.

## Sub-features

- `create-open` opens a blank editor from each browser entry point.
- `create-save` persists a title and body.
- `create-cancel` discards an unfinished browser draft.
- `create-cli` creates the same note shape from the terminal.

## How to get to it (user POV)

- Choose the `New note` button in the browser toolbar.
- Press `n` in the browser while focus is outside an editable field.
- Run `notes create --title <title> --body <body>` in a terminal.

## Driving it with control-notes

Preconditions:

- Notes is healthy at `http://127.0.0.1:4173` and `control-notes doctor` passes.
- No note is titled `Release checklist`.

- **Open editor.** Run `control-notes browser click --role button --name "New note"`. A form named `Note editor` appears with focus in the `Title` textbox.
- **Enter content.** Run `control-notes browser fill --role textbox --name "Title" --value "Release checklist"` and `control-notes browser fill --role textbox --name "Body" --value "Tag and publish"`. The `Save note` button becomes enabled.
- **Save note.** Run `control-notes browser click --role button --name "Save note"`. Status `Note saved` appears and the heading reads `Release checklist`.
- **Confirm persistence.** Run `control-notes browser click --role link --name "All notes"` and `control-notes browser click --role link --name "Release checklist"`. The editor displays both saved values.
- **Cancel draft.** Open a new note, fill `Discard me`, and click `Cancel`. The note list returns with no `Discard me` link.
- **CLI entry.** Run `control-notes cli -- notes create --title "CLI note" --body "Created from terminal" --format json`. Exit code `0` and stdout include the new note ID and title.
- **Proof.** Reopen `All notes`, then run `control-notes browser snapshot --aria --path artifacts/create-note/list.aria.txt` and `control-notes browser screenshot --path artifacts/create-note/list.png`. Both artifacts show `Release checklist` and `CLI note`.

## Gotchas

- Pressing `n` while a textbox has focus types `n` instead of opening an editor.
- Titles are trimmed on save; assert the rendered title, not draft input text.
- A save toast alone is insufficient proof; reopen the note from the list.
- Remove `Release checklist` and `CLI note` during cleanup while retaining proof artifacts.
