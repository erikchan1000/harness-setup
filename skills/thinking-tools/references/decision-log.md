# Decision log (`show-me-your-work`)

Keep one reviewable, append-only decision trail for long-running, multi-phase, or unattended work so a human can audit what happened after stepping away.

## Format

One TSV file, one row per decision. Keep every cell single-line. Evidence must be a pointer, never prose.

Columns:

| Column | Content |
|---|---|
| `ts` | ISO8601 UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`). |
| `phase` | Phase or workstream (reserve `start` strictly for multi-run boundaries below). |
| `decision` | What was chosen or done, one line. |
| `why` | Plain-English reason. State principles plainly, not as jargon tags. |
| `evidence` | Pointer proving it: commit SHA, PR number, `file:line`, artifact, trace, or screenshot path. Never a paragraph. |
| `result` | Outcome or predicate state: `tests green`, `reverted`, `pixel-diff 0`, `INCONCLUSIVE`, `open`. |

Example:

```tsv
ts	phase	decision	why	evidence	result
2026-05-24T09:02:00Z	frame	counted the work first, about 100 components and roughly 75 hours	wanted to know the size before starting a long run	commit 3a9f1c2	found 5 things to sort out before starting
2026-05-24T09:40:00Z	harness	took screenshots of the old version before changing anything	so we can compare old against new and catch any visual change	scripts/snapshot.sh, baseline/	saved 120 reference screenshots
2026-05-24T11:15:00Z	widget	moved the widget styles over without changing how it looks	keep the change small and the result identical	commit 7c21e0a, pixel-diff 0	looks identical, tests pass
2026-05-24T12:30:00Z	widget	threw out a helper's work because its screenshots were blank	checked the real files instead of trusting its summary	worktree reset	reverted, tightened the instructions for next time
```

## Logging rows with `scripts/log.sh`

Write entries as you would tell a teammate what you did: plain words, concrete actions, zero AI speak or abstract jargon.

Use [../scripts/log.sh](../scripts/log.sh):

```bash
<skill-dir>/scripts/log.sh <logfile> <phase> <decision> <why> <evidence> <result>
```

What `log.sh` guarantees:

- Creates missing parent directories automatically.
- Writes the TSV header row on first use using `>>` (never `>`), so an existing log cannot be clobbered.
- Stamps `ts` in UTC ISO8601 (`date -u +%Y-%m-%dT%H:%M:%SZ`).
- Replaces stray tabs, newlines, and carriage returns with spaces so rows stay single-line.
- Prefixes any cell starting with `=`, `+`, `-`, or `@` with a single quote (`'`) to prevent spreadsheet formula injection from untrusted titles, filenames, or generated text.

If you ever append with `printf`, apply the same single-line and formula-prefix sanitization.

### What to log

Log decision points and checkpoints, not every tool call:

- A fork chosen or tradeoff accepted.
- A unit completed with its verification result.
- A pivot or revert with its trigger.
- A blocker surfaced or a gate fixed.
- One row per iteration in loop runs.

Skip trivial or self-evident steps.

### Multi-run boundary rule (`phase=start`)

A run is one agent conversation (including later turns and summaries). A pickup, replacement agent, or new chat starts a new run.

- Before appending to an existing log, read its last rows to check whether another run wrote since you last did.
- If the log already has rows when your run first writes (or another run wrote a `start` row since yours), make your first row use phase `start`.
- Name the `ts` range of the prior rows your run did not write, and put this run's conversation/agent id in `evidence`.
- Use phase `start` for nothing else.

## Location and lifecycle

- **Default:** working artifact outside git — `decisions.tsv` in the work directory, or `.audit/<task-slug>.tsv` when multiple efforts run concurrently.
- **Committed:** commit to git only when the work is ambitious enough that a PR reviewer needs the trail to trust the result.
- **Append-only:** never edit or delete history. A wrong call gets a new row that supersedes it.
- **Prefer scripted evidence:** cite outputs from committed scripts over hand-made one-offs.
- **Terminal inspection:** `column -s$'\t' -t decisions.tsv` (GitHub renders committed TSVs as tables).

## End-of-run transcript audit

Before handing back, verify the log told the truth against this run's transcript at `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (using `transcript_full.jsonl` for lines with `truncated_fields`). Do not scan unrelated projects' transcripts.

Check only this run's stretches (each stretch starts at one of this run's `start` rows, or row 1 if this run created the log, and ends at the next `start` row from another run):

1. Every row maps to a real decision or action in the transcript.
2. Every row's evidence pointer resolves and shows what the row claims.
3. Any fork, pivot, or abandoned approach that shaped the work is logged; add missing rows.

Correct the log, never the story. Never edit or delete an existing row (even an invented one): append a superseding row stating what actually happened with a resolving pointer. If this run's work exposes an earlier run's row as wrong, supersede it the same way.

## Cross-model review

Before handing back, spawn a subagent (`invoke_subagent`) on a **different vendor's allowed model** than the one that did the work (for example, Gemini Neon work reviewed by `claude-opus-5-5-high` or `claude-sonnet-5-5-high`, or Claude work reviewed by `inherit`/`gemini-4-neon-high`; never `carbon`, `hydrogen`, or `pro`). Self-review does not substitute.

Give the reviewer the decision log and this run's transcript path. Ask it to scan (not redo the work) for:

- Decisions logged with weak or absent evidence.
- Verification steps skipped or claimed without proof in the transcript.
- Choices that look risky in hindsight (premature, scope-creeping, papering over symptoms).
- Gaps the user would miss on a casual skim.

## Reply contract ("Attention" section)

End every reply for a run that produced a decision trail with an `Attention` section:

```markdown
## Attention
reviewed by <exact-model-name>

- <flag pointing to specific row(s) or transcript moment(s)>
```

`No flags` is valid. Omitting or faking the reviewer model name is not.

## Composing this mode

Other skills and playbooks route their audit trail here instead of inventing their own format. Reference `thinking-tools` (`show-me-your-work`) and let this file own the TSV schema and rules.
