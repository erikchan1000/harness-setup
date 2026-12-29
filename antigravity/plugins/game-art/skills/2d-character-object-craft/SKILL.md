---
name: 2d-character-object-craft
description: Studio-grade playbook for Tsuki-style isometric furniture and architecture craft, SE/SW/NE/NW cardinality rules, 2:1 isometric grid math, Comfy Cloud / Flux LoRA workflows for rooms and furniture, dynamic 2D circadian lighting, 12 fps split-clock room prop animation, and mandatory visual QA gates. For 2D character modeling, wardrobe rigging, and animation, use the `rive-2d-character-animation` skill instead. This skill should be used when authoring, lighting, slicing, or reviewing isometric room objects, furniture, architecture, or circadian lighting shaders.
---

# 2D Isometric Object, Architecture & Circadian Craft

Author, light, and verify illustrated 2D isometric furniture, architecture, room props, and circadian lighting shaders at studio craft quality. **For 2D character modeling, modular wardrobe generation, rigging, and animation, use `rive-2d-character-animation` (Rive RML + live Rive.app MCP + Nano Banana 3 front-3/4 pipeline — NOT Blender/BVH MOCAP or Comfy Cloud Qwen).** Every rule below encodes hard-won production invariants; violate none of them silently.

## When to Load Bundled References

| Need | Read |
|---|---|
| SE/SW/NE/NW cardinality tables, mirror-pivot math, 2:1 isometric slope (`26.565°`), footprint rotation, and painter occlusion (`isCellOccluded`) | `references/cardinality-and-isometric-grid.md` |
| `384×768` cranial anchors, bone pivots, `z=8..80` stack, Comfy Cloud / Paper / Rive / LottieFiles / CLI recipes, pure-pixel extraction math, and failure-mode table | `references/maplestory-rig-and-comfy-pipeline.md` |

---

## 1. Hard Rule #1 — ZERO Procedural Art Drawing

Never draw eyes, eyebrows, hair, faces, clothing, furniture, architecture, or props with Pillow (`ImageDraw`), HTML Canvas, or raw SVG primitives — and **never procedurally pixel-warp or mesh-morph organic character/face-shape variations** (always generate genuine AI art via `image-generator` / Nano Banana 3 or Comfy Cloud instead).

- **Restrict `ImageDraw` strictly to QA artifacts** (contact-sheet borders, ruler overlays, anchor crosshairs, and labels).
- **Generate all raster art via Comfy Cloud MCP (`comfy-cloud`) using the exact model, reference-image pairing, and prompt structure for each task** (full recipes & prompt template in `references/maplestory-rig-and-comfy-pipeline.md`):
  - **Hero style anchors, new characters, pets, & isometric room/furniture originals:** **`flux1-dev-kontext_fp8_scaled.safetensors`** (`20 steps`, `cfg = 1.0`, `euler`/`simple`, natural-language prompt — no negative prompt) paired with user-owned style LoRAs **`ligne_claire_f1d.safetensors` @ `0.55`** + **`game_assets_v3.safetensors` @ `0.60`** AND an approved visual style reference image so line weight (`#453B34`), gouache texture, and palette stay 100% consistent.
  - **Pixel-locked modular edits (heads, hero faces, eyes, expressions, hair, hats, wardrobe, room props, & plate/railing repairs):** **`qwen_image_edit_2511_int8_convrot.safetensors`** (or `qwen_image_edit_2511_fp8mixed.safetensors`) + **`Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors`** (`4 steps`, `cfg = 1.0`, `euler`/`simple`, with explicit negative prompt) using **mandatory dual-reference pairing**: `image1` = exact geometry/pose lock (`384×768` mannequin, `256×256→512×512` head crop, or `600×600` plate crop), `image2` = approved style/identity anchor (`partner2_se_idle` / `partner1_se_idle`, approved furniture swatch, or geometry transfer target).
  - **Circadian relighting (`Day` → `Bedtime` plate edits):** Put the **target-lighting plate (`Bedtime`) as `image1`** and the **edited geometry (`Day`) as `image2`** so twilight colors and surrounding wall/floor gradients remain pixel-locked to the plate.
  - **Pre-batch smoke test & live slug check:** Always verify exact server-side model/LoRA filenames via `search_models` and run 1 smoke-test job + visual `read_file` inspection before fanning out a batch.
