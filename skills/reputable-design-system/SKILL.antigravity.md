---
name: reputable-design-system
description: Design or audit brands, design systems, web/mobile UI, marks, imagery, 2D assets, and motion (GSAP, SwiftUI, Rive, Lottie) to look like a reputable company via blind-review hillclimbs.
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
| Web redesign toolkit: `unslop`/`impeccable` gates, `shadcn`/dimensional specs, offline color/map tooling & clinical UI banlist | `references/web-redesign-toolkit.md` |
| Web animation (CSS-first + lazy GSAP tokens, Flip, reduced motion, ScrollTrigger) | `references/motion-gsap.md` |
| Native mobile & interactive vector motion (SwiftUI, SpriteKit, Flutter, Rive, Lottie, CoreHaptics) | `references/motion-mobile.md` |
| Brand stills, editable SVGs, style-locked 2D art, textures, shaders | `references/imagery.md` |
| Logo or app-icon work; competitor-distance check | `references/marks.md` |

## Workflow

1. **Confirm surface scope first.** A redesign may target one client (e.g. web) while another (e.g. native mobile) gets only a light-touch list: copy rules, colour semantics, safety lines, concentric radii. Navigation, shell, typeface, accent, shapes, layout and motion stay unchanged there. Never propose system-wide changes before scope is confirmed.
2. Read `references/operating-rules.md` before touching any tool. Reference inspection is `mobbin` MCP only; no headless crawling.
3. Read `references/playbook.md`. Study the reference brands through `mobbin`, distil each, then generate a distinct system.
4. Define every axis strictly and coherently: layouts and alignment, copywriting, primitives, sizing, spacing, scale, motion, typefaces, colour, grids, radii, imagery.
5. Hillclimb with fresh blind reviewers (`references/orchestration.md`) on **Neon** using `run_workflow` or `invoke_subagent` (`deep-reasoner`, `Model="inherit"`) until mean ≥ 8.5 and no row < 8. Keep intermediate versions (`ds/system-vN.md`, `review/round-N.md`, `audit/DIGEST.md`) in the conversation scratch directory (`<artifactDir>/scratch/`).
6. Propose before mocking when asked. Mock tokens first in `paper` MCP, then one agent per board; generate vector/2D assets via `recraft` MCP (main session) and stills via `image-generator`; build/verify interactive motion via `rive` (`riv_critique` + `riv_preflight`) and `lottiefiles`; the orchestrator screenshots and reviews every board against the 30-item checklist.

## Model routing (Neon pin — mandatory)

- Run **all design, visual critique, blind-review hillclimbing, architecture, and deep research on Neon**:
  - For `invoke_subagent` and `run_workflow`: pass `Model="inherit"` / `model="inherit"` (tracks the main session's Neon tier). Never use `flash` / `flash_lite` / Hydrogen / Helium for design, visual critique, or deep research, and never use `model="pro"` or Carbon/flagship models.
  - For `/swarm`: call `swarm{action:"models"}` once at startup and pass the live **Neon** model slug explicitly to every design, architecture, research, and blind-review worker.

## Antigravity tool & MCP mapping

- **Reference research:** `mobbin` MCP (`search_screens`, `search_flows`, `search_sections`). Never crawl sites with headless browsers.
- **Design mocks & specs:** `paper` MCP (editable tokens, artboards, screenshots) and `figma` MCP (main-session only, when inspecting Figma files).
- **Raster brand imagery:** built-in `image-generator` subagent following `references/imagery.md`'s `STYLE prefix` + `scene` + `AVOID suffix` contract.
- **Vectors & style-locked 2D art:** `recraft` MCP (`https://mcp.recraft.ai/mcp`, **main-session OAuth** — policy-guarded to the orchestrator) for true editable SVG vectors, style-locked 2D art/illustrations/props, background removal, and upscaling.
- **Interactive vector & character motion:** `rive` MCP (`rive-mcp-server`, free/local) for editor-less `.riv` creation/editing, `riv_import_svg`, `riv_rig_character`, `riv_slice_image`, `riv_lottie_import`, VLM filmstrip/onion-skin motion critique (`riv_critique`), iOS/SwiftUI/Flutter/Web runtime checks (`riv_preflight`), and local `riv_studio`.
- **Curated Lottie animations:** `lottiefiles` MCP (`mcp-server-lottiefiles`, free/local) for Lottie catalog search/retrieval (`lottie-ios`/Lottie) or import into Rive via `riv_lottie_import`.
- **Optional manual fallback:** only if the owner explicitly asks for ChatGPT web output, direct them to `/browser`. Never generate imagery during a "propose only" phase.
- **Parallel audits, competing directions, blind reviews:** `run_workflow` (`parallel()` with `deep-reasoner` / `research` on `inherit`) or `invoke_subagent`. Persist artefacts in `<artifactDir>/scratch/`.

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
