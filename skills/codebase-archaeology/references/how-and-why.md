# `how` & `why`

Use `how` to explain current mechanics and ownership from live code. Use `why` to explain intent, tradeoffs, and history from the written record.

---

## Mode: `how`

Answer **"how does X work?"**, code walkthroughs before editing, and placement / ownership / layering questions (**"where should this live?"**, **"which package owns this?"**, **"is this the right layer?"**).

### Workflow

1. **Resolve scope.** If the scope is ambiguous, state your interpretation upfront and start exploring so the user can redirect without blocking.
2. **Trace read-only.**
   - **Small / local target (1–3 files):** inspect directly with `read_file` and `run_command` (`rg`).
   - **Subsystem or architectural trace:** spawn one read-only subagent via `invoke_subagent` with `TypeName: "research"` (explicitly state `"do not edit files"` in the brief). Switch to `"harness-research"` only when web or MCP access is required.
   - **Multiple independent subsystems:** fan out one read-only `research` subagent per disjoint subsystem in parallel.
3. **Use the senior-engineer brief.** Pass the user's question plus:

   > You are writing an architectural explanation for a senior engineer. Explore the codebase and write an explanation that a senior engineer unfamiliar with this area could read and walk away with a solid mental model. They should understand the architecture well enough to start working in it confidently. You have read-only access to the codebase — do not edit files.

4. **Present faithfully.** Deliver the subagent's explanation with only light edits for clarity or conversation context. Do not substantially rewrite it unless synthesizing multiple parallel traces.

### What a Strong `how` Answer Covers

- **Mental model & entry points:** what triggers execution and the end-to-end runtime flow.
- **Ownership & boundaries:** which package, module, or layer owns each responsibility — and where new code belongs.
- **State & data flow:** key types, transformations, persistence, and side effects.
- **Non-obvious invariants & sharp edges:** timing, ordering, caching, error paths, or coupling to watch before changing it.
- **Exact citations:** real `file:line` references for every claim.

---

## Mode: `why`

Answer **"why does X work this way?"**, **"why did we pick Y?"**, design rationale, regressions, postmortems, and data-backed thresholds.

### Core Rule

**Answer from the record, not the code.** Code shows *what* runs today; commits, PR discussions, issues, ADRs, and postmortems show *why* it was chosen. Trace both the **introducing** change and **every later change** that altered the behavior or threshold.

### Workflow

1. **Start with git history.** Use `run_command` to trace the symbol, line range, or file:

   ```bash
   git log -S "<symbol>" -p
   git log -L <start>,<end>:<path>
   git blame -w -C -C <path>
   git log --oneline --follow -- <path>
   ```

2. **Pull PR and issue discussions.** Map key SHAs to PRs and read review threads:

   ```bash
   gh api repos/:owner/:repo/commits/<sha>/pulls
   gh pr view <number> --comments
   gh pr list --search "<term>" --state all --limit 20
   gh issue list --search "<term>" --state all --limit 20
   ```

3. **Widen the trail if history is thin.** Search ADRs, RFCs, design docs, postmortems, changelogs, benchmark notes, and nearby code comments (`rg`). When history spans external trackers, docs, or MCP sources, fan out parallel read-only `harness-research` or `"self"` subagents (one per source) and ask each for decisions, tradeoffs, and follow-up changes.
4. **Verify against the current tree.** Confirm whether historical rationale still matches the live implementation (`read_file`), flagging drift where code moved past its original design note.

### Output Contract

- **Direct answer:** concise cited read on why it works this way and the tradeoffs weighed.
- **Timeline of decisions:** introducing commit/PR plus each subsequent change that shifted behavior or thresholds, citing exact SHAs, PR/issue numbers, and author wording.
- **Inferences:** any deduction not directly written by authors must be explicitly labeled as an *inference*.
- **Open gaps:** explicitly state what the record does not answer (missing PR context, unrecorded threshold source, deleted thread).