- **Extract modular layers with pure-pixel math only** (OpenCV / SciPy / Pillow array ops): closed-ink topological segmentation, color/alpha unmixing, Dijkstra minimum-energy seam splitting, and bone-pivot slicing. Never "touch up" or paint missing anatomy with procedural circles or splines.
- **Respect the spend gate:** `comfy-cloud` is spend-capable and restricted to the main session by `policy_guard.py`. Delegate research/extraction scripts to subagents, but submit all `comfy-cloud` jobs from the main session.

---

## 2. Mandatory Production Loop: Character Gen → Approved Mock → Base Alignment → Layered Implementation → Mock Diff

Never build or tweak modular parts (eyes, hair, hats, clothing) in isolation without locking the **base character silhouette and proportions to approved hero mocks first**. Trying to fix facial placement on a misproportioned base body causes endless "anchor chasing" (eyes either squish into the chin or float up in the forehead). Always execute this 5-stage closed loop in strict order:

1. **Stage 1 — Character Gen & Approved Hero Mocks (`SE` + `NE`):**
   - Generate full-body hero reference mocks (`SE` front 3/4 and `NE` back 3/4) in Comfy Cloud (and present on Paper boards) until the overall silhouette, head-to-body ratio, facial warmth, eye aesthetic, and costume style are explicitly approved.
2. **Stage 2 — Canonical Proportion Contract (`canonical_proportion_spec.json`):**
   - Scale the approved `SE` & `NE` mocks onto the master rig canvas (`384×768`) anchored to the ground foot sole (`y = 736`, bare foot pivot `(192, 728)`).
   - Measure and freeze ONE shared JSON contract for every worker: `head_bbox` (`w/h ~ 1.05` plump chibi head, NOT a tall narrow egg), `chin_y`, `ear_bbox`, `brow_y`, `eye_left_center` / `eye_right_center`, `nose_xy`, `mouth_xy`, `blush_xy`, `hair_crown_y`, silhouette `w/h` aspect, exact **per-bone affine transforms** `(anchor_x, anchor_y, sx, sy, dx, dy)` (explicitly checking whether `NE` head Y differs from `SE`!), updated skeleton `bones` pivots, and `bustViewport`.
   - **Preserve intentional anatomical/design features** (e.g., female enhanced bust contour & waist shaping on `body/female/torso_hips_skin`) explicitly in the contract.
3. **Stage 3 — Phased Layered Implementation (Strict Dependency Order):**
   - **Phase 1 (Base Character Model & Face FIRST):** Align `body/{female,male}/{se,ne}/*` (head shape/size, lowered chin/short cozy neck, torso preserving female bust, limbs, compact `face_nose_mouth`, soft outer `cheek_blush`), bone pivots (`canon_rig`), and default skin tones. **Stop and pass Gate 1 before touching eyes, hair, or clothing.**
   - **Phase 2 (Eyes, Expressions & Facial Hair):** Author serene mock-matched hero eyes via dual-ref Comfy Cloud (`85–92%` iris fill, minimal sclera — **zero startled white sclera rings**!), preserve `#453B34` eyebrows, align all eye styles × 4 blink states, all modular expressions (`z = 72` below bangs/eyewear/hats, skin-color unmixed for Deep Cocoa), and all facial hairs to the locked Phase 1 head. **Pass Gate 2 before hair & hats.**
   - **Phase 3 (Hair, Headwear & All Clothing in Parallel):** Align all hairstyles (`SE`+`NE`, matching mock side-wave framing and unbroken `core_face` opacity behind `head_skin`), all headwear (`0.0%` eye obstruction, eyewear locked `<= 2.0 px` to pupils, `SW`/`NW` mirrors for asymmetric pieces), and all clothing/seasonal outfits via the exact per-bone contract.
4. **Stage 4 — Red/Cyan Anaglyph Mock Diff Gate (Every Phase + Final Combined):**
   - At **each** phase gate (and on the final combined hero `SE` & `NE` renders), render a 5-panel verification strip: **`Approved Mock` | `Composed Rig` | `50/50 Alpha Blend` | `Red/Cyan Anaglyph Diff (Red = Mock, Cyan = Rig)` | `Dark-Skin / Bedtime #141826 Check`**.
   - Inspect directly via `read_file`. Any systematic `> 2–3 px` red/cyan shift on skull contour, eye centers, chin, mouth, hair silhouette, or feet fails the gate and routes exact `(dx, dy, sx, sy)` corrections back to the owning layer before advancing.
