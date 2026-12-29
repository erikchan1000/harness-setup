# Clarity and writing modes

Four modes for sharpening prompts, framing problems with exact terminology, writing crisp technical docs, and pruning agent-facing prose.

---

## sharpen

Make a task deeper, not bigger, then rewrite the prompt.

Before rewriting the prompt, answer four questions explicitly:

1. **Expert gap.** What would a top professional in this field do here that the user is not asking for?
2. **Rawest material.** What primary source would they start from instead of what has already been digested?
3. **Methods and tools.** Which specific methods and tools would they use?
4. **External oracle.** What, other than you or the user, would prove the result is right?

Then rewrite the user's prompt to ask for exactly that.

- Instruct the agent in the rewritten prompt to prototype any choice an experiment can settle and recommend an option based on what it observed.
- Leave product or preference choices that no experiment can settle for the user to make.

---

## reframe

Teach the expert words for what the user is building, borrow words from neighboring fields that solved the same shape of problem, then rewrite their description with those terms.

Start from the user's own files, code, and description via `read_file` — never from a summary.

If the description could name more than one problem:

1. First list the 2 or 3 problems it could be.
2. Give the one term that names each problem and the observable sign that separates it from the others.
3. Teach the words for the most likely one and state why you picked it.

Then produce four sections:

1. **8 to 12 core terms**, ranked by how much each would change what gets built. For each term, give:
   - The word and its meaning in one plain sentence.
   - The exact part of the user's description it names.
   - One real project, paper, or system that uses it that way, with a verified link.
   - What it lets the user ask an agent for.
2. **2 or 3 neighboring fields** that solved the same shape of problem under other names. For each, state what carries over, where the analogy breaks, and which terms come back.
3. **Unmentioned concerns.** Name what the user did not mention but should care about.
4. **Rewritten description.** Rewrite their original description using the new words.

Verification rule: use `search_web` or open every link to confirm it actually uses the term that way. Cut any citation you cannot confirm. Zero padding.

---

## technical-writing

Write so a tired engineer understands on the first read.

### Core rules

- Cut every word that does no work.
- Use the short, everyday word: "use", not "utilize".
- When a rule makes a sentence worse, fix the sentence another way or leave it alone.
- Write the real symbol, file, flag, or command name, not a synonym or a description of it.
- Do not invent jargon. Use words a developer would say out loud. Define a named pattern the first time it appears.
- Strip AI vocabulary, filler, hedging, and formatting tells.

### Vary the rhythm

- Mix sentence lengths. Split a sentence that carries two thoughts. Keep a long sentence that carries one.
- Have a point of view in explanation. Keep reference dry.
- Be specific: not "schema changes can cause issues", but "a column rename fails the build".

### Pick the mode first (Diátaxis)

One document, one mode. Do not mix modes; split and link instead.

- **Tutorial (learning by doing).** State what the learner will build. Every step produces a visible result, and say what they should see. Keep explanation to one clause and a link.
- **How-to (steps to a goal).** Solve the reader's problem. Assume competence. Action only. Allow forks. Name the guide by the task.
- **Reference (facts for lookup).** Only describe. Be dry, complete, and certain. Mirror the structure of the thing described.
- **Explanation (understanding and why).** One bounded topic. Give context: design decisions, history, constraints, alternatives. Opinion belongs here and nowhere else.

### Write sentences to the reader (Google developer style)

- Address the reader as "you", in the present tense.
- Name who does what. Use passive voice only when the actor is unknown or beside the point.
- Write instructions as commands. Put the condition before the instruction and the common case first.
- Skip buzzwords, figurative language, "please", and never write "simply", "easy", or "quickly" in a procedure.
- Do not pre-announce, and do not start consecutive sentences with the same phrase.
- Link with words that tell the reader where the link goes.
- Headings carry the point, in sentence case. One h1 per page, no skipped levels.
- Use numbered lists for sequences and bullets for everything else. Introduce every list with a complete sentence. Keep items parallel.
- Put code in code font and UI elements in **bold**. Use serial commas. Drop "etc.".

### Make statements load one at a time (STE rules)

- One instruction per sentence. One thought per sentence everywhere else.
- Split instructions longer than about 20 words and other sentences longer than about 25 words.
- Put the warning or condition before the step it guards.
- Keep "the" and "a".
- Give each word one meaning, and pick one word per action.
- Write procedures as direct commands, never as narration or passive voice.
- Avoid "-ing" words where you can.

### Leave no sentence open to two readings (Global English)

