# Brand imagery

## One family per brand

Each reputable brand uses exactly one imagery family. Choose it as part of the system thesis and bind it to a motif. Examples from the originating run:

- **Daylight**: natural-light documentary photography, warm-neutral, window-slat shadows as motif. No illustration, 3D, gradients, glass or shader texture.
- **Composed** (alternative): fog-light documentary stills plus real product frames.

Rules: every image must do real communicative work (never just fill space); ≤1 image per section, never carrying copy; no stock posing or domain clichés; UI proof is a real populated UI still from the design tool, never generated; alt text ≤8 words (decorative `alt=""`); text over an image ≥4.5:1; at most one dark band. **Dynamic imagery extremes:** user-supplied or CMS images (avatars, thumbnails, covers) must hold up at all three extremes — **fully white** (subtle inner hairline stroke so edges never vanish on light surfaces), **fully black** (remains distinct on dark surfaces), and **no image at all** (clean fallback). If the brand's family is shader/texture instead, say so up front; textures and shaders then replace photography, still one family.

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

## Primary visual asset workflow

Choose the tool that matches the asset family — never mix incompatible families on the same brand:

1. **Raster stills, photography, atmospheric scenes & textures (`image-generator` subagent):**
   - Paste `STYLE prefix` + `scene` + `AVOID suffix` in one brief and state the target aspect ratio.
   - Generate lots: 6–10 variants per scene. Vary only the scene wording, never the `STYLE` prefix or `AVOID` suffix.
2. **True editable SVG vectors, style-locked 2D art, illustrations, props, background removal & upscaling (`recraft` MCP):**
   - Endpoint: `https://mcp.recraft.ai/mcp` (**main-session OAuth** — policy-guarded to the orchestrator; subagents do not call `recraft` directly).
   - Use `recraft` when the brand family requires crisp editable SVGs, consistent style-locked 2D illustration/game props, clean cutouts (background removal), or high-DPI upscaling.
   - Lock the style once across the entire asset pack so every prop, icon, and scene shares identical stroke weight, palette, and texture.
3. **Handoff to motion (`rive` & `lottiefiles` MCPs):**
   - Feed editable SVGs from `recraft` straight into `rive` (`riv_import_svg`) or slice 2D props (`riv_slice_image`) and rig characters (`riv_rig_character`) for interactive `.riv` state machines; use `lottiefiles` for catalog Lottie animations or import them via `riv_lottie_import` (see `motion-mobile.md`).
4. **Optional manual fallback (`/browser` + ChatGPT web):**
   - Only if the owner explicitly asks for ChatGPT web output, ask them to run the same `STYLE` + `scene` + `AVOID` prompt via `/browser`. Never spawn headless crawlers.

## Culling & finishing (every workflow)

1. Name files consistently (`family-use-nn.png` / `.svg`) and keep prompts beside the files (`prompts.md`).
2. Cull blind: reject anything with accidental text, distorted faces, stray logos, readable fake screens, clichés, or a second motif. Keep ≤3 candidates per slot.
3. Colour-match survivors to palette tokens (grade, do not repaint); verify text-over-image contrast ≥4.5:1.
4. Record the final set in the imagery table (slot → file → alt text).

Do not generate during a "propose only" phase.
