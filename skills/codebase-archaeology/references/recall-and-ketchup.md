# `recall` & `ketchup`

Use `recall` to rebuild recent working context across prior chats, shared trackers, and live state. Use `ketchup` (and its optional video recipe) to catch the user up on what changed *in this chat* since their last message and every decision waiting on them.

---

## Mode: `recall`

Rebuild working context before starting or resuming work, returning a tight capsule of where things stand and what to do next.

### Two Records to Check

1. **Your chat history:** `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (compact). Inspect `transcript_full.jsonl` only for lines containing `truncated_fields`.
2. **The shared record:** source control (`git`), PRs/issues (`gh`), docs, chat/issue channels, and error tracking. Features with long bug tails keep most of their story here — never rely on transcripts alone.

### Workflow

1. **Classify and skip redundant mining.**
   - Resuming a single known conversation or authoring a new skill from habits are separate tasks.
   - If the user already gave a full state capsule (paths, branch, change), use it and skip mining.
2. **Lock the scope before searching.**
   - Pin the time window (`recent` defaults to the last **7 days**), the topic (if named), and the workspace (default: active workspace — **never** read another project's transcripts unasked).
   - State the scope back. Never silently turn "all" into "recent N".
3. **Fan out across chat history.**
   - For 1–2 candidate chats, inspect directly.
   - For wider history, spawn parallel read-only subagents (`invoke_subagent` with `TypeName: "research"`, fast tier such as `Model="Gemini Helium (High)"`, or `run_workflow`) each taking a slice of the corpus. Instruct every subagent:
     - Do not edit files.
     - Order candidates by real modification time (`ls -t`), never by UUID name.
     - Grep the topic first, then read only matching chats and their relevant line regions.
     - Skip the current conversation ID and obvious noise (subagent, eval, and test chats).
     - Return one structured block per matching chat: **topic**, **user's goal**, **decisions**, **open threads**, **struggles/corrections**, and **artifacts** (PRs, tickets, branches), citing `<conversation-id>`.
   - Keep raw transcripts inside subagents; only distilled blocks return to the main thread.
4. **Sweep the shared record (default whenever the topic names a feature, file, subsystem, area, or bug).**
   - "My work on X" does not exempt this step.
   - Spawn one read-only investigator subagent per source (`invoke_subagent` with `TypeName: "harness-research"` or `"self"` to keep MCP/`gh` access) in parallel with chat mining.
   - Ask each: *"What is the current state, what has been tried and didn't hold, and what are users still reporting?"*
   - Null results are findings. Skip unavailable MCPs and state that you skipped them.
   - Skip this step only for pure activity recall with no named target (e.g., "what did I do this week").
5. **Verify against live state.**
   - Check every surfaced PR, branch, and ticket using `git` and `gh`.
   - When a finding hinges on exact tool calls, files read, or errors hit, read `transcript_full.jsonl` for the truncated lines — not just `transcript.jsonl`.
6. **Write the brief to the output contract below.**

### Output Contract

Group by thread and stay strictly on the named topic (omit adjacent tickets unless they block this one). If capsule + threads exceed one screen, trim detail before cutting threads. Cite chat findings by `<conversation-id>` and shared-record findings by source (PR #, ticket ID, permalink, error issue). Sanitize private context before any public output.

- **Capsule:** at most 5 bullets — what this work is and where it stands overall.
- **Threads:** one line each, prefixed with **exact** status tag:
  - `[merged #N]`
  - `[open PR #N]`
  - `[in flight <branch>]`
  - `[verified, uncommitted]`
  - `[reverted #N]`
  - `[planned, not started]`
- **Problems:** at most 5 recurring issues, including user-reported symptoms and fixes that shipped then reverted, so the next attempt starts where the last failed.
- **Next move:** the single most useful concrete next action.

---

## Mode: `ketchup`

Catch the user up on what changed **in this chat since the last message the user wrote** (notifications and subagent messages do not reset the window), plus every call waiting on them so they can decide from the reply alone. Assume the user remembers their last message and nothing after it.

### Voice & Read-Only Rules

- **Plain human voice:** short sentences, plain words, no jargon — say *"the tests pass"*, not *"CI is green"*. Describe what changed for the user, not how you did it. Omit hashes, file paths, commands, build numbers, and test counts unless needed to act. Name PRs, branches, and agents clearly (no invented labels). Give needed context or omit the fact.
- **Read-only:** use only state you already have. Do not change code, start apps/jobs, or post anything. Gather your work since that message, subagent reports, and current PR/CI/agent state. Verify every number against its source; call out corrections explicitly.
- **Action items:** only calls/steps the *user* owns (product choices, approvals, irreversible actions, missing access), including older still-waiting items. Work you can still do yourself is not an action item. Never invent calls to fill space. An unrequested non-essential step gets one line and no visual only if it is irreversible and waiting on the user.
- For each call, gather: link, user-visible change, evidence behind your pick, risk, and your pick. Write `unknown` for missing facts needed to decide; omit links you lack.

### Output Structure & Word Budget

- **Opening (1 sentence):** name what waits on the user, or state that nothing does. If nothing happened and nothing waits, say so and stop.
- **What happened (<100 words, excluding visuals):**
  1. Pictures first: inline screenshots/videos produced by the work, then any connecting diagram.
  2. One plain-spoken bullet per requested item: outcome and state (`done`, `still running`, `failed`, or `not checked`), e.g. *"Search was slow from a missing index"*. Mention bugs found and fixed along the way. Never mark something `done` if it still waits on the user. Omit facts that belong in action items.
  3. At most 3 short lines below if context changes what the user knows or must do.
  4. One line naming any remaining work you can do yourself.
- **Action items (~30 words each; never cut or compress items to hit a total count):**
  - *Single-item call:* one bullet — the call, your pick (put first/irreversible steps in it), what changes for users, evidence, risk (even if low, e.g. *"Low risk: only the colors change."*), naming the item/link once.
  - *Shared call over multiple items:* write call and pick once, then one bullet per item, riskiest first (link/name, change, evidence, risk). Name an item's pick only where it differs. State cost of waiting only when worse than delay (deadline, data loss).
  - *Choice between options:* list every weighed option with what it gives the user, what it costs, and current state (if any). Costs serve as risk; add no separate risk line. When screenshots show options, put each option's gain/cost beneath its screenshot.

### Visual Rules

- A visual is a screenshot, video, Mermaid diagram, chart, or generated image — **not** a Markdown table.
- Draw only when clearer than prose: system flow, PR stack with states, before/after fix, side-by-side options. Never draw status lists, action-item lists, or disconnected boxes. Never repeat the same fact across text and visuals.
- Keep diagrams readable at a glance: **max 6 boxes, max 8 words each**, plain-word labels.
- Embed screenshots/videos inline for visible changes; if none exists, mark the line `"No screenshot yet,"` and describe what changed on screen. Never invent numbers, draw uncaptured screens, or link missing artifacts.

---

## Optional: `ketchup` Video Walkthrough Recipe

Use only when the user asks for a short video catch-up. Follow `ketchup`'s exact window (since the user's last message before the request) and reply shell: opening sentence, embedded video, one line of agent-owned remaining work, and text action items (matching option names used in the video). Writing and rendering the video **outside the repo** is the sole exception to read-only. If rendering fails, report it in one line and return only the action items.

