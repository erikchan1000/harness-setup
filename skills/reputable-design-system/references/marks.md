# Marks and logos

Self-contained mark principles and competitor-distance checks (distilled from prior brand runs; worked examples below are illustrative). Evidence came from Mobbin app-icon tiles and nav captures; 16 px behaviour was inferred, not seen. For vector drafting, `recraft` MCP (main-session OAuth) can generate clean editable SVG starting studies before snapping final geometry to the 48-unit grid.

## Context and rejections

- Scope first: the brand story decides the parent mark. Chartflow moved from "AI scribe" to the operating system of a home-health agency, so **no pen, nib, signature, quill, recording dot, waveform, mic or speech bubble**. The nib is scribe-derived; keep it only as a deliberate heritage fallback (fails M13).
- Competitor Enzo Health: three congruent rounded parallelograms (~57×47 in a 144 box, top edge ≈27°, pitch ≈24.5), lime `#DCFF9F` + teal `#004146`; signature = repetition along a slant. Amigo's stack of skewed outlines shares the grammar.
- Rejected by the owner: a first round of 10 concepts (bad); the three-skewed-bar "slat" mark (too close to Enzo).
- Mobbin had no marks for Decagon, Baseten, Fireworks, Factory, Scale; none for home-health incumbents (HCHB, WellSky, Axxess, Alora, Netsmart). State the gap; capture them before sign-off.

## What reputable marks do (observed)

One primitive idea, mostly solid fill, one colour, wordmark carries the name: Vercel (solid triangle), Linear (disc ruled by negative-space slashes), Basis (disc with a knocked-out B), Ramp (two shapes, glyph hung after the wordmark). Failures: Beside (8 micro-figures), Cognition (nodes + links vanish ≤24 px), Obvious and Allium (hairline outlines), Bree (wing 4–5× thinner than its wordmark). Deel uses a wordmark only (works because it is four letters). Disc-with-lines, burst/asterisk (AI-spark), flower and bolt are crowded classes.

## Multi-product platforms

1. **One parent mark; modules are "Brand + noun" in type with icons from the UI set** (Ramp, Deel, Linear, Supabase, Vercel). Default at launch.
2. Parent + bespoke module glyphs sharing colour and fill grammar (HubSpot, Atlassian, Stripe) from ~5 separately marketed products.
3. Acquired/OSS products keep their own marks in a lockup (Next.js, Turborepo).
The parent must depict no module (no calendar, dollar, clipboard, pen); derive any module glyph later by varying exactly one part.

## Testable principles (M1–M15)

M1 one primitive idea (≤3 elements; describable in ≤12 words; redrawable from memory in 10 s) · M2 fill beats outline (still readable at 16 px thresholded 50%) · M3 minimum feature 10% of the live area (≥1.3 px at 16 px) for every stroke, gap, counter · M4 built on a stated grid (48-unit canvas, integer vertices, angles from 0/30/45/60/90°, strokes in multiples of 4) · M5 counters ≥ stroke · M6 one-colour first (works as ink, reversed, 1-bit; no gradient/glow/chrome) · M7 survives favicon and app icon (16/24/32/60/1024; glyph 50–60% of the tile; Android maskable: farthest vertex ≤30.5% of tile width from centre) · M8 weight harmony with the wordmark (stroke between 1× and 2× the stem; mark height 1.2–1.4× cap height; gap 0.35–0.5× mark width) · M9 wordmark and mark each identify the company alone · M10 declared optical corrections (centroid centred; overshoot 1–2%) · M11 no sector clichés (medical: cross, pulse, heart, caduceus, house-with-heart, hands, DNA; AI: burst, nodes, brain, bubble; no "+" formed by negative space) · M12 ownable by a one-sentence rationale naming the company's own thing, distinct in a blur lineup of ≥24 marks · M13 platform-ready (module-neutral) · M14 calm, grounded, balanced; no blades, wings, arrows or stacked repetition · M15 one master geometry, ≤8 path commands, integer coordinates, outlines expanded, SVG ≤600 bytes.

## Competitor-distance check (mandatory before showing any mark)

