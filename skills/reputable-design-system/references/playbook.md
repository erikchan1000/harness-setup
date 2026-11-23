# Owner's playbook

The owner's instructions, cleaned up and faithful. Do not soften.

## Goal

Make the product and brand look like it belongs to a very reputable company.

## Study

Study these brands for **brand imagery, site design and grid systems**:

Cognition, Devin, Linear, Ramp, Bree, Allium, Beside, Basis, Factory, Fireworks, Supabase, Vercel, Decagon, Baseten, Cursor, xAI, OpenAI, Anthropic; plus Browserbase, Exa, Deel, Obvious, Scale.

- Compile every page and distill each design system fully.
- Spam Mobbin (screens, flows, sections). See `operating-rules.md`: Mobbin is the only inspection channel.
- Then generate **your own distinct system**. Distinct means a different mechanism set (colour logic, status language, selection style, imagery family), not a recoloured Linear.

## Core line

> "Just let the layout and UI do the explaining — no need to over-explain things or add too many unnecessary details when meaning and UX can be inferred by the user."

Why it is written down: LLMs over-explain and label every component. Every screen, mock and generation prompt must carry this line.

## Hillclimb

Iterate in a loop with **blind review** until the result meets the quality bar (mean ≥ 8.5, no row < 8; rubric in `orchestration.md`). Each round uses a fresh reviewer who has not seen earlier rounds.

## Strictly define and make coherent

1. Acceptable layouts and alignment (shells, page templates, lanes, one Bar pattern)
2. Copywriting rules (voice, caps, verbs, vocabulary, formats, banned patterns)
3. Primitives (inputs, buttons, selects, tabs, status, overlays, feedback, tables)
4. Sizing, spacing, type scale
5. Motion
6. Typefaces (licence, self-hosting, gates)
7. Colour palette (tokens, one meaning per hue, contrast matrix)
8. Grids (per breakpoint: columns, margin, gutter)
9. Radius, borders, elevation (see concentric rule in `principles.md`)

"Strictly" means numbers and closed enums, each testable from a screenshot. "Coherent" means a number-consistency pass finds no contradictions.

## Brand imagery

Use **Claude in Chrome on the ChatGPT website** to generate lots of stills, textures and shaders. Workflow in `imagery.md`. Chrome is used for this only.

## Animation

**GSAP.** Tokens and snippets in `motion-gsap.md`.

## Reference distillation template

One file per brand group; per brand record: what it does with grid, type, colour, imagery, copy, motion; what to share; what to refuse; **Avoid** line; evidence key. Mark `[INFERENCE]` for anything not observed. List brands with no Mobbin coverage under "Evidence gaps".