- Place "only" and "not" directly next to the word they modify.
- Break up long noun strings.
- Make every "it", "they", and "this" point to one obvious noun. Never use "this" or "which" to point at a whole clause.
- Do not drop verbs or structural small words such as "that".
- Repeat the article in a series when it prevents a misread. Clarify which parts "and" or "or" joins.
- Use periods, not semicolons or em dashes. No slashes, and no "(s)". Make text in parentheses a full grammatical unit.
- Call each thing by one name everywhere.
- Skip idioms, colloquialisms, Latin abbreviations, and metaphors.

### Document-type specifics

- **PR descriptions and commit messages.** Apply every layer above except Diátaxis. Keep a PR body readable in under a minute. Link swarm logs, SHA lists, and metric tables instead of pasting them.
- **Product UI strings.** Not documentation; follow product copy guidelines instead.
- **Code and verifiable facts.** Indent code snippets with tabs. Use real paths. Ensure every count or directory tree claim matches the commit that lands it, and include the command that regenerates it.

---

## no-prose

Audit unstructured agent-facing prose, replace enforceable rules with executable checks (code, types, lints, tests), and prune surviving text by blinded ablation.

Scope defaults to the repository root, or to the directories and files the caller names.

### 1. Inventory and classify

List every unstructured agent-facing file in scope (`AGENTS.md`, `CLAUDE.md`, `.agents/rules/**`, `.agents/skills/**`, architecture or spec docs).

- For multi-file audits, record each file's byte size and total bytes before and after edits.
- Classify every individual claim (not just whole files) into one of three buckets:
  1. Restates code or types.
  2. Mechanically enforceable.
  3. Irreducible judgment call.

### 2. Enforce first and delete dead prose

Encode lessons in structure before ablating any prose (see `poteto-workflows` `references/principles.md` if installed).

1. Delete claims that restate code, types, package scripts, or rules an existing linter or compiler already enforces.
2. Convert remaining mechanically enforceable claims in scope into types, typed APIs, lint rules whose error messages name the replacement, or tests. Verify each new check fails on a real violation, then delete the replaced prose completely. Never leave duplicate prose beside the check.
3. Never delete an operational, runtime, or security rule based on a speculative sketch for code you did not inspect or edit. Keep operational, risk, and policy guardrails until real enforcing code exists and passes verification.
4. Shrink always-on root files (`AGENTS.md`, `CLAUDE.md`) to concise survivors that checks cannot catch. Move task-specific judgment calls into on-demand skills or path-scoped rules.

**Early stop.** If zero prose survives Step 2, or if reviewing a single short file whose only survivors are concise unencodable operational or policy guardrails, stop here and reply concisely with no ablation section or byte-count ceremony. If the caller only asked for an audit and you pruned multiple docs, close with a brief pointer to Step 3 for the surviving prose instead of padding with an unrun plan.

### 3. Run a blinded ablation eval on surviving prose

Follow the eval hygiene in `poteto-workflows` (`references/hillclimb-and-eval.md`) whenever surviving prose remains to justify.

1. Pick 1 or 2 representative real tasks from the repository, each with an objective rubric and automated stress or probe tests.
2. Pre-register the prune rule before running any arm. Example: drop the larger text set unless its median beats the smaller set by at least 2 points with no probe regressions.
3. Run 3 fresh isolated replicates per condition on clean commits that differ only in the text under test:
   - **Condition A:** full current instructions and skills.
   - **Condition B:** domain-only instructions.
   - **Condition C:** minimal root instructions only (zero skills, zero extra docs).
4. Audit every run's raw transcript (`~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl`, using `transcript_full.jsonl` for truncated lines) for actual file opens and leaks. Distinguish files actually opened from files merely present in the system prompt. Flag any cross-condition read of git history, sibling branches, or other runs.
5. Grade blinded diffs and built artifacts only. Strip branch names, commit SHAs, and agent notes before grading. Score with automated probe tests plus a separate judge model from another vendor (allowed workspace slugs only), counterbalancing order for pairwise comparisons.

### 4. Report, prune by the rule, and encode failures

1. Report the scorecard across Conditions A, B, and C with medians, replicate spreads, probe pass rates, and byte sizes before and after.
2. List every doc and skill that was never opened, every leak or blinding defect found in transcripts or artifacts, and every case where extra text helped or hurt.
3. Delete every doc, rule, or skill that fails the pre-registered prune rule. Never rationalize keeping prose that missed the bar.
4. Convert every recurring failure mode seen across replicates into a test, type, or lint instead of adding new prose.