5. **Stage 5 — Serial Export, Strict Gates & Live Simulator Parity:**
   - Export once (`export_modular_rig.py --clean`), run strict gates (`verify_modular_rig.py --strict`, `verify_coverage.py --strict`), run static analysis + unit/widget tests + golden updates serially (`concurrency = 1`), rebuild the live simulator app, capture screenshots **off blink frames**, and run a final mock-vs-live-simulator check.

---

## 3. MapleStory Paper-Doll Anatomy & Cranial Anchor Contract

Target canonical **`1:2.15–2.2` chibi proportions** on a single master canvas (**`384×768`**, safe envelope `[24, 24, 336, 720]`, ground foot pivot `(192, 728)`). Full bone coordinates and `z=8..80` stack live in `references/maplestory-rig-and-comfy-pipeline.md`.

### Mandatory Cranial Anchor Lock (Mock-Matched Proportions)
1. **Match the plump chibi head shape (`w/h ~ 1.05`, wider-than-tall) and ear-level eye seat:** Place eyes at the mock's ear-top / mid-cheek height (`y ~ 244` on `head_bbox [84, 120, 300, 326]`, `~55–60%` down from skull top) — neither jammed into the chin nor pushed high into the forehead.
2. **Author serene mock-matched eyes (ZERO bug-eyed white sclera rings):** Fill `85–92%` of the eye aperture with rich warm iris + subtle cream catchlight + curved upper lash; keep sclera minimal and soft so neutral idle characters read calm and cozy, not startled.
3. **Preserve real authored eyebrows on every eye asset:** Keep `browTop` cleanly above the upper lash and clear of bangs occlusion. Never strip, threshold-erase, or crop eyebrows during eye extraction.
4. **Compact chibi face triangle:** Keep tiny soft nose (`y ~ 267`), compact sweet curved mouth (`w ~ 26–28 px`, `y ~ 295`), and soft feathered warm-peach outer-cheek blush (`100%` inside `head_skin_fill`, never bleeding across jaw ink) tightly grouped with balanced spacing above the chin (`y ~ 326`).
5. **Bust portrait viewport (`[44, 44, 296, 296]`):** Always clip `bustViewport` (`c.clipRect(dstRect)`) so torsos never bleed behind portrait card labels.

### Hair × Hat × Eyewear Anchor Lock
- Define explicit cranial anchors per rig: `hatBrimY`, `earSocket`, and `eyeCenterL/R`.
- **Lock eyewear to eyes:** Every glasses, shades, or visor frame must lock its lens centers to `eyeCenterL/R` and track any vertical/horizontal eye adjustment automatically.
- **Crown-hat hair swaps:** When any crown hat equips, swap `hair_front` (`hair_bangs_sides`) → **`hair_hat_under`** (`SE`) and **`hair_hat_under_ne`** (`NE`); swap high buns, ponytails, or tall updos → **`hat_back_tuck`** (`z=10`) so zero hair pokes through the hat crown.

### True Authored Facial Expressions
- Author real expressions that move **eyes + brows + mouth + blush together** (e.g., open, half-lid, happy-arc, closed, surprised, sleepy).
- Never fake expressions by slapping floating emoji, vector sweatdrops, or stickers onto a frozen neutral smile.

### Zero Bare-Chest & Seam-Free Articulation
- Bake a **modesty under-layer** onto the base torso skin so unclothed or open-neck states never show bare-chest cutouts.
- Pair open outerwear (cardigans, coats, unbuttoned jackets) with an **inner top layer** underneath (`top_torso` at `z=34` under `outerwear_torso` at `z=42`).
- Split sleeves and trouser legs along **Dijkstra seams** with **pivot-centered ball-joint caps** so **`±15°` Walk** and **`-104°` Wave** never reveal shoulder, elbow, or hip gaps.
- Keep **`hand_near` strictly above all sleeves** (`z=60 > max clothing sleeve z=53/56`) so cuffed sleeves never swallow the front hand.

---

## 4. Exact Cardinality Rules (2-Way vs 4-Way Isometric Facing)

Choose asset cardinality deliberately before generating a single sprite. Full matrices, mirror-pivot formulas, and occlusion code live in `references/cardinality-and-isometric-grid.md`.

