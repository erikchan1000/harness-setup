---
name: codebase-archaeology
description: "Evidence-first codebase archaeology: trace runtime behavior (how), decision history (why), recent context (recall), pre-merge risk proofs (blast-radius), and plain-language catch-ups (ketchup)."
---

# Codebase Archaeology

Read-only investigation modes for answering how code works, why it exists, what happened recently, what a change could break, and what waits on the user.

## Mode Dispatch

Read the matching reference file before running a mode so you follow its exact workflow and output contract.

| Mode | Trigger patterns | Reference | Primary record |
| --- | --- | --- | --- |
| `how` | "how does X work", code walkthroughs, placement / ownership / layering ("where should this live", "which package owns this") | [how-and-why.md](./references/how-and-why.md) | Live source code (`read_file`, `rg`) |
| `why` | "why does X work this way", design rationale, regressions, postmortems, data-backed thresholds | [how-and-why.md](./references/how-and-why.md) | `git log`/`blame`, PRs/issues (`gh`), ADRs/docs |
| `recall` | "recall my work on X", "where did I leave off", "what have I been working on" | [recall-and-ketchup.md](./references/recall-and-ketchup.md) | `~/.gemini/antigravity-cli/brain/` transcripts + shared record + live `git`/`gh` |
| `blast-radius` | "blast radius of X", "what could this break", reviewing a small diff you do not trust | [blast-radius.md](./references/blast-radius.md) | Diff, non-symbol consumers, pinned dependency source, runnable proof |
| `ketchup` | "catch me up on this chat", deltas since the user's last message, pending decisions (+ optional video walkthrough) | [recall-and-ketchup.md](./references/recall-and-ketchup.md) | Current chat deltas, subagent reports, live PR/agent state |

## Choosing the Right Mode

- **`how` vs. `why`**:
  - Runtime behavior, mental models, and package/layer ownership use `how`.
  - Design rationale, regressions, tradeoffs, and data-backed thresholds use `why`.
  - Pair both before non-trivial refactors or architectural moves.
- **`recall` vs. `ketchup`**:
  - Cross-session context reconstruction (prior chats + external trackers + live state) uses `recall`.
  - Changes since the user's *last message in this chat*, plus every decision waiting on them, use `ketchup`.
- **Pre-merge safety**:
  - Pair `how` with `blast-radius` whenever a diff touches shared contracts, async lifecycle, persistence, config, feature flags, or pinned dependencies.
- **Ambiguous scope**:
  - For `how`, state your interpretation upfront and explore so the user can redirect without blocking.
  - For `recall`, lock the time window (`recent` = last 7 days) and active workspace before searching; never silently turn "all" into "recent N".

## Non-Negotiable Rules

1. **Evidence before prose.**
   Anchor every claim to a real `file:line`, commit SHA, PR/issue number, or `<conversation-id>`. Label deductions explicitly as *inferences*, and state clearly what the record does not answer.
2. **Never guess intent when the record exists.**
   For `why`, inspect both the introducing commit/PR and every subsequent change that altered the behavior or threshold. Do not infer rationale from live code alone.
3. **Read-only by default.**
   Do not modify repository files during investigation. The only two exceptions are:
   - a minimal throwaway script (outside the repo, or removed after running) to execute a `blast-radius` proof, and
   - rendering an optional `ketchup` walkthrough video outside the repo.
4. **Null results are findings.**
   If a grep, git query, or tracker search returns nothing, report that fact explicitly. Never fabricate callers, APIs, links, numbers, or uncaptured screens.
5. **Scope and privacy.**
   Never read another project's transcripts without being asked. Strip private context before producing any output meant for public channels.
6. **Verify live state before reporting.**
   Confirm PRs, branches, CI runs, tickets, and agent states against live `git`/`gh` output rather than trusting stale transcripts or prior messages.

## Native Antigravity Tooling & Fan-Out

Use native tools directly and keep raw corpus reading out of the main thread:

| Task | Tool / Agent | Notes |
| --- | --- | --- |
| Local file reads & targeted searches | `read_file`, `run_command` (`rg`) | Direct for narrow 1–3 file questions |
| History & tracker queries | `run_command` (`git`, `gh`) | `git log -S`, `git log -L`, `git blame -w -C -C`, `gh pr view` |
| Wide codebase or transcript traces | `invoke_subagent` (`TypeName: "research"`) | Read-only offline; always state `"do not edit files"` in the brief |
| External/MCP/issue-tracker sweeps | `invoke_subagent` (`TypeName: "harness-research"` or `"self"`) | Preserves web, `gh`, and MCP access; skip unavailable MCPs and say so |
| Multi-slice transcript or surface fan-out | `run_workflow` or parallel `invoke_subagent` | Use fast tier (e.g. `Model="Gemini Helium (High)"`) for transcript slices |
| Transcript inspection | `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` | Read `transcript_full.jsonl` only for lines containing `truncated_fields` |

Subagents spawned for read-only archaeology must never compile, type-check, lint, or execute full test suites.

## Quick Command Patterns

```bash
# Symbol / line history (`why`)
git log -S "<symbol>" -p
git log -L <start>,<end>:<path>
git blame -w -C -C <path>

# PR / issue archaeology (`why`, `recall`, `blast-radius`)
gh api repos/:owner/:repo/commits/<sha>/pulls
gh pr view <number> --comments
gh pr diff <number>

# Recent transcripts ordered by real mtime (`recall`)
ls -t ~/.gemini/antigravity-cli/brain/
```

## Output Contracts at a Glance

Open the matching reference file for full instructions and formatting details:

- **`how`** ([how-and-why.md](./references/how-and-why.md)): senior-engineer architectural explanation covering entry points, ownership boundaries, state/data flow, sharp edges, and `file:line` citations.
- **`why`** ([how-and-why.md](./references/how-and-why.md)): direct rationale, timeline of introducing and subsequent commits/PRs, author quotes, labeled *inferences*, and open gaps.
- **`recall`** ([recall-and-ketchup.md](./references/recall-and-ketchup.md)): capsule (≤5 bullets), tagged threads (`[merged #N]`, `[open PR #N]`, `[in flight <branch>]`, `[verified, uncommitted]`, `[reverted #N]`, `[planned, not started]`), recurring problems (≤5), and one concrete next move.
- **`blast-radius`** ([blast-radius.md](./references/blast-radius.md)): what changed, the single safety fact with its proof-ladder tier (`1` assertion → `2` citation → `3` walkthrough → `4` executed proof → `5` live repro) or `unproven`, risks, cleared items, and cheapest pre-merge test.
- **`ketchup`** ([recall-and-ketchup.md](./references/recall-and-ketchup.md)): plain-language opening naming what waits on the user, `<100`-word visual-first summary of what happened, and decidable action items (~30 words each). Includes an optional silent subtitled video walkthrough recipe.

## Pre-Reply Checklist

- [ ] Read the matching `./references/*.md` file for the active mode.
- [ ] Every factual claim cites real evidence (`file:line`, SHA, PR/issue #, or `<conversation-id>`), or is marked as an *inference* / `unknown`.
- [ ] `recall` threads each carry exactly one valid status tag, and live `git`/`gh` state was checked.
- [ ] `blast-radius` reports the proof-ladder tier reached (1–5) and pastes actual script output (or marks the safety fact `unproven`).
- [ ] `ketchup` stays strictly read-only, uses plain jargon-free prose, and omits filler or agent-owned action items.
