# Orchestration recipe

Persist intermediate artefacts in the conversation scratch directory (`<artifactDir>/scratch/`): `ds/` (`system-vN.md`, `direction-A.md`, `direction-B.md`), `review/` (`round-N.md`), `audit/` (`S01…S10`, `DIGEST.md`), `refs/`, `mobbin/`, `changes/`.

## Model routing (Neon pin — mandatory)

- Run **all design, visual critique, blind-review hillclimbing, architecture, and deep research on Neon**:
  - In `invoke_subagent` and `run_workflow`: use **`inherit`** (tracks the main session's Neon model; never `flash` / `flash_lite` / Hydrogen / Helium for design, visual critique, or deep research, and never `model="pro"` / Carbon / flagship).
  - In `/swarm`: call `swarm{action:"models"}` once at startup and pass the live **Neon** model slug explicitly to every design, architecture, research, and blind-review worker (never Flash/Hydrogen/Helium for design/critique, never Carbon/flagship).
- Keep main-session-only MCP calls (`recraft`, `figma`) in the orchestrator; authorized subagents/workers may use `mobbin`, `paper`, `rive`, and `lottiefiles`.

## Steps

0. **Scope.** Confirm which surfaces get the full redesign and which get a light-touch list. Example: web = full system; native mobile = copy rules, colour semantics, safety lines and concentric radii only, with navigation, shell, typeface, accent, shapes, layout and motion unchanged. Write the scope into every agent's brief and into the system doc's front matter.

1. **Inventory the mocks** (every screen/artboard; count them; note duplicates).
2. **Export a sample**: first, middle and last artboard per page.
3. **Parallel slice audits** against the playbook, one Neon agent per slice. Score each screen 0–10 on hierarchy, restraint/copy, coherence, polish. Produce an **over-explaining ledger**: exact `before → after` strings per screen. Merge into `DIGEST.md` (ranked problems, with slice ids as evidence keys).
4. **Parallel reference distillation via `mobbin` MCP**, one Neon agent per brand group (B2B/dev canon, AI labs, consumer mobile / cozy apps as applicable) plus Mobbin pattern research (web, mobile, brand). Record coverage gaps.
5. **Extract current tokens** (colour, type, spacing, radius, motion) from code into one `current-ds.md`.
6. **Two competing directions** by isolated `deep-reasoner` agents on Neon: *evolve* (keep what works) vs *break* (new identity). Same brief, no sight of each other.
7. **Blinded review** of each direction (Neon reviewer) with the rubric below.
8. **Hillclimb**: pick the base, revise, new blind Neon reviewer each round (v2 → v7 took six rounds in the originating run). Rules for hillclimbing:
   - Scores plateau when revisions add rules. **Shrink and fix contradictions instead of adding.**
   - Each round run a **number-consistency grep**: every width, count, cap and token that appears twice must agree (e.g. panel width = viewport − sidebar − inset; columns sum to lane width; phase subsets cover each checklist item exactly once; contrast table covers every token pair).
   - Fix blockers (wrong or inconsistent screens) before nits.
9. **Per-file change maps**: for each code file, old → new tokens/components, phase, risk.
10. **Mocks & animated prototypes (`paper`, `recraft`, `rive`, `lottiefiles`)**: bind tokens first in `paper` MCP (variables), then **one agent per board**; generate vector/2D assets in the main session with `recraft` (and raster stills via `image-generator`); verify interactive `.riv` animations with `riv_critique` and `riv_preflight`. The orchestrator screenshots and reviews every board against the 30-item checklist (`principles.md`). No agent runs builds.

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
| 6 | Domain safety & accessibility | Product-defined safety lines (e.g. identity/context strip, critical warnings, confirmation before irreversible or AI-applied actions, legal/regulatory copy) + a11y |
| 7 | Cross-surface fit | Web, touch, marketing share one token set and names |
| 8 | Testability | Pass/fail from a screenshot; gates; fixtures; hard rules do not false-fail valid screens |
| 9 | Migration feasibility | Phases, flags, exit bars, rollback, old → new map |

**Bar:** mean ≥ 8.5 **and** no row < 8. Originating run: round 6 scored mean 8.06 (rows 1, 6, 8 < 8) because of four blockers (missing chart tab map; mark cap false-failing real lists; code status absent-as-default; stale prefill only a warning). All were paragraph-sized fixes.

## Subagent prompt hygiene

- Give full requirements; agents lack conversation.
- Include: "Subagents NEVER run anything that compiles, type-checks, lints, builds or executes tests."
- State the rejections (marks, slat, round-1 concepts) and the evidence-gap list.
- Set interfaces (token names, file paths) in shared context, never repeat per task.