### Slides

- Build from real screenshots, recordings, diffs, and data — never chat prose.
- Plan privately (do not print in reply): one takeaway sentence the user should leave with, plus one line per slide. Drop slides that add no new knowledge.
- **Max 10 slides**, fewer is better. One point per slide. Evolve a single consistent visual across slides with stable color/shape meanings; highlight changes with arrows, highlights, and motion.
- Never use bullet lists, status lists, tables, or disconnected boxes. Minimal labels placed on the objects they name; never caption pictures or duplicate facts across slides or reply text.
- Show outcome and state (`done`, `still running`, `failed`, or `not checked`), bugs found/fixed, and `"No screenshot yet"` when a visible change lacks one. Never show something done if it waits on the user. Never invent numbers or draw uncaptured screens.

### Subtitles

- One short line (~10 words) per slide stating what the picture *means* (not reading labels aloud).
- Place in a dedicated uniform-height strip strictly **below** the slide (empty except for the subtitle — never overlapping content), readable at chat size.

### Render & QA

- Render one silent landscape video (e.g. `.mp4`) with motion transitions between slides and burned-in subtitles visible for each slide's full hold. Render frames from the slides directly (never by screen-recording).
- **Hold time (excluding transitions):** at least **1 second per 3 words added** by the slide (subtitle plus any newly added or changed label; slide 1 counts all words; text inside screenshots does not count).
- **Verify before embedding:**
  1. Inspect one frame per slide at chat size — confirm subtitles are readable and overlap nothing.
  2. Measure each slide's actual hold by matching video frames to the slide image (not a still-frame detector, which counts fade tails).
  3. Check words-added against measured hold. Fix, re-render, and re-verify any slide that fails.
