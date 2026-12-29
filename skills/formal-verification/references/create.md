# Mode: `create`

Generate a project-local `formal-<area>` skill and its backing verification suite tailored to the target repository, then prove it catches a real break end to end before handing it over.

## 1. Interview the repo, not the user

Answer from the codebase first; ask the user only what cannot be observed:

- **Target:** If the user named an area, module, or bug class, start there. Otherwise inspect the repository to find the **highest-harm, lowest-test-reach** promise — pick the *strongest* target, not the easiest:
  - State machines, lifecycles, and irreversible transitions
  - Retries, leases, outbox/queue delivery, idempotency, and webhook/signal races
  - Concurrency, locking, presence, and WebSocket/realtime ordering
  - Rule tables, billing/ledger conservation, scoring, and pricing calculations
  - Authz, RBAC/ABAC, multi-tenant isolation, and entitlement resolution
  - Offline queues, recovery loops, and client sync deadlocks
  - Parsers, redaction/de-identification boundaries, and cross-language parity kernels
- **History & existing harnesses:** Scan recent fix commits (`git log`) and existing test/simulation tooling to spot recurring subtle bug classes and reuse existing runners, fixtures, or replay harnesses where possible.
- **Scale out cleanly:** On large repositories, fan out read-only `research` subagents by disjoint directory or boundary to inventory candidate targets, state writers, and test gaps. Subagents must never edit files, install tools, build, lint, or execute checks/tests (`VERIFY-AT-END`); synthesize the target choice in the coordinator.
- **Repo conventions & destination:** Check `AGENTS.md`, `.gitignore`, the test framework, CI workflow/lane definitions, and any existing skill directory to determine where the skill and check files belong (e.g., `docs/skills/formal-<area>/` if skills are tracked there, or `.agents/skills/formal-<area>/` when no convention exists). If the repository restricts unsolicited `.md` creation, confirm the destination path with the user before writing the skill file.

If the target code cannot even be imported or executed by the repo's existing test setup due to an unrelated baseline failure, fix nothing out of scope — report the exact blocker before building checks against a broken base.

## 2. Choose the tool from the question

Load [tool-router.md](./tool-router.md) and select the **lowest-cost, lowest-drift** tool that matches the verification question and the repository's language. Prefer code-as-model automation (stateful PBT, SMT over live tables, symbolic execution, policy verification, executable statecharts) over abstract specs or interactive tactic provers.

Before writing any check, record:

- **Why this tool:** One concrete sentence naming the question it answers and why it beats the nearest alternative (drift, speed, counterexample quality).
- **Bounds & assumptions:** Finite domain sizes, step/trace depth, seed/example budgets, solver timeout or `rlimit`, single-process vs distributed assumptions, and mocked boundaries.
- **Non-coverage:** What remains outside the check (e.g., database driver behavior, network partitions, continuous wall-clock drift, UI rendering, or unmodeled writers).

Check whether the chosen tool is already installed and pin its exact version. If installing a new dependency or binary is required, confirm with the user if the repo restricts dependency additions or installs.

## 3. Build the check, anti-drift binding, and permanent negative test

Follow [guardrails.md](./guardrails.md) throughout:

- **Bind directly to real code:**
  - For code-as-model tools (PBT, SMT over live JSON/code tables, symbolic execution, policy engines, executable statecharts), execute directly against the production functions, schemas, or rule tables.
  - For abstract protocol models (Quint, FizzBee, TLA+), add a **CI JSON trace-validation hook** that replays or validates structured traces emitted by real test runs against the model so drift breaks CI instead of hiding silently.