Hard fails versus the nearest competitor (here Enzo):
- **E1** no ≥2 congruent shapes repeated at a constant offset along a slant (stack, cascade, staircase).
- **E2** no principal element with a parallel edge pair inclined 15–45° (blade, slat, leaf, parallelogram).
- **E3** no dominant rising (or mirrored falling) diagonal as the gesture (also screens Ramp's wedge, Supabase's bolt, Linear's stripes).
- **E4** silhouette IoU ≤ 0.35 versus the competitor SVG: rasterise both at 64 px, allow best translation and scale, also mirrored and rotated 90°. Repeat against each other nearest neighbour (Amigo).
- **E5** neither the competitor's primary hue (here lime L>0.9, C>0.12, h≈110–135°; deep teal L<0.35, h≈190–215°) nor their pair is the primary mark colour or tile.
- **E6** no tile + single white glyph in the same coloured field as a neighbour (Ease: dark-green).
Also check observed neighbours: no smooth S-curve or nested right-angle brackets (Ease), flower/rosette/blob (Lassie, Obvious), bolt cut (Amperos, Supabase), disc ruled by stripes (Linear, Giga), interlaced loops or burst (OpenAI, Claude), nodes-and-links (Cognition), figure glyphs (Maxima, Beside), round C-ring or pixel-C (Calendly, Current).
Record the nearest competitor, the verdict and the date beside each candidate. Never claim distance from a mark you did not inspect.

## 48-grid construction method (general)

1. Canvas 48×48 units; live area 40 (4-unit margin). Unit = 1/48 of the box.
2. Choose stroke S (8–9, a multiple of 4 where possible) and designed gap G (4). Every stroke, gap and counter ≥ 4 units.
3. Write the mark as a recipe: primitives, integer or .5 coordinates, angles from {0, 30, 45, 60, 90}° or a mirrored pair, radii from {2, 3, 4, 8, R}; inner radius = outer − stroke (concentric).
4. Declare optical corrections (centroid on box centre; overshoot 1–2% on round or pointed edges).
5. Render 16/24/32/60/1024 and the maskable overlay; measure the smallest feature; write the 16 px cut if a hinted version is allowed.
6. Check "no module depicted" (M13) and run E1–E6.

Worked example: Chartflow "Room" = squircle (4,4)–(44,44), outer r11, inner counter (12,12)–(36,36) r3, stroke 8, doorway slot x30–46, y18–30.

## Direction recipes (all on the 48 grid, live area 40, stroke 8–9, gap 4; each states recipe, 16 px read, rationale, risks)

Recommended drawing order: Keystone, Room, Threshold, then Slip, Cycle, Swing.
1. **Keystone** – an arch of three parts: R18 half-circle, legs 9 thick, two parallel 4-wide gaps at ±30° forming the keystone. Risk: reads "n"/magnet.
2. **Threshold** – an arch (R16, legs 8) with a solid Ø8 resident dot, ink only (never the recording hue). Best at 16 px. Risk: "A"/keyhole.
3. **Room** – a squared "c" (outer r11, stroke 8, concentric inner r3) with a 12-high doorway slot in the right wall. Strongest silhouette; can be the tile. Risk: crowded C space (Calendly, Current).
4. **Slip** – a disc split and offset by one gap. Risk: crowded disc class, pause/yin-yang.
5. **Cycle** – a ring of five parts with 5-wide gaps; module = highlighted segment. Lowest distinctiveness (lifebuoy/loader at stroke ≥9).
6. **Swing** – a quarter-disc plus a leaf bar (door swing). Ambiguous ("fan/sail"); needs drawing review.

## Heritage-mark fallback (refined nib is the worked example)

Use an existing mark only when the owner prefers continuity to the new brand story. Criteria: it keeps its equity (shipped, no clichés, one ink, calm), and the refinement fixes its measured failures: fill the silhouette (M2), every feature ≥ 4 units (M3), one counter system, re-seat on the grid (M4), lockup weight harmony (M8), app icon at 58% of the tile (maskable ≤43%). A heritage mark that depicts one module still fails M13; say so.

Chartflow example: the nib fails M3 (outline 0.56 px, spine 0.31 px at 16 px), M2 (outline only), M8, and reads as a kite. Refinement: one solid silhouette 24 wide × 40 tall with tip at the bottom, breather hole Ø6 plus a narrowing slit, symmetric on the grid, cream on navy, favicon = tile.

## Process

Draw the top three on the grid; run M3, M7 (incl. maskable overlay), E1–E6 with IoU; run the lockup at 16 px type (M8); then blind-review "whose logo is this?". Migrate duplicates (wordmark SVG, mobile logo widget) after a mark is chosen.
