---
name: reputable-design-system
description: Use when designing or auditing a brand, design system, web or mobile UI, marks, brand imagery, 2D/vector assets, or web/mobile motion so it looks like a very reputable company; covers the owner's playbook, distilled principles, GSAP & native mobile motion (SwiftUI/SpriteKit/Flutter, Rive, Lottie), Recraft/image-generator imagery, and blind-review hillclimb orchestration.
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
| Rules for this run: Mobbin, graphic/animation MCPs, Neon routing, coverage gaps, subagents | `references/operating-rules.md` |
| Running the multi-agent audit → direction → review → mock loop; reviewer prompt and rubric | `references/orchestration.md` |
| Writing or reviewing any screen: principles, radii, copy, checklist, detector, mock contract | `references/principles.md` |
| Web animation (GSAP tokens, reduced motion, ScrollTrigger) | `references/motion-gsap.md` |
| Native mobile & interactive vector motion (SwiftUI, SpriteKit, Flutter, Rive, Lottie, CoreHaptics) | `references/motion-mobile.md` |
| Brand stills, editable SVGs, style-locked 2D art, textures, shaders | `references/imagery.md` |
| Logo or app-icon work; competitor-distance check | `references/marks.md` |

## Workflow

1. **Confirm surface scope first.** A redesign may target one client (e.g. web) while another (e.g. native mobile) gets only a light-touch list: copy rules, colour semantics, safety lines, concentric radii. Navigation, shell, typeface, accent, shapes, layout and motion stay unchanged there. Never propose system-wide changes before scope is confirmed.
2. Read `references/operating-rules.md` before touching any tool. Reference inspection is `mobbin` MCP only; no headless crawling.
3. Read `references/playbook.md`. Study the reference brands through `mobbin` (B2B/SaaS canon and/or consumer mobile apps as applicable), distil each, then generate a distinct system.
4. Define every axis strictly and coherently: layouts and alignment, copywriting, primitives, sizing, spacing, scale, motion, typefaces, colour, grids, radii, imagery.
5. Hillclimb with fresh blind reviewers (`references/orchestration.md`) until mean ≥ 8.5 and no row < 8.
6. Propose before mocking when asked. Mock tokens first in `paper` MCP (or inspect Figma via `figma` MCP), generate vector/2D assets via `recraft` MCP (main-session OAuth) and raster stills via `image-generator`, build interactive `.riv` state machines via `rive` MCP (`riv_critique` + `riv_preflight`) or source Lottie clips via `lottiefiles` MCP, then review every board against the 30-item checklist.

## Non-negotiables (details in `references/principles.md`)

- **Layout explains.** No subtitle, eyebrow, helper or ⓘ slots; prose only as typed `Consequence` or registered `Legal`.
- **Say each fact once.** One primary per view. Never badge a default.
- **Colour only for exceptions**, one meaning per hue; structural and interactive hues never overlap; screen reads in greyscale. Flat surfaces (space → tone → 1px border), single overhead light source, shadow only on floating layers, ≤3 nested boxes.
- **Type:** target ≤3 sizes per section (≤5 per screen), line-heights multiples of 4, no title smaller than its body. Mono only for identifiers.
- **Spacing** only from a 4-based scale (tighter inside groups than between); targets ≥44 touch / ≥24 CSS px pointer; tiered contrast depth (≥AA matrix including placeholders).
- **Concentric radii:** child radius = parent radius − gap (padding + border), rounded down to the nearest radius token. If gap ≥ parent radius, the child keeps its own radius but never exceeds the parent. Flush children are clipped by the parent.
- **Copy:** buttons are verbs in sentence case; one term per concept; one format per data type; errors are sentences; empty = title + ≤1 action.
- **Motion:** tokenised, reduced motion honoured. Web uses GSAP with no overshoot in product UI (`motion-gsap.md`); native mobile uses SwiftUI/SpriteKit/Flutter tokens + Rive/Lottie (`motion-mobile.md`), with zero overshoot on B2B UI and HUD chrome and organic springs allowed only on playful/cozy consumer subjects.
- **Imagery:** one family per brand; `STYLE prefix` + `scene` + `AVOID suffix` prompts via `image-generator` and `recraft` MCP.
- **Evidence:** state Mobbin coverage gaps; never invent a reference.

## Gotchas

- Hillclimb scores plateau when each revision adds rules. Shrink, merge and fix contradictions instead; run a number-consistency grep each round.
- The first round of concept marks was rejected as bad, and a "slat" mark was rejected as too close to a competitor. Run the distance check in `references/marks.md` before showing any mark.
- Subagents never run builds, type-checks, lints or tests during parallel runs; the orchestrator verifies once, serially, at the end.
- All reference files in `references/` are self-contained.
