---
name: reputable-design-system
description: Use when designing or auditing a brand, design system, web or mobile UI, marks, brand imagery or motion so it looks like a very reputable company; covers the owner's playbook, distilled principles, GSAP motion, brand imagery, blind-review hillclimb orchestration.
---

# Reputable design system

Build or audit a design system until it reads as a very reputable company's. The system must be strict, coherent and distinct, not a copy of any reference.

## Core line (verbatim, owner)

> "Just let the layout and UI do the explaining — no need to over-explain things or add too many unnecessary details when meaning and UX can be inferred by the user."

LLMs over-explain and label every component. Fight this first, in every screen, mock and prompt.

## When to load which reference

| Task | Read |
|---|---|
| Starting a brand or system; what to study and how | `references/playbook.md` |
| Rules for this run: Mobbin, imagery, coverage gaps, subagents | `references/operating-rules.md` |
| Running the multi-agent audit → direction → review → mock loop; reviewer prompt and rubric | `references/orchestration.md` |
| Writing or reviewing any screen: principles, radii, copy, checklist, detector, mock contract | `references/principles.md` |
| Animation (GSAP tokens, reduced motion, ScrollTrigger) | `references/motion-gsap.md` |
| Brand stills, textures, shaders | `references/imagery.md` |
| Logo or app-icon work; competitor-distance check | `references/marks.md` |

## Workflow

1. **Confirm surface scope first.** A redesign may target one client (e.g. web) while another (e.g. the native mobile app) gets only a light-touch list: copy rules, colour semantics, safety lines, concentric radii. Navigation, shell, typeface, accent, shapes, layout and motion stay unchanged there. Never propose system-wide changes before scope is confirmed.
2. Read `references/operating-rules.md` before touching any tool. Reference inspection is Mobbin-only (via the `mobbin` MCP server); no headless crawling.
3. Read `references/playbook.md`. Study the reference brands through Mobbin, distil each, then generate a distinct system.
4. Define every axis strictly and coherently: layouts and alignment, copywriting, primitives, sizing, spacing, scale, motion, typefaces, colour, grids, radii, imagery.
5. Hillclimb with fresh blind reviewers (`references/orchestration.md`) using `run_workflow` or `invoke_subagent` (`deep-reasoner`) until mean ≥ 8.5 and no row < 8. Keep intermediate versions (`ds/system-vN.md`, `review/round-N.md`, `audit/DIGEST.md`) in the conversation scratch directory (`<artifactDir>/scratch/`).
6. Propose before mocking when asked. Mock tokens first in Paper (`paper` MCP server), then one agent per board; the orchestrator screenshots and reviews each board against the 30-item checklist.

## Antigravity tool mapping

- **Reference research:** `mobbin` MCP server (`search_screens`, `search_flows`, `search_sections`). Never crawl sites with headless browsers.
- **Design mocks:** `paper` MCP server (and `figma` MCP server when inspecting Figma files).
- **Parallel audits, competing directions, blind reviews:** `run_workflow` (`parallel()` with `deep-reasoner` / `research`) or `invoke_subagent`. Persist audit digests and system drafts in `<artifactDir>/scratch/` (Antigravity's equivalent of session-local scratch files).
- **Brand imagery:** follow `references/imagery.md`'s `STYLE prefix` + `scene` + `AVOID suffix` structure. In Antigravity, generate candidate stills via the built-in `image-generator` subagent (or ask the user to use `/browser` if they specifically want ChatGPT web output). Never generate imagery during a "propose only" phase.
- **Reference overrides:** where `references/` mention legacy `local://` paths, omp batch `context`, sibling messaging, or "Claude in Chrome", substitute `<artifactDir>/scratch/`, explicit per-agent prompt context / `run_workflow`, orchestrator-owned file partitioning, and `image-generator` / `/browser` respectively.

## Non-negotiables (details in `references/principles.md`)

- **Layout explains.** No subtitle, eyebrow, helper or ⓘ slots; prose only as typed `Consequence` or registered `Legal`.
- **Say each fact once.** One primary per view. Never badge a default.
- **Colour only for exceptions**, one meaning per hue. Flat surfaces, 1px structure, shadow only on floating layers, ≤3 nested boxes.
- **Type:** ≤5 sizes per screen, line-heights multiples of 4, no title smaller than its body. Mono only for identifiers.
- **Spacing** only from a 4-based scale; touch targets ≥44; ≥AA contrast with a test matrix.
- **Concentric radii:** child radius = parent radius − gap (padding + border), rounded down to the nearest radius token. If gap ≥ parent radius, the child keeps its own radius but never exceeds the parent. Flush children are clipped by the parent.
- **Copy:** buttons are verbs in sentence case; one term per concept; one format per data type; errors are sentences; empty = title + ≤1 action.
- **Motion:** GSAP, tokenised, no overshoot in product UI, reduced motion honoured.
- **Imagery:** one family per brand; STYLE prefix + AVOID suffix prompts.
- **Evidence:** state Mobbin coverage gaps; never invent a reference.

## Gotchas

- Hillclimb scores plateau when each revision adds rules. Shrink, merge and fix contradictions instead; run a number-consistency grep each round.
- The first round of concept marks was rejected as bad, and a "slat" mark was rejected as too close to a competitor. Run the distance check in `references/marks.md` before showing any mark.
- Subagents never run builds, type-checks, lints or tests during parallel runs; the orchestrator verifies once at the end.
- All reference files in `references/` are self-contained; ignore any legacy session-local references to the originating Chartflow run.
