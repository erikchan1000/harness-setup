# MapleStory Modular Rig, Comfy Cloud & Third-Party Toolchain Reference

Canonical coordinates, z-order layers, Comfy Cloud / Paper / Rive / LottieFiles / CLI workflows, pure-pixel extraction techniques, and production failure modes for 2D characters, pets, and isometric objects.

---

## 1. Canonical `384×768` Modular Rig Specification

### 1.1 Canvas, Envelope & Proportions
- **Proportions:** `1:2.15–2.2` chibi head-to-body ratio (plump wider-than-tall chibi head `w/h ~ 1.05`, cozy short neck, preserved feminine bust contour on female torso, sturdier chibi legs).
- **Master Canvas:** `384 × 768 px` (all parts share one unified coordinate space, packed tightly on disk via `cropRect: [x, y, w, h]`).
- **Safe Envelope:** `[24, 24, 336, 720]` (24 px safety margin against rotation clipping; boot soles land at `y ~ 736`, crown/hat top `>= 40`).
- **Ground Foot Pivot:** `(192, 728)` — also the horizontal mirror axis (`x = 192`).
- **Bust Portrait Viewport:** `[44, 44, 296, 296]` (clipped strictly via `c.clipRect(dstRect)`).
- **Runtime Reference Scale:** `referenceHeightPt = 60.0`, `stridePt = 27.0`, `celFps = 12` (`83.33 ms` step).

### 1.2 Cranial Anchor Contract (Mock-Aligned Spec)
Default anchors on `384×768` (`SE` 3/4 view):
- **`head_bbox` (`SE`):** `[84, 120, 300, 326]` (`216 × 206`, `w/h = 1.05`, `chin_y = 326`, cozy neck `326..342`, `ear_bbox = [86, 232, 118, 290]`).
- **`head_bbox` (`NE`):** `[88, 120, 296, 326]` centered strictly at `x = 192` (`ear_bbox = [244, 232, 274, 290]`). Always verify `NE` head Y independently from `SE` before applying head transforms so `NE` never buries into the neck.
- **`eyeAnchor`:** `(222, 244)` — **`eyeCenterL = (184, 246)`**, **`eyeCenterR = (259, 242)`** at ear-top / mid-cheek level (`brow_y ~ 206`).
- **`nose_xy`:** `(228, 267)` — tiny soft warm shadow dot.
- **`mouthAnchor`:** `(222, 295)` — compact sweet curved smile (`w ~ 28 px`) tucked closely below nose.
- **Required per-rig cranial locks:**
  - `browTop`: strictly above upper lash arc and clear of bangs occlusion; **never** strip brows when segmenting eyes.
  - `cheek_blush` (`z=69`): soft feathered warm peach ovals at `L=(178, 280)` / `R=(271, 273)`, 100% inside the `head_skin` (`z=68`) cheek silhouette (`blushAdapt: true`).
  - `eyeCenterL/R`: exact left/right pupil center coordinates; every eyewear frame (`z=78`) locks its lens centers within `<= 2.0 px` of `eyeCenterL/R`.
  - `hatBrimY` (`~148`) & `earSocket`: controls crown hat vertical seat (`z=80`, `0.0%` eye obstruction) and hair tuck swap (`hair_hat_under` / `hair_hat_under_ne` at `z=76`, `hat_back_tuck` at `z=10`).

### 1.3 Bone Hierarchy & Pivots (`384×768` Space)

| Bone | Parent | Pivot `(x, y)` | Notes |
|---|---|---|---|
| `hips` | `null` | `(192, 540)` | Root pelvis translation/bob |
| `torso` | `hips` | `(192, 512)` | Upper torso & breathing (preserves female bust contour) |
| `head` | `torso` | `(192, 332)` | Lowered cozy neck pivot; keeps `headSx = 1.0` across body shapes |
| `arm_near` | `torso` | `(128, 388)` | Front shoulder ball-joint cap center |
| `forearm_near` | `arm_near` | `(104, 466)` | Front elbow pivot |
| `hand_near` | `forearm_near` | `(91, 527)` | Drawn at `z=60`, strictly above all sleeves |
| `arm_far` | `torso` | `(254, 388)` | Far shoulder; rotates to `-104°` on Wave |
| `forearm_far` | `arm_far` | `(276, 466)` | Far elbow |
| `hand_far` | `forearm_far` | `(287, 527)` | Supports `hand_far_wave_open` swap |
| `skirt` | `hips` | `(192, 536)` | Secondary sway |
| `leg_near` / `foot_near` | `hips` / `leg_near` | `(157, 566)` / `(157, 673)` | Walk swing `±15°` |
| `leg_far` / `foot_far` | `hips` / `leg_far` | `(225, 566)` / `(225, 673)` | Counter-phase walk swing `±15°` |

