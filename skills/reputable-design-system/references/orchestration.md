# Orchestration recipe (as executed)

Artefacts of the originating Chartflow run, if reachable: `local://ds` (systems v2–v7, direction-A/B), `local://review` (rounds 1–6), `local://audit` (S01…S10, DIGEST.md), `local://refs`, `local://mobbin`, `local://changes`. Names below are generic.

## Steps

0. **Scope.** Confirm which surfaces get the full redesign and which get a light-touch list. Example: web = full system; native mobile = copy rules, colour semantics, safety lines and concentric radii only, with navigation, shell, typeface, accent, shapes, layout and motion unchanged. Write the scope into every agent's brief and into the system doc's front matter.

1. **Inventory the mocks** (every screen/artboard; count them; note duplicates).
2. **Export a sample**: first, middle and last artboard per page.
3. **Parallel slice audits** against the playbook, one agent per slice. Score each screen 0–10 on hierarchy, restraint/copy, coherence, polish. Produce an **over-explaining ledger**: exact `before → after` strings per screen. Merge into `DIGEST.md` (ranked problems, with slice ids as evidence keys).
4. **Parallel reference distillation via Mobbin**, one agent per group of brands (dev canon, labs, agents, fintech/infra) plus Mobbin pattern research (web-admin, mobile, brand/AI). Record coverage gaps.
5. **Extract current tokens** (colour, type, spacing, radius, motion) from code into one `current-ds.md`.
6. **Two competing directions** by isolated deep-reasoners: *evolve* (keep what works) vs *break* (new identity). Same brief, no sight of each other.
7. **Blinded review** of each direction with the rubric below.
8. **Hillclimb**: pick the base, revise, new blind reviewer each round (v2 → v7 took six rounds). Rules for hillclimbing:
   - Scores plateau when revisions add rules. **Shrink and fix contradictions instead of adding.**
   - Each round run a **number-consistency grep**: every width, count, cap and token that appears twice must agree (e.g. panel width = viewport − sidebar − inset; columns sum to lane width; phase subsets cover each checklist item exactly once; contrast table covers every token pair).
   - Fix blockers (wrong or inconsistent screens) before nits.
9. **Per-file change maps**: for each code file, old → new tokens/components, phase, risk.
10. **Paper (design-tool) mocks**: tokens first (variables), then **one agent per board**; the orchestrator screenshots and reviews every board against the 30-item checklist (`principles.md`). No agent runs builds.

## Reviewer prompt (template)

```
You are a blind reviewer. You have only: <system.md>, <DIGEST.md>, and <N> sample screens.
You have not seen earlier versions or reviews. Read-only: do not edit files. Throwaway
calculations (WCAG contrast over every token pair, layout arithmetic) are allowed.

Task:
1. Score each rubric row 0–10 with a one-line justification citing section numbers.
2. List BLOCKING defects (would cause wrong or inconsistent screens): id, section, rows
   affected, evidence, minimal fix (paragraph-sized).
3. List nits (N1…) separately.
4. Redesign <k> sample screens under the governance checklist: baseline fails by item
   number, then predicted post-fix fails.
5. Verdict: PASS iff mean >= 8.5 and no row < 8; otherwise FAIL with the expected score
   if blockers are fixed.
Be adversarial. Do not praise without evidence. Quote the exact conflicting numbers.
```

## Rubric (9 rows, 0–10)

| # | Row | Looks for |
|---|---|---|
| 1 | Completeness & strictness | Layouts, alignment, copy, primitives, sizing, spacing, scale, motion, type, colour, grids all specified; no entity page without a canonical map |
| 2 | Internal coherence | Numbers reconcile; no contradictory rules |
| 3 | Structural enforcement of "layout explains" | Prose cannot enter via the component API (no subtitle/eyebrow/helper props; closed enums; typed slots; gates) |
| 4 | Reputable-company polish | Computed contrast, one radius ladder, elevation, motion tokens, tabular numerals, focus |
| 5 | Distinctiveness | Recognisable by mechanism, not decoration; differs from nearest references |
| 6 | Domain safety & accessibility | Clinical/regulated safety (here: patient strip, allergy line, evidence before AI accept, sign gate) + a11y |
| 7 | Cross-surface fit | Web, touch, marketing share one token set and names |
| 8 | Testability | Pass/fail from a screenshot; gates; fixtures; hard rules do not false-fail valid screens |
| 9 | Migration feasibility | Phases, flags, exit bars, rollback, old → new map |

**Bar:** mean ≥ 8.5 **and** no row < 8. Originating run: round 6 scored mean 8.06 (rows 1, 6, 8 < 8) because of four blockers (missing chart tab map; mark cap false-failing real lists; code status absent-as-default; stale prefill only a warning). All were paragraph-sized fixes.

## Subagent prompt hygiene

- Give full requirements; agents lack conversation.
- Include: "Subagents NEVER run anything that compiles, type-checks, lints, builds or executes tests."
- State the rejections (marks, slat, round-1 concepts) and the evidence-gap list.
- Set interfaces (token names, file paths) in shared context, never repeat per task.