- **Map every step to real code:** Document every model action, state variable, and atomicity boundary with explicit `file:line` references using the repository's own nouns — no invented abstractions or renamed concepts.
- **Verify non-vacuity:** Confirm preconditions are satisfiable and non-trivial target states are actually reached (e.g., SAT precondition checks in SMT, reachable state coverage in model checkers, non-empty generated command sequences in PBT).
- **Add a permanent negative / mutation test:** Commit a known buggy variant or historical-bug mutant (inline test fixture or dedicated mutant target) that **must fail** the check. A surviving mutant fails CI.
- **Enforce anti-bypass hygiene:** Ensure the check contains zero escape hatches (`sorry`, `sorryAx`, `admit`, `Admitted`, `assume`, `native_decide`, `ensures true`, `invariant true`, `fc.pre(false)`, or deleted assertions). Add or wire the repo's anti-bypass check if CI supports it.
- **Keep findings as findings:** If the current code already violates the property, do **not** weaken the invariant, narrow the domain, or silence the failure. Keep the check failing on the real bug, document the concrete counterexample in code terms, and do **not** edit product code unless the user explicitly asks.
- **Wire into the right CI lane:**
  - **PR / merge-queue lane:** Fast, deterministic, bounded runs (pinned or logged RNG seeds, explicit solver timeouts/`rlimit`s, quick PBT/SMT/typecheck/trace-validation).
  - **Nightly / scheduled lane:** Heavy exhaustive model checking, deep symbolic budgets, stateful API/UI fuzzing, or high-seed DST sweeps.

## 4. Generate `formal-<area>/SKILL.md`

Create `<dest>/formal-<area>/SKILL.md` from [generated-skill-template.md](../assets/generated-skill-template.md) with zero placeholders.

- **Omit `disable-model-invocation: true`** from the YAML frontmatter so future agents auto-trigger the skill whenever modifying the covered files.
- Populate every section with concrete repository values:
  - Covered files, functions, and known state writers
  - `sync_commit` set to the current commit (`git rev-parse HEAD`)
  - Tool name, pinned version, and CI lane placement
  - Plain-English invariant table mapping each rule to the user harm it prevents and the exact check enforcing it
  - Exact one-liner command to run the check, the permanent negative/mutation test command, and the trace-validation command (if applicable)
  - Finite bounds, solver timeouts/seed policy, assumptions, and explicit non-coverage
  - Bug-vs-drift triage rules (how to replay a counterexample and when to escalate instead of weakening a rule)

## 5. Prove it end to end

A generated check or skill that has never been executed is a draft, not a deliverable. Run verification **serially (`concurrency = 1`)** before handoff:

1. **Baseline run:** Execute the generated skill's exact one-liner command cleanly and capture its output (passing, or failing strictly on documented pre-existing findings).
2. **Permanent negative / mutation test:** Run the committed negative/mutation test and confirm it passes its expected-failure assertion (the buggy mutant is caught).
3. **Live scratch break:** Introduce a small, temporary break in the real guarded code (e.g., drop a guard condition, flip a boundary check, or reorder two non-atomic steps). Follow the generated `formal-<area>/SKILL.md` instructions as a cold agent and confirm the check catches the break with an actionable counterexample.
4. **Revert and re-confirm:** Undo the scratch break completely (`git diff` must show zero leftover edits in product code) and re-run the baseline command to confirm the expected baseline result returns.
5. **Trace & anti-bypass check:** If the check uses trace validation or an anti-bypass gate, confirm those commands also run cleanly.

Fix any defect in the check, skill instructions, or CI wiring and repeat the failed step until clean.

## 6. Hand off

Report concisely:

- **Target & invariants:** Covered area and each property in plain English (with the user harm it prevents)
- **Tool chosen & why:** Selected tool, pinned version, and why it beat the nearest alternative
- **Bounds, assumptions & non-coverage:** Finite limits, seed/timeout policy, and what the check does not prove
- **Files created/updated:** Generated `formal-<area>/SKILL.md` path, check/spec files, permanent negative/mutation test, and CI lane wiring
- **Proof output:** Exact command(s), baseline output, negative/mutation test result, and the live scratch break caught (confirming it was reverted)
- **Real bugs found (if any):** Concrete counterexamples mapped to real code lines and user harm — left unedited in product code unless the user asked for a fix
- **Ongoing maintenance:** Point the user to `/formal-verification maintain` for periodic drift audits after refactors or merges
