# Session Lifecycle, Autonomous Runs & Worktree Cleanup

## 1. Autonomous Run

Drive to a checkable exit predicate without stopping.

1. **State the checkable predicate first** (tests green, repro fixed, N PRs merged, pixel-diff zero).
2. **Pick a wake mechanism** via `schedule` (one-shot `DurationSeconds` or recurring `CronExpression`). Event-driven waits (CI, merge, ref advance) get a watcher subagent plus a long heartbeat fallback.
3. **Iterate minimally:** smallest evidence-backed change → verify against predicate → commit if advanced, revert if not. Enforce `VERIFY-AT-END` for parallel worktrees.
4. **Own mid-run discoveries** (broken helpers, related bugs, flaky checks, tooling drift) in separate PRs; return to the main predicate after each side fix. Surface only irreversible actions, true product/preference calls, or genuine dead ends.
5. **Checkpoint every iteration** (what changed, whether predicate moved) in a decision log.
6. **Stop when predicate is met** — plateaus mean pivot, never relax the predicate.

**Report:** exit predicate, iterations run, landed vs discarded, final predicate state.

---

## 2. Autopilot-Full & Autopilot-Stack

For running multiple independent PRs concurrently with isolated owner subagents and independent verification.

- **One owner per PR off trunk** (default; never stacked in `autopilot-full`). Each owner uses `Workspace: "branch"`/`"share"` to build, open the PR early, run `code-design-standards`, rebase onto trunk for code-ready head, self-prove on the real artifact, babysit to green, and record every pushed SHA + subagent conversation ID + stuck-after runtime in a persistent decision trail (force-push only with `--force-with-lease` pinned to last pushed SHA).
- **Swarm-verify once at code-ready head** (via `/swarm` or parallel independent verifier subagents that did not write the code). Rebase/conflict/minor fix gets a single verifier at the new head; wording-only gets none. Only real user-hit bugs, failed gates, or wrong shipped docs block — pre-existing base issues go to follow-ups.
- **No blind merges.** Green CI alone never authorizes merging. Before merging, fetch trunk: rebase + re-wait CI only if conflict, overlapping file, or changed CI check selection; lockfile conflict needs no rebase if frozen install passes and changed packages resolve identically; if trunk touched callers/deps, run patch checks on the merge result. Hold and report if trunk would force a third rebase.
- **Gate loosening requires countersign.** Never leave a disabled/soft-failed check; any raised budget/allowlist needs verifier proof + fresh countersign. Never bypass forge-enforced approvals.
- **Hourly audit cron** (`schedule` `CronExpression: "0 * * * *"`): inspect every active owner/leaf by side effects (commits/trail rows, not status text). Replace agents that error, stall past stuck-after runtime, or fail to push/log by first tick.
- **Stand down immediately on stop** (propagate zero-writes order to all owners).
- **Autopilot-Stack variant:** Same flow, except **stop at verified (do not merge)** and hand PRs to the operator. Stack a PR only when it builds on another PR; each rebases onto its parent PR branch, and `git patch-id` preserves verdicts across restacks.

---

## 3. Pause Safely

Explicit pause only — never pause on "keep going" / "don't stop".

1. Stop at a safe atomic boundary; start nothing new and cancel nested subagents.
2. Take no irreversible action (no new PR or push unless already in flight).
3. Commit uncommitted edits as one `wip:` commit on the current branch (note in body if tree is broken).
4. Write a cold-start resume note off-context at `<appDataDir>/brain/<conversation-id>/scratch/<slug>-resume.md`: intent, current progress & verified items, state, exact next steps, key files, gotchas. Point to any existing decision trail instead of duplicating it.

**Report:** loop position, disk paths (no diff dumps), commits made + tree cleanliness, first action on resume.

---

## 4. Session Pickup

Resume from an existing trail without redoing completed work.

1. **Locate and read the trail.** Inspect the target conversation transcript at `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` (`transcript_full.jsonl` only for truncated lines), or the specified branch/resume note. Never glob across unrelated brain dirs. Parse long transcripts inside a subagent.
2. **Reconstruct state:** branch, worktree, landed commits (`git log`/`git diff` vs base), open todos, decisions made. Treat the prior trail as authoritative input.
3. **Diff done vs pending.** Name the resume point; do not re-run completed repros or redo landed steps.
4. **Route remaining work** to the matching playbook (continue, ship, ratify/override, or postmortem).
5. **Verify inherited claims** against the original goal on the real artifact — prior self-reports are not proof.

**Report:** where prior stopped, inherited vs redone, resume point, outcome.

---

## 5. Worktree & Simulator Cleanup

This workflow deletes user state with no code review — treat every gate below as mandatory.

1. **Snapshot & audit.** Record `df -h /`, then run asynchronously:
   ```bash
   scripts/worktree-audit.sh [-b origin/<pr-base-branch>] [repo-path]
   ```
   (From the skill root.) Always pass `-b` when PRs target a branch other than `origin/HEAD`. The script reads `git worktree list` directly and classifies each worktree by size, age, merge state, dirty state (`clean`, `wip:N`, `scratch:N`), remote/PR state, and newest Antigravity transcript reference (`verify-recent-chat`, `safe`, `hold-wip`, `hold-open-pr`, `review`).
2. **Cross-check active/pinned chats.** The bucket is advice, not permission — pinned/active chats win over `safe`.
3. **Verify `verify-recent-chat` rows.** Fan subagents out to inspect the matching transcripts at `~/.gemini/antigravity-cli/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` and report whether the chat is active and which worktrees it touches (including nested subagent arena/repro worktrees).
4. **Pause on irreversible loss:**
   - `wip:N` (tracked uncommitted edits): show diff and get confirmation before removing.
   - `scratch:N` (untracked throwaway): safe to drop, but list filenames.
   - Clean + merged + not-in-use proceeds. `wip` and in-use pause.
5. **Prune confirmed set:** `git worktree remove --force <path>` (if ignored build artifacts survive, `rm -rf <path>`), then `git worktree prune`. Branch refs survive. Re-run `df -h /` and `git worktree list`.
6. **Simulators & caches (as needed):**
   - `xcrun simctl --set testing delete all` (XCTestDevices clones)
   - `xcrun simctl delete unavailable`
   - `xcrun simctl runtime list` → `xcrun simctl runtime delete <id>` for old runtimes
   - Xcode `DerivedData`, `iOS DeviceSupport`, and unused package caches (pnpm/uv/brew/yarn) — skip anything the user asked to keep.

**Report:** `df -h /` before/after + reclaimed space, pruned worktrees, and one-line holdback reason per kept worktree.
