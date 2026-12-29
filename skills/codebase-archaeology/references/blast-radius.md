# `blast-radius`

Find what a change breaks **somewhere else** before it ships — beyond the diff. Companion to `how` (what it does) and `why` (why it is shaped that way).

Listing grep callers is trivial and is **not** the job. The job is uncovering the breakage grep will not show you, and **proving** the one or two facts the change's safety depends on by running real code.

---

## Proof Ladder ("How Sure Are You?")

A convincing-sounding writeup proves nothing. Push each safety-critical fact as far down this ladder as is cheap, and explicitly report which step you reached:

1. **Assertion:** you said so. *(Worthless on its own.)*
2. **Citation:** you pointed at the real `file:line` or pinned library source.
3. **Walkthrough:** you traced the failure step-by-step and showed the bad case cannot reach.
4. **Executed proof:** a small script or test imports the real code/library the app ships, calls the exact function at risk, and fails loudly if wrong.
5. **Live repro:** reproduced in the running app.

Aim for **step 4** whenever feasible — usually one short standalone script exercising the exact shipped library and function.

---

## Workflow

1. **Read the change completely.**
   Inspect the diff (`git diff`, `gh pr diff`), PR commits, added/changed/deleted symbols, and what the code now does differently — including implicit behavior changes the diff does not spell out.
2. **Find the one safety fact.**
   Most risky-looking changes are safe because of a single invariant (e.g., *"this call only drops already-dead cache entries and does nothing else"*). Find that fact. If it holds, most speculative cases clear together. Concentrate effort here instead of padding a list of maybes.
3. **Look where grep stops.**
   Check every indirect surface the change touches:
   - **Pinned dependency source & local patches:** verify the exact installed version in lockfiles/vendor caches and read the library's own source.
   - **Execution timing & lifecycle:** microtasks, async ordering, unmount/teardown, retries, concurrency, framework reactivity semantics.
   - **Non-symbol contracts:** API JSON payloads, wire formats, DB columns/schemas/migrations, config keys/env vars, feature flags, another language or service reading the same bytes.
   - **Multi-hop effects:** code three or more hops downstream.
   - For wide surfaces, fan out parallel read-only `research` subagents (one per disjoint surface: API/wire consumers, DB/migration consumers, config/feature-flag consumers, pinned dependency source).
4. **Judge each risk honestly.**
   Assign a real likelihood and real impact. Keep confirmed risks separate from checked-and-cleared items. Cite real `file:line`; a search that returns nothing is still a finding. Never fabricate a caller or API.
5. **Prove the safety fact with executable code.**
   Write and run a minimal throwaway script (outside the repo, or removed after running) that executes the real code/library at risk. Capture the exact output and exit status. If you cannot run it, mark the safety fact **unproven** and explain what blocked execution.
6. **Cross-check high-risk or wide changes.**
   When a change is large, subtle, or high-impact, run the same blast-radius brief across multiple independent read-only subagents (`invoke_subagent` or `run_workflow`) and merge the findings — independent passes catch different real bugs.

---

## Output Contract

Strip private context before sharing publicly. Cite real code and exact outputs only.

- **What it does:** concise summary of the change, including non-obvious behavior.
- **The one fact it's safe because of:** state the invariant, report the proof-ladder step reached (1–5), and paste the proof output — or explicitly mark **`unproven`**.
- **Risks:** for each confirmed risk — how it breaks, `file:line`, likelihood and severity, how to check, and executed proof output for the ones that matter.
- **Cleared:** what you checked and why it is safe (including null searches).
- **Before you merge:** the cheapest test or repro that catches the real bug, including the script you ran.
