# Generated Repo-Local Skill Template (`formal-<area>/SKILL.md`)

Copy the fenced template below into `<dest>/formal-<area>/SKILL.md`, replace every `<...>` placeholder with real repo values (zero placeholders left behind), and **keep `disable-model-invocation: true` omitted** so future agents auto-trigger the skill whenever touching covered files.

````markdown
---
name: formal-<area>
description: "Run and maintain the formal verification check for <area> (<covered files/modules>). Activate automatically when modifying, reviewing, or debugging <domain/state/rules/files>."
---

# Formal Check: <Area>

<One or two plain-English sentences stating the promise this check enforces and why breaking it hurts users.>

## Coverage & Sync Record

| Field | Value |
| :--- | :--- |
| Covered files / functions | `<path/to/file:symbol>`, `<path/to/other-file:symbol>` (include all known writers of the guarded state/table) |
| Check artifacts | `<path/to/spec-or-harness>`, `<path/to/negative-or-mutation-test>`, `<path/to/trace-validator-or-N/A>`, `<path/to/regressions>` |
| Tool & pinned version | `<tool>@<exact-pinned-version>` (e.g., `fast-check@4.x`, `quint@0.x`, `z3-solver@4.x`, `cedar-policy@4.x`) |
| `sync_commit` | `<full-or-short-git-sha>` |
| CI lane | `<PR / merge-queue bounded command (<30-180s)>` (plus `<nightly deep lane or N/A>`) |
| Escape-hatch policy | Zero unauthorized `sorry`/`sorryAx`/`admit`/`Admitted`/`assume`/`native_decide`/`Lean.ofReduceBool`/custom axioms/`ensures true`/`invariant true`/`fc.pre(false)` |

## Invariants (Plain English)

| Rule | User Harm | Check |
| :--- | :--- | :--- |
| `<Plain-English invariant #1 — readable without knowing the formal language>` | `<Concrete harm if violated>` | `<Exact invariant / property / theorem name>` |
| `<Plain-English invariant #2>` | `<Concrete harm if violated>` | `<Exact invariant / property / theorem name>` |

## Run the Check

Run commands serially (`concurrency = 1`) from the repo root.

* **Primary check (bounded, deterministic, pinned seed & timeout):**
  ```sh
  <exact one-liner command>
  ```
* **Negative / mutation test (must pass by confirming the broken mutant FAILS the check):**
  ```sh
  <exact one-liner command>
  ```
* **Trace validation (abstract protocol models only; delete or mark `N/A — code-as-model` if executing on real code):**
  ```sh
  <exact one-liner command validating real JSON traces against the model>
  ```

On failure, record the printed RNG seed / counterexample witness / `.itf.json` trace path before editing anything.

## Bounds & Non-Coverage

* **Bounds & solver budgets:** `<max entities / steps / samples / depth, RNG seed policy, wall-time timeout (30-180s), rlimit>`
* **Modeling assumptions:** `<key abstractions, e.g., atomic DB step assumptions, mocked external APIs, integer bounds>`
* **Not covered:** `<explicit exclusions, e.g., network partitions beyond model, DB driver quirks, UI rendering, third-party outages, unmodeled call sites>`

## Interpreting Failures (Bug vs. Drift)

1. **Replay against real code first.** Walk the failing counterexample, shrunk input, or `.itf.json` trace step-by-step through the covered files.
2. **Classify the failure:**
   * **Real bug:** every step in the counterexample is possible in real code. Keep the finding, report the minimal repro command + one-sentence user harm, and do **not** weaken the invariant. Commit the shrunk counterexample as a permanent regression once fixed.
   * **Verification drift:** a step is impossible in real code, a function was renamed/split, a rule table changed intentionally, or a new writer appeared since `sync_commit`. Update the check from the code (not from the failure output) in a separate commit/PR.
   * **Check weakened / mutant survived / vacuity failure:** the negative test stopped failing, a bypass token appeared, or preconditions became unsatisfiable. Restore check strength immediately; do not ship.
   * **Spec defect:** the invariant contradicts documented product requirements. Escalate with `FLAG SPEC DEFECT` (check name, `file:line`, conflicting evidence) — never edit the invariant unilaterally to turn CI green.
3. **Retry cap:** stop after **3–5 repair attempts** on a failing proof obligation or solver timeout and escalate to a stronger reasoner or human.

## Updating After Intentional Changes

* **Never weaken an invariant**, delete an assertion, or introduce bypass tokens (`sorry`, `assume`, `ensures true`, `fc.pre(false)`) to force a green build.
* **Change a property only for an evidenced intentional promise change** (cite the PR, spec, or commit message). Update the plain-English table above, the check, and the negative/mutation test together.
* **After updating:** re-run the primary check, the negative/mutation test, and trace validation (if applicable); verify a broken mutant still fails; advance `sync_commit`; keep verification updates in their own PR/commit when practical.
* **Periodic audits:** run `/formal-verification maintain` after large merges, refactors, or multi-agent sprints that touched covered files or added new writers.
````