| Asset Class | Cardinality | Rule |
|---|---|---|
| Symmetric character bodies, eyes, tops, pants, coats, footwear | **2 authored + 2 runtime mirror** | Author `SE` (front 3/4) + `NE` (back 3/4); horizontally mirror at runtime around foot pivot `x=192` to derive `SW` and `NW`. |
| Asymmetric wearables & hair (crossbody bags, side-tilted berets, side braids, side clips, asymmetric bows, held props) | **4 explicit (`SE`, `NE`, `SW`, `NW`)** | Mark `asymmetric: true` and ship explicit `sw/` and `nw/` overrides so straps, tilts, clips, and handedness never teleport across the body on turn. |
| Freestanding asymmetric furniture (beds, sofas, desks, bookshelves, counters, lamps, chairs) | **4-way (`SE`, `SW`, `NE`, `NW`)** or **2-way mirrorable (`SE↔SW`, `NE↔NW`)** | Rotate footprint `(w, d) ↔ (d, w)` on 90° turns and maintain exact matching `footAnchorInSpritePx` (`bx, by`) per facing. |
| Strictly radial/symmetric objects (round tables, round rugs, potted plants, floor cushions) | **1-way (`SE`)** or **2-way** | Confirm neutral top-center lighting so orientation changes never conflict with room light direction. |
| Architectural cuts (stairs, railings, archways, half-walls) | **Wall-locked on strict 2:1 iso grid** | Enforce exact **`26.565°` (`dx:dy = 2:1`)** slope; verify collinearity mathematically with a ruler overlay so railings and stair treads are never crooked. |

