# Interrogate Mode

Adversarial multi-angle stress testing of a diff, PR, module, or design/plan. Independent adversaries actively try to **break** the target. **Only findings proven by an executable run survive.** Report verified findings; **do not apply fixes**.

## Frame

1. **Resolve scope:**
   - Use the exact files, commit range, PR, or design document the user names.
   - Otherwise default to the current branch diff from its merge base with the base branch through the working tree (`git merge-base <base> HEAD` + uncommitted changes).
2. **Restate intent in your own words:**
   - Synthesize what the change or design is trying to accomplish from the user's request, commit messages, PR description, and referenced specs.
   - If the intent is ambiguous or contradictory, **ask the user before fanning out** — adversaries cannot prove a failure against an undefined contract.
3. **Prepare isolated worktrees:**
   - Create one isolated worktree per adversary (`Workspace: "branch"` or `"share"`).
   - Copy uncommitted working-tree changes into each isolated worktree so every adversary tests the exact same state.

## Default Adversary Panel

Fan out in parallel using approved slugs (default 3): `gemini-4-neon-xhigh`, `claude-opus-5-5-high`, `claude-sonnet-5-5-high` (or substitute `inherit` / `Gemini Helium (High)` for fast targeted probes). Spawn with `invoke_subagent` (`TypeName: "self"`, `Workspace: "branch"` or `"share"`) or `run_workflow` `parallel(...)`.

- Keep at least 2 adversaries from distinct vendor families when possible.
- Assign distinct primary attack angles across adversaries when the scope is broad, while still inviting each adversary to chase any real bug it spots.
- If a slug is rejected, swap to the nearest approved slug in the same vendor family and record the substitution.

## Adversarial Attack-Vector Checklist

Pass relevant vectors to every adversary to probe systematically (skip vectors clearly irrelevant to the scope):

1. **Boundaries & invalid inputs:** `null`, `undefined`, empty strings/collections, zero/negative numbers, max bounds, Unicode/encoding edge cases, malformed payloads at system boundaries.
2. **Silent fallbacks & error swallowing:** `??` / `||` defaults hiding missing required values, `catch` blocks returning benign defaults, `default:` branches swallowing new enum variants, partial-failure paths that report success.
3. **State & invariant violations:** illegal state transitions, stale caches, desynced derived booleans, partial mutations leaving corrupt state after an exception, missing exhaustive checks.
4. **Concurrency, ordering & idempotency:** race conditions, duplicate delivery/retries, out-of-order events, non-idempotent mutations, shared mutable state across concurrent workers, missing lock/CAS invariants.
5. **Contract, auth & schema mismatches:** caller/callee signature drift, missing permission/tenant checks (wrong relation returning unexpected status), nullability mismatches across API/DB/wire layers, broken migration compatibility.
6. **Resource, scale & lifecycle traps:** unbounded growth/loops, leaked handles/timers/listeners, N+1 queries, off-by-one pagination, cleanup skipped on error/cancel paths.
7. **Plan/design probes (when target is a spec or ADR):** write a minimal throwaway prototype, state-transition trace script, or query probe against the current tree to disprove key assumptions or verify an edge case.

## Adversary Brief (Embed Verbatim)

Give every adversary the **scope**, the **intent restatement**, and this brief:

> Break this change. Prove each finding with a real run against the actual code — a targeted repro script or lightweight command output showing the wrong behavior. For a design or plan, run a minimal prototype or probe against the current tree. Keep all repro scripts inside your own isolated worktree.
>
> **VERIFY-AT-END (24 GB Mac):** Do NOT run heavy compilers, typecheckers, linters, builds, containers, or full test suites concurrently. Use lightweight targeted repros/probes only; leave full verification to the orchestrator after all adversaries finish.
>
> Report each finding with:
> - **Title** (one line)
> - **Attack vector** (from the checklist)
> - **Exact command** (reproducible from repo root / worktree)
> - **Actual output** (verbatim key lines)
> - **Expected output** (what the stated intent requires)
>
> Omit anything you did not run. That excludes style, naming, formatting, structural preferences, and hypothetical risks that require a future change to matter. "No findings" is a valid result.

## Stop Conditions

Stop fanning out or probing when **all** of the following hold:

- Every scoped attack vector relevant to the change has been probed at least once.
- Every candidate finding either has a clean, minimal repro command + output or has been disproven and dropped.
- Follow-up depth is capped: if an adversary hits a dead end after **2 focused repro attempts** on the same hypothesis (or requires an external credential/live service it cannot safely run), record it as unverified/out-of-scope and move on rather than looping.
- Never manufacture weak findings to avoid returning "no findings".

## Serial Replay Verification (`concurrency = 1`)

Skip cross-judging, base picking, and grafting — different adversaries uncover different real failures, so keep the **union** of verified findings.

1. After **all** adversaries finish, the orchestrator replays **every** reported repro command **serially** (`concurrency = 1`) against the target state (check memory pressure first on this 24 GB Mac).
2. **Keep** a finding **only** when:
   - The replayed command reproduces the failure verbatim (or functionally identically), **and**
   - The failure genuinely breaks the stated **intent** (not a contrived impossible input excluded by the boundary contract).
3. **Drop** everything else — flaky/non-reproducible runs, commands that depended on unstated edits, speculative risks, or failures outside intent.
4. **Deduplicate & merge** findings that share the same underlying root cause, crediting every adversary that discovered it.
5. **Do not apply fixes** during `interrogate` unless the user explicitly asks afterward.

## Output Contract

- **Intent:** exact restatement used as the judging bar.
- **Verified Findings:** for each surviving finding — title, attack vector, root-cause summary, exact command, verbatim output, expected behavior per intent, and which adversaries found it. Write **"No verified findings."** when none survive.
- **Dropped:** per adversary, the count of dropped findings and one-line reasons (e.g., did not reproduce, outside intent, duplicate merged into F1, required future change).
- **Substitutions / gaps:** any slug fallback, dropout, or unrunnable external dependency.
