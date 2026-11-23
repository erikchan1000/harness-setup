# Brand imagery

## One family per brand

Each reputable brand uses exactly one imagery family. Choose it as part of the system thesis and bind it to a motif. Examples from the originating run:

- **Daylight**: natural-light documentary photography, warm-neutral, window-slat shadows as motif. No illustration, 3D, gradients, glass or shader texture.
- **Composed** (alternative): fog-light documentary stills plus real product frames.

Rules: ≤1 image per section, never carrying copy; no stock posing or domain clichés; UI proof is a real populated UI still from the design tool, never generated; alt text ≤8 words (decorative `alt=""`); text over an image ≥4.5:1; at most one dark band. If the brand's family is shader/texture instead, say so up front; textures and shaders then replace photography, still one family.

## Prompt structure

`STYLE prefix` + `scene` + `AVOID suffix`. Fix the STYLE and AVOID strings once; vary only the scene. Record aspect ratios (1024², 1536×1024, 1024×1536 `[INFERENCE: verify in the tool]`).

**STYLE** (prepend): *Natural window light, slatted venetian-blind shadows, mid-morning, desaturated warm-neutral palette (paper white, oat, warm grey, graphite) with at most one small muted violet object, 35 mm documentary photograph, shallow depth of field, fine grain, calm, real lived-in home. No text, logos, readable screens, stock smiles, stethoscopes or faces.*

**AVOID** (append): *lens flare, HDR, neon, gradients, 3D render, illustration, watermarks, glowing screens.*

| # | Use | Aspect | Scene |
|---|---|---|---|
| 1 | Hero | 3:2 | Wooden kitchen table at 10 a.m., open paper notebook, muted-violet ballpoint pen, glass of water, phone face-down, blind-slat light across the page |
| 2 | Hero alt | 3:2 | Front doorstep from the path, door ajar with warm light inside, canvas tote on the step, porch-railing shadows on the boards |
| 3 | Hands at work | 3:2 | Clinician's hands in plain scrubs holding a dark phone beside a patient's hand on a linen blanket, shallow focus |
| 4 | Security | 3:2 | Macro of a brass deadbolt and key on a wooden table, lock in sharp detail |
| 5 | Mobile first-run | 2:3 | One empty wooden chair at a kitchen table by a window, slat light on the floor |
| 6 | Dark band | 3:2 | Kitchen at 5 a.m. lit only by a table lamp over a notebook and pen, warm graphite tones |

For textures and shaders use the same prefix/suffix pattern: STYLE = material + palette (named hex values) + lighting; AVOID = banding, text, logos, rainbow gradients, glow, visible tiling. Generate square tileable variants and wide hero crops.

## ChatGPT-in-Chrome workflow

Chrome is for this only (see `operating-rules.md`).

1. Open the ChatGPT website in Chrome with Claude in Chrome. Start a new chat per brief; paste STYLE + scene + AVOID in one message and name the aspect ratio.
2. Generate lots: 6–10 variants per scene. Vary only the scene wording, never the STYLE.
3. Download each image; name `family-use-nn.png`; keep prompts beside the files (`prompts.md`).
4. Cull blind: reject anything with text, faces, logos, readable screens, clichés, or a second motif. Keep ≤3 per slot.
5. Colour-match survivors to palette tokens (grade, do not repaint); verify text-over-image contrast ≥4.5:1.
6. Record the final set in the imagery table (slot → file → alt text).

Do not generate during a "propose only" phase.