### 1.4 Canonical Z-Order Stack (`z=8..80`)

| `z` | Parts | Bone | Contract |
|---|---|---|---|
| `8–9` | `hat_back`, `head_wrap_back` | `head` | Back brim/wrap behind hair |
| `10` | `hair_back` / `hat_back_tuck` | `head` | Swap tall updos to `hat_back_tuck` when crown hat active |
| `12` | `outerwear_back_drape` | `torso` | Coat back tails behind far arm |
| `14–15` | `arm_far`, `forearm_far` | `arm_far` / `forearm_far` | Far limb skin |
| `16–17` | `top_sleeve_far`, `outer_sleeve_far` / `one_piece_sleeve_far` | `arm_far` | Far clothing sleeves |
| `20` | `hand_far`, `hand_far_wave_open` | `hand_far` | Far hand above far sleeve |
| `22–28` | `leg_far` (22), `bottoms_leg_far` (23–24), `leg_near`/`footwear_far` (25), `bottoms_leg_near` (26–27), `footwear_near` (28) | `leg_*` / `foot_*` | Interleaved far→near legs & footwear |
| `30` | `torso_hips_skin` | `torso` | Includes baked modesty under-layer |
| `32–38` | `bottoms_pelvis` (32), `top_torso` (34), `skirt`/`one_piece_skirt` (36), `one_piece_torso` (38) | `hips`/`torso`/`skirt` | Inner top stays visible under open outerwear |
| `40–48` | `belt` (40), `outerwear_torso` (42), `outerwear_coat_tail` (44), `bag` (46), `neck_accessory` (48) | `hips`/`torso` | Asymmetric bags carry `sw`/`nw` overrides |
| `50–53` | `arm_near` (50), `forearm_near` (51), `top_sleeve_near` (52), `outer_sleeve_near` / `one_piece_sleeve_near` (53) | `arm_near` / `forearm_near` | Near arm + sleeves (max clothing sleeve `z <= 56`) |
| `60` | **`hand_near`** | `hand_near` | **Strictly above all sleeves (`60 > 56`)** |
| `68–70` | `head_skin` (68), `cheek_blush` (69), `face_nose_mouth` (70) | `head` | Base head + blush + mouth |
| `72` | `eyes` (`open`, `half_lid`, `happy_arc`, `closed`) OR `expressions/<id>/se/overlay` | `head` | Active expression overlay replaces default `eyes` + `face_nose_mouth` + `cheek_blush` while staying strictly below bangs (`76`), eyewear (`78`), and hats (`80`) |
| `74` | `facial_hair` | `head` | Below bangs, above mouth |
| `75–76` | `hair_crown` (75), `hair_bangs_sides` / `hair_hat_under` / `hair_hat_under_ne` / `hair_ne` (76) | `head` | Crown hat swaps bangs → `hair_hat_under` (`SE`+`NE`) |
| `78–80` | `eyewear` (78), `hair_accent_front`/`head_wrap_front` (79), `hat_front` (80) | `head` | Eyewear locked to `eyeCenterL/R`; hats on top |

---

## 2. Third-Party Tools & MCP Playbook

### 2.1 Comfy Cloud MCP (`comfy-cloud`) — Main Session Only
`policy_guard.py` restricts `comfy-cloud` (spend-capable) to the **main session**. Never ask subagents to call `comfy-cloud` tools directly.

**Standard Tool Flow:**
1. `search_models` — confirm exact checkpoint & LoRA filenames available on the worker.
2. `upload_file` — upload locked mannequin (`SE`/`NE` base) and style reference sheet.
3. `submit_workflow` (single hero) or `submit_batch` (wardrobe/furniture sweeps) — pass deterministic seed, explicit `D65` lighting guardrails, and exact canvas dimensions.
4. `get_job_status` / `wait_for_job` → `get_output` — download PNGs locally for pure-pixel extraction and QA.

**Model Selection & Reference-Image Pairing Matrix (Live-Verified Comfy Cloud Slugs):**

