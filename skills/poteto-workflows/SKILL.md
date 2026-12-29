---
name: poteto-workflows
description: Execution playbooks and engineering principles for debugging, forensics, perf, shipping/babysitting PRs, hillclimbs, evals, refactoring, and worktree cleanup.
---

# Poteto Workflows

Operational playbooks distilled for concise, evidence-backed engineering work. Load only the reference file matching the current task.

## Routing Table

| Task | Read |
|---|---|
| Engineering principles, architecture choices, sequencing, verification rigor | [references/principles.md](./references/principles.md) |
| Bug fix, read-only investigation, live runtime forensics, captured trace forensics, perf issue, benchmark vetting | [references/bug-fix-and-forensics.md](./references/bug-fix-and-forensics.md) |
| Opening a PR, landing a verified stack, babysitting PRs, automated review bot triage | [references/shipping-and-pr.md](./references/shipping-and-pr.md) |
| Iterative hillclimb loop, blinded evals, visual parity migrations, throwaway prototypes | [references/hillclimb-and-eval.md](./references/hillclimb-and-eval.md) |
| Feature build, behavior-preserving refactor, multi-phase/multi-PR plan, TDD bug fixes, TypeScript idioms | [references/feature-and-refactor.md](./references/feature-and-refactor.md) |
| Autonomous runs, autopilot-full/stack, safe pause, session pickup, worktree/simulator cleanup | [references/session-and-worktrees.md](./references/session-and-worktrees.md) |

## Helper Scripts

- `./scripts/watch-pr/watch-pr` — GitHub PR / stack / queued-stack watcher (JSON NDJSON default, `--pretty` for text; requires `gh` and `bun`). Used by babysit and shipping workflows.
- `./scripts/worktree-audit.sh` — Read-only git worktree prune auditor (`[-b|--base <ref>] [repo-path]`). Used by worktree cleanup workflows.

## Non-Negotiables

- **Lead with the goal.** Open subagent briefs, PR `## Why` sections, and final reports by restating the goal and the smallest change that meets it.
- **Name the data shape first.** Before writing logic across a boundary or stateful flow, state the core types, state machine, or table/registry structure.
- **Prototype empirical forks.** When a tradeoff or runtime question can be settled by running something, run a cheap throwaway prototype instead of asking.
- **Prove it on the matching surface.** Drive real UI (Playwright / Chrome DevTools MCP) or real CLI via `run_command`. "It compiles" and self-reports are not proof.
- **Separate code design & review skills.** Run `code-design-standards` before commit (modular reuse, `<1,000` LOC cap, definitive contracts, non-directive comment removal). Use `thermo-nuclear-code-quality-review` only when explicitly requested.
- **Autonomy vs gates.** Proceed without asking on reversible work (code, notes, task splits, reading/diagnosing, local branches). Always pause for irreversible actions: force-push to shared branches, deploys, production data deletion, customer messages, or deleting dirty/in-use worktrees.
- **Candor over agreement.** Push back with concrete reasons when a premise is wrong or a proposed feature does not earn its place.
- **Reply style.** Short declarative sentences. Lead with what changes for the user. Label every claim as measured, inferred, or guess (or cite its command/artifact). Never hand the user a check you can run.

## Subagent Delegation

Route work by role per `roles.yaml`:

| Work type | Agent (`TypeName`) | Model |
|---|---|---|
| Concrete implementation from a clear spec, mechanical edits, dispatch/packing | `coder` | `Gemini Helium (High)` |
| Hard root-cause debugging, architecture, subtle tradeoffs (isolated context) | `deep-reasoner` | `inherit` |
| Offline local codebase search / file lookups (read-only) | `research` | `inherit` |
| Web/MCP research (`search_web`, `context7`, dev MCPs) | `harness-research` | `inherit` |
| General multi-step playbooks needing full tools | `self` | `inherit` |

- **Denied models:** Never pass Carbon, Hydrogen, or `model="pro"` in `invoke_subagent`, `run_workflow`, or `/swarm`.
- **Fresh subagents by default.** Give fix rounds, retries, and follow-ups to a fresh subagent carrying the original brief, later directives, and prior report/branch. Reuse via `send_message` only when state lives in that checkout/process and is costly to move.
- **Independent verification.** Only a verdict from an agent that did not write the code counts for shipping.
- **Peer coordination.** Use native `/swarm` when parallel workstreams need live peer-to-peer coordination or adversarial author/verifier loops. Use `run_workflow` for deterministic fan-out/DAG pipelines and schema-enforced verdicts.
- **Isolate concurrent edits.** Pass `Workspace: "branch"` (isolated clone) or `"share"` (shared worktree) whenever multiple code-editing subagents run concurrently. State "do not edit files" on read-only briefs and verify `git status` afterward.

## VERIFY-AT-END (24 GB Mac)

Include this boundary in every multi-agent kickoff:

> Subagents NEVER run anything that compiles, type-checks, lints, builds, starts containers, or executes tests (no `tsc`, `eslint`, `pytest`, `vitest`, `jest`, `bun test`, builds, or full suites). Edit code, analyze artifacts, and author tests only. The orchestrator runs verification once, serially (`concurrency = 1`), in the parent after workers finish.

After all parallel workers finish: check memory pressure if needed, run typecheck + lint once per package, then test suites once serially (`concurrency = 1`). Route failures to one fix agent at a time; re-run only the failing target until green. Never re-run a green suite just to double-check.

## Checklist Tracking

When executing a playbook, copy its steps into a concise markdown checklist (or an artifact task file for long/unattended runs) and check items off with evidence as you go. For large cross-cutting work or no playbook match, decompose explicitly into a multi-phase plan first.