### Depth Sorting & Occlusion Gate
- Sort standing furniture, characters, and pets by painter order (`(cell.x + 1 <= r.minX) || (cell.y + 1 <= r.minY)` places an actor behind piece `r`).
- Reject every character or pet spawn, wander, and rest cell that fails **`isCellOccluded`** (projected foot/torso inside an in-front standing piece's 12%-inset sprite rect or immediately behind a floor rail/archway cut).

---

## 5. Dynamic 2D Circadian Lighting Standard

Never bake Dawn, Dusk, or Bedtime variants of characters, wardrobes, pets, or non-emissive furniture.

1. **Author neutral `D65` flat daylight albedo:** Use even front-top softbox light, subtle ambient occlusion only, zero baked sunset/night tint, zero directional cast shadows, and zero baked floor shadows.
2. **Preserve shader headroom:** Cap white/cream albedo at **`#FAF6F0` (`RGB ≤ 250`)** (reserve `0.94–1.00` luminance exclusively for eye catchlights), floor dark fills at **`#2E221C`–`#3B2B22` (`RGB ≥ 34`)**, and keep ink outlines warm espresso **`#453B34`** on separate `_line` layers.
3. **Grade in a single-pass runtime fragment shader (`circadian_sprite_lit.frag`):**
   - Apply linear-light **3-stop split-tone grading** (Shadow / Midtone / Highlight) + adaptive shadow-floor toe lift so all skin tones — including Deep Cocoa (`#774C35`) and Rich Espresso (`#654031`) — stay warm and clear `≥ 3.0:1` silhouette contrast on Bedtime **`#141826`**.
   - Evaluate continuous **world-space warm lamp pools (`#F2B872`)** and single-pass **directional alpha-edge silhouette rims** (lamp gold `#F2B872` near emitters, moon silver `#AFC3E8` in shadow) — zero double-draw `saveLayer` hacks.
   - Preserve un-dimmed eye catchlights, shifting `#FBF1DE` (Day) → **`#F2B872`** (Bedtime).
   - Output clean **premultiplied alpha** with edge decontamination so zero white fringes appear on `#141826`.
4. **Emit dedicated night art only for active emitters:** Lamps (`on`/`off` + `LampGlowSpec`), animated candle/fireplace flames (4–8 fps), and room architectural back plates/windows.

---

## 6. 12 fps Split-Clock Animation Standard

Match the crisp hand-illustrated feel of cozy 2D games (*Tsuki's Odyssey*):

- **Split the two clocks:** Run spatial translation, camera pan/zoom, physics springs, and HUD motion at native **`60/120 Hz`**, while stepping drawn character and pet cel/pose animation at **`12 fps` (`83.33 ms` per step)**.
- **Drive walk cels from distance traveled, never raw elapsed time:** Select frame index via `floor(distanceTraveled / (stride / 4)) % 4` so feet never ice-skate across floor tiles at any movement speed.
- **Animate botanicals with multi-leaf pivot sway:** Segment foliage into layered leaf/stem sprites around stem base pivots with staggered phase offsets rather than skewing a single static plant bitmap.
- **Honor `ReduceMotionScope`:** Provide clean static keyframe poses (neutral standing / resting pose, `0.10 s` linear circadian crossfade, zero ambient sway) whenever reduced motion is enabled.

---

## 7. Third-Party Tools & MCP Integration Rules

Use each tool strictly within its production boundary (exact parameters and commands in `references/maplestory-rig-and-comfy-pipeline.md`):

| Tool / MCP | Scope & Concrete Usage | Hard Boundary |
|---|---|---|
| **Comfy Cloud (`comfy-cloud`)** | `search_models`, `upload_file`, `submit_workflow`, `submit_batch`, `get_job_status`, `get_output`. Dual-ref `qwen_image_edit_2511_int8_convrot.safetensors` + `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` for modular parts/faces/expressions; Flux.1 Kontext Dev + `ligne_claire_f1d` (0.55) & `game_assets_v3` (0.60) for hero/style anchors and furniture. | **Main session only** (`policy_guard.py` blocks subagents from spend-capable MCPs). |
| **Paper Design (`paper`)** | `get_children`, `find_nodes`, `get_screenshot`, `update_styles`, `write_html`, `create_artboard`, `finish_working_on_nodes` for canon mockups, wardrobe boards, and visual diffs. | Keep every embedded image **`<= 22 KB`**. Delegate Paper work only via `invoke_subagent(TypeName="self")` — never native `/swarm` workers (which lack `paper` MCP). |
| **Rive (`rive`, `rive-editor`) & LottieFiles (`lottiefiles`)** | Primary character rigging/animation engine (`rive-2d-character-animation` skill: RML CLI + live Rive.app MCP + Nano Banana 3 isolated assets + ViewModel Data Binding) AND interactive UI chrome / micro-motion badges (`riv_inspect`, `riv_preflight`, `riv_lint`). | Use `rive-2d-character-animation` for all 2D characters; reserve Comfy Cloud + 2:1 iso grid recipes in this skill for room plates, furniture, and architectural cuts. |
| **External 2D Craft & Build CLI** | **Spine 2D / Live2D Cubism** (rigging/anchor design standards); **Aseprite / TexturePacker / `cwebp -m 6`** (tight `cropRect` WebP packing); **OpenCV / SciPy / Pillow** (pure-pixel extraction/segmentation/unmixing only); **Flutter Impeller GLSL (`impellerc`)** (`circadian_sprite_lit.frag`); **`xcrun simctl` / Playwright** (live simulator/browser QA captures). | Never draw art with Pillow/Canvas; never skip tight `cropRect` WebP compression or live rendered capture. |

---

## 8. Mandatory Visual QA Ship Gate (NEVER Ship Blind!)

Inspect rendered visual evidence before declaring any character part, furniture sprite, architectural plate, or shader change done. Run all six checks:

1. **1:1 Canon Mock Diff (Side-by-Side + 50/50 Blend + Red/Cyan Anaglyph):** Place new renders side-by-side AND overlaid (`Red = Approved Mock`, `Cyan = Composed Rig`) at 1:1 scale against approved `SE` & `NE` mocks with horizontal anchor lines (`skullTop`, `browTop`, `eyeAnchor`, `mouthAnchor`, `chin`, `footPivot`) and, for architecture, exact `2:1` (`26.565°`) isometric slope rails. Reject any systematic `> 2–3 px` silhouette or landmark drift.
2. **Day + Bedtime Halo Check:** Composite sprites over **Day `#FAF6F0`** and **Bedtime `#141826`**; reject any white/gray premultiplied alpha fringe, baked floor shadow, or crushed silhouette (`< 3.0:1` contrast).
3. **Multi-Skin Fringe Check:** Test every tintable part and modular seam across both **Canonical Ivory (`#F5DFCC`)** and **Deep Cocoa (`#774C35`)** (plus Rich Espresso `#654031`) to catch skin-color bleed, brow loss, or cheek-blush overflow.
4. **Articulation Joint Stress Test:** Render **Neutral (`0°`)**, **Walk (`±15°` legs/arms)**, and **Wave (`-104°` arm)**; reject any shoulder/elbow/hip seam gap, bare-chest leak, or sleeve clipping over `hand_near`.
5. **Hair × Hat × Eyewear Matrix:** Render tall hair, bangs, crown hats, side-tilted hats, and eyewear in both `SE` and `NE` (plus `SW`/`NW` for asymmetric items); verify `hair_hat_under`, `hat_back_tuck`, and `eyeCenterL/R` lens alignment.
6. **Live Zoomed-In Simulator / Rendered Capture:** Capture a real zoomed-in screenshot via **`xcrun simctl io booted screenshot`** (iOS) or **Playwright** (web) inside the actual runtime engine with circadian shader active; inspect pixels directly before shipping.