| Asset Task | Model + LoRAs | Sampler / CFG | `image1` (Structure Lock) | `image2` (Style / Identity Anchor) |
|---|---|---|---|---|
| **Hero character mocks, pets, new isometric rooms & flagship furniture** | `flux1-dev-kontext_fp8_scaled.safetensors` + **`ligne_claire_f1d.safetensors` (`0.55`)** + **`game_assets_v3.safetensors` (`0.60`)** (`owned_by_user`) | `20 steps`, `cfg=1.0`, `euler`/`simple` (*no negative prompt — state exclusions positively*) | Approved style/composition guide (or silhouette layout) | Approved brand hero anchor (`partner2_se_idle`, `plate_empty`) |
| **Pixel-locked modular heads, hero faces, eyes, expressions, hair, hats, wardrobe** | `qwen_image_edit_2511_int8_convrot.safetensors` (or `fp8mixed`) + **`Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors`** | `4 steps`, `cfg=1.0`, `euler`/`simple`, `ModelSamplingAuraFlow(3.1)`, `CFGNorm(1.0)` | Exact locked `384×768` mannequin or `256×256→512×512` bald head crop | Exact approved mock head crop (`partner2_se_idle` / `partner1_se_idle`) or material swatch |
| **Isolated isometric decor props matching existing room** | `qwen_image_edit_2511_int8_convrot.safetensors` + 4-step Lightning LoRA (or Flux Kontext + custom LoRAs) | `4 steps`, `cfg=1.0` (Qwen) / `20 steps` (Flux) | Approved single-object style ref (`ref_furniture_style_512.png`) on pure `#FFFFFF` | *(optional)* 2:1 isometric silhouette/layout guide |
| **Architectural plate fixes (e.g., straight stair railing)** | `qwen_image_edit_2511_int8_convrot.safetensors` + 4-step Lightning LoRA | `4 steps`, `cfg=1.0` | Exact 2x crop of the Day plate (`ref_stair_day_600.png`) | *(optional)* clean geometry guide |
| **Pixel-locked Bedtime plate relight (Day fix → Bedtime plate)** | `qwen_image_edit_2511_int8_convrot.safetensors` + 4-step Lightning LoRA | `4 steps`, `cfg=1.0` | **Original Bedtime plate crop** (locks exact twilight wall/wood colors!) | **Verified straightened Day crop** (transfers ONLY the fixed geometry!) |

**Mandatory Prompt Consistency Structure (Every Job Must Include All 5 Clauses):**
1. **Strict Scope Lock:** State explicitly what changes and what stays 100% untouched (*"Edit ONLY the facial expression / stair handrail; keep head silhouette, bald peach skin tone, ear, neck, and solid white `#FFFFFF` background 100% unchanged"*).
2. **Exact Style & Ink Lock:** Name the exact storybook medium and ink color (*"Tsuki's Odyssey / MapleStory cozy storybook watercolor gouache shading, clean warm dark brown `#453B34` ink outlines"*).
3. **Neutral `D65` Lighting Lock:** Append *"flat even soft neutral daylight studio lighting, D65 balanced neutral white light, clean unlit cel-shaded albedo, subtle ambient occlusion only, zero ground/cast shadow"* (except when explicitly relighting a Bedtime architectural plate).
4. **Canonical Geometry / Perspective Lock:** Specify `2:1 isometric SE three-quarter perspective` for objects, or exact eye/brow/mouth framing (`ear-top mid-cheek height, 85–92% warm iris fill, minimal sclera`) for characters.
5. **Explicit Negative Lock (Qwen Edit):** Always include `"hair, bangs, wig, hat, emoji stickers, floating symbols, bug eyes, large white sclera ring, cast shadow, checkered background, dramatic lighting, rim light, 3d render, photorealistic, text, watermark"` (trimmed to the exact task).

**Pre-Batch Discipline:**
- Verify exact server-side filenames via `search_models` before submitting a batch (never assume a filename from memory).
- Submit **1 smoke-test job** (`wait_for_job` → `get_output` → inspect via `read_file`) to confirm prompt adherence, framing, and background cleanliness before launching a 10–20 item sweep.
- When `image1` is `512×512`–`600×600`, use `FluxKontextImageScale` (`~1024×1024` latent) for razor-sharp ink, then downscale back with `LANCZOS` after phase-correlation alignment check (`dx, dy <= 0.25 px`).

**Automated Pre-Ingest QA Thresholds (Run Before Committing Assets):**
- Neutral swatch cast check: `|mean(R) - mean(B)| / 255 <= 0.06`
- Crushed-black ceiling: `< 0.5%` opaque non-ink pixels with `luma < 0.08`
- Clipped-white ceiling (non-eye layers): `< 0.5%` opaque pixels with `min(R,G,B) > 0.98`
- Alpha floor-shadow hygiene: zero semi-transparent (`0 < a < 0.35`) pixels below `footAnchor.y + 4 px`

### 2.2 Paper Design MCP (`paper`)
Use `paper` for canon visual boards, wardrobe matrices, and side-by-side QA comparisons:
- **Core tools:** `get_children`, `find_nodes`, `get_screenshot`, `update_styles`, `write_html`, `create_artboard`, `finish_working_on_nodes`.
- **Payload hygiene:** Keep every embedded base64/data-URI image **`<= 22 KB`** (compress QA crops with `cwebp` or resize cleanly before calling `write_html`).
- **Subagent routing rule:** When delegating Paper board updates, always use `invoke_subagent(TypeName="self")` (which inherits `paper` MCP). Never delegate Paper tasks to native `/swarm` workers, which do not have `paper` MCP access.

### 2.3 Rive MCP (`rive`) & LottieFiles MCP (`lottiefiles`)
Maintain a strict architectural boundary between UI micro-motion and illustrated game actors:
- **Use `rive`** (`riv_inspect`, `riv_preflight`, `riv_lint`, `riv_render_gif`, `riv_visual_diff`) and **`lottiefiles`** (`search_animations`) for **interactive UI chrome**: animated buttons, empty-state icons, streak badges, celebratory confetti, loading spinners, and state-machine HUD widgets.
- **Do NOT use Rive/Lottie vectors** to replace Comfy Cloud raster art + 12 fps drawn cel / Option C modular rigs for characters, pets, or isometric furniture. Vector rigging strips gouache texture and breaks single-pass circadian sprite grading.

### 2.4 External 2D Craft & Build Toolchain
- **Spine 2D / Live2D Cubism (Design Standards):** Treat Spine's slot/attachment/tint-black (`RGBA2`) model and Live2D's cranial anchor + eye-highlight isolation model as the architectural gold standard for modular rigging and split-tone sprite lighting.
- **Aseprite / TexturePacker / `cwebp` (`method=6`):** Pack every sliced modular part as a tight-bounded WebP (`cwebp -q 90 -m 6` or lossless `-lossless -m 6` for `_line` ink layers) paired with its `cropRect` in `rig_manifest.json`.
- **OpenCV / SciPy / Pillow (Pure-Pixel Extraction Only):**
  - *Closed-ink topological segmentation:* Flood-fill / connected components bounded by `#453B34` ink contours to separate garment fill from mannequin skin cleanly.
  - *Color/alpha unmixing:* Solve foreground RGB from matted edge pixels (`C_obs = a * C_fg + (1 - a) * C_bg`) to eliminate white or mannequin-skin edge halos on `#141826`.
  - *Dijkstra minimum-energy seam splitting:* Route sleeve-to-torso and leg-to-pelvis cuts through lowest-gradient pixels (`scipy.sparse.csgraph.dijkstra` / OpenCV distance transforms) instead of straight horizontal razor lines.
  - *Pivot-centered ball-joint caps:* Extend the proximal end of each sliced sleeve/leg with a radius-matched rounded cap sampled strictly from adjacent garment pixels around the shoulder/hip pivot so `±15°` Walk and `-104°` Wave never crack open.
  - *Never* call `ImageDraw` to synthesize anatomy, ink, or shading.
- **Flutter Impeller GLSL (`impellerc`):** Compile `circadian_sprite_lit.frag` (`#version 460 core`, `#include <flutter/runtime_effect.glsl>`) for single-pass 3-stop split-tone grading, world-space `#F2B872` lamp pool, directional alpha-edge rim, `#F2B872` catchlight preservation, and premultiplied output (`ui.ImageFilter.shader` = 1 `saveLayer`, 1 rig draw call).
- **Live Rendered Visual QA (`xcrun simctl` / Playwright):** Capture real runtime frames on iOS Simulator (`xcrun simctl io booted screenshot /tmp/qa.png`) or headless browser (Playwright) under both Day `#FAF6F0` and Bedtime `#141826` before approving any PR.

---

## 3. Red/Cyan Anaglyph Mock-Diff Protocol (Mandatory Gate Recipe)

At every phase gate (Phase 1 Base Body+Head, Phase 2 Face+Eyes+Expressions, Phase 3 Combined Hero `SE` & `NE`), compare the composed rig against the approved mock scaled onto the exact `384×768` canvas:

```python
# Red channel = composed luminance, Green+Blue = mock luminance
# Exact matching ink renders dark neutral gray; mock-only ink shows RED, rig-only ink shows CYAN.
a = np.array(mock_on_cream, dtype=np.float32)
b = np.array(rig_on_cream, dtype=np.float32)
la = 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
lb = 0.299 * b[:, :, 0] + 0.587 * b[:, :, 1] + 0.114 * b[:, :, 2]
anaglyph = np.stack([lb, la, la], axis=-1).clip(0, 255).astype(np.uint8)
```

Ship only when:
- Head silhouette, chin, ear, eyes, eyebrows, nose, mouth, shoulders, hands, and feet show **<= 2–3 px** red/cyan divergence on both `SE` and `NE` hero anaglyphs.
- Full-body silhouette `w/h` aspect matches the approved mock within `<= 3%` (e.g., hair waves don't flare excessively wider than the mock).
- Live simulator captures are taken **off blink frames** (avoiding deterministic `t ≈ 4.0 s` `half_lid` frames) and visually compared side-by-side against the approved mocks.

---

## 4. Common Agent Failure Modes & Prevention

| Failure Mode | Symptom | Root Cause | Prevention Rule |
|---|---|---|---|
| **Base-Body-First Violation** | Fixing eyes/hair still looks "off" vs mock | Agent tweaked eyes/hats on a skinny tall-egg base body instead of fixing base proportions first | Always execute **Gen → Mock → Base Body+Head Alignment → Eyes/Expressions → Hair/Hats/Clothing → Anaglyph Mock Diff** in strict order |
| **Bug-Eyed White Sclera Ring** | Neutral idle face looks startled/staring vs cozy mock | Hero eyes authored as tall circles with thick white sclera ring around iris | Author serene mock-matched almond/oval eyes (`85–92%` warm iris fill, minimal sclera) via dual-ref Comfy Qwen Edit against approved mocks |
| **NE vs SE Head Y Drift** | Back-view (`NE`) head buries into shoulders or floats | Blindly applied `SE` `dy` to `NE` when original `NE` art sat at a different Y | Measure `SE` and `NE` head bboxes independently in `canonical_proportion_spec.json` (`head` vs `head_ne`) |
| **Procedural Art Slop** | Plastic vector eyes, geometric ovals, jagged synthetic bangs | Agent drew parts with Pillow `ImageDraw` or SVG primitives | Hard Rule #1: generate all art on Comfy Cloud; pure-pixel extraction only |
| **Squished Low-Face Syndrome** | Giant forehead, features jammed into chin | Eyes placed in lower third (`> 60%` down head) | Lock `eyeAnchor` at `52–56%` from skull top; verify with canon ruler overlay |
| **Missing Eyebrows** | Creepy browless stare on certain eye styles | Extraction crop clipped above upper lashes | Always preserve `browTop` inside eye layer; check on canon ruler |
| **Sticker Expressions** | Floating heart/sweatdrop over frozen neutral smile | Agent overlaid an icon instead of authoring facial pose | Author real eye + brow + mouth + blush cel swaps |
| **Hat-Hair Poke-Through** | Tall bun or bangs clip straight through beanie/beret | Missing `hair_hat_under` (`SE`+`NE`) or `hat_back_tuck` | Verify full Hair × Hat × Eyewear QA matrix before shipping |
| **Floating Eyewear** | Glasses sit on forehead or nose tip | Eyewear not locked to `eyeCenterL/R` | Bind lens centers to `eyeCenterL/R` anchor coordinates |
| **Bare-Chest / Joint Gaps** | Skin flashes at open jacket or shoulder splits at `-104°` Wave | Missing modesty under-layer, missing inner top, or straight-line sleeve cut | Bake modesty layer; keep `top_torso` (`z=34`) under outerwear; use Dijkstra cuts + ball-joint caps |
| **Sleeve Swallows Hand** | Front hand vanishes inside coat cuff | `hand_near` z-order below sleeve | Lock `hand_near` at `z=60` (`> max sleeve z=53/56`) |
| **Teleporting Bag / Beret** | Strap flips shoulders when turning `SE → SW` | Asymmetric item mirrored at runtime | Mark `asymmetric: true` and ship all 4 facings (`SE`, `NE`, `SW`, `NW`) |
| **Crooked Stairs / Railings** | Architectural cut drifts off room floor grid | Generated at `30°` or warped perspective instead of `2:1` | Enforce `26.565°` (`dx:dy = 2:1`) and verify with ruler overlay |
| **White Halo on Bedtime `#141826`** | Chalky white outline around character/furniture at night | Un-decontaminated background matte or wrong premultiplication | Color-unmix edges during extraction; emit premultiplied RGBA from shader; inspect on `#141826` |
| **Deep Skin Crushed at Bedtime** | Deep Cocoa / Rich Espresso vanishes into night wall | Naive RGB multiply (`brightness(0.68)`) without shadow-floor lift or rim | Use linear-light 3-stop split-tone + adaptive toe lift + directional alpha-edge rim (`>= 3.0:1` contrast) |
