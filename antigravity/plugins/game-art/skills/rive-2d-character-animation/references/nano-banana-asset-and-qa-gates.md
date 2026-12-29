# Nano Banana 3 Asset Pipeline & Automated Gates 1–7

Reference for `rive-2d-character-animation`. Encodes the proven Nano Banana 3 (`image-generator`) asset workflow and every automated check derived from real defects caught in live Rive play-testing.

---

## 1. Nano Banana 3 (`image-generator`) Asset Rules

### Why Nano Banana 3 Replaces Comfy Cloud Qwen & Cookie-Cutter Slicing
- **Comfy Cloud Qwen** drifts chibi silhouettes into adult proportions, inflates hair crowns (`+50 px`), and hits subgraph colon-key serializer issues.
- **Cookie-cutter slicing** garments off dressed illustrations destroys seams, clips hems/shoulders, and leaves torn edges or missing chunks.
- **Nano Banana 3 (`image-generator`)** produces studio-grade storybook watercolor/gouache linework (`#45342A`), accurate cozy anatomy, and crisp garment details in ~30–40 seconds per parallel subagent.

### The 2-Step Fitted-On-Character → Dual-Ref Isolated-on-`#FFFFFF` Pattern (Mandatory for Contoured Parts)
Generating a beret, hair piece, scarf, or top floating alone on white forces the model to guess the target head/neck/bust curvature—producing floating gaps (e.g., right-temple beret daylight wedges). Always run a **2-generation lock** (via `image-generator` for small passes, or `tools/rive-pilot/shared/generate_nb3_wardrobe.py` calling `models/gemini-nano-banana-3` directly for 50–200+ item rollouts):

1. **Export exact pixel crop from the live rig:**
   - Hats / Hair: `400×400` crop centered on the hatless head (e.g., `(100, 20, 500, 420)` on `600×800`).
   - Scarves / Collars: `320×320` crop centered on neck/shoulders (e.g., `(140, 200, 460, 520)`).
   - Bust / Tops / Outerwear: crop centered on locked bare/tee torso mannequin (`a1IQM` Col 2/3 or `(100, 280, 500, 680)`).
2. **Generation 1 (Fitted directly on target character crop — `[char_ref_crop, canonical_png]`):**
   - Pass the exact character crop (Image 1) + approved style/closet garment reference (Image 2: `p-F-0` item PNG and/or locked hero mock).
   - Instruct Nano Banana 3 to keep the character's head/face/body pixels unchanged and paint the garment **fitted snugly with ZERO air gaps**, preserving exact `genderFit` (`female` gentle bust contour & tapered waist on Mina vs straight boxy `unisex_flat` on Theo/unisex items).
3. **Generation 2 (Dual-Ref Isolated on pure flat `#FFFFFF` — `[fitted_im, canonical_png]`):**
   - **CRITICAL — Pass BOTH Image 1 (`fitted_im`) AND Image 2 (`canonical_png`) into Step 2!** Passing only `fitted_im` causes the model to accidentally erase built-in layers of 2-in-1 garments (e.g., stripping the cream ruffle collar and peplum hem off `academia_corduroy_waistcoat`, or stripping blush blouse layers off `coquette_pearl_button_vest`).
   - Instruct Step 2 to stay pixel-for-pixel spatially locked to Image 1 while keeping **EVERY** part of the canonical garment shown in Image 2 (built-in collars, blouse sleeves, peplum hems, capelets, trim) and removing ONLY the character's head, hair, neck, bare skin, hands, shorts/skirt, legs, and any separate base under-tee that is NOT part of Image 2.
   - Because Generation 2 inherits Generation 1's exact crop coordinate space, downscaling from `1024×1024` back to the crop size gives **sub-pixel registration** with zero guesswork.

### Slot-Aware Prompt Branching & Batch Rollout Rules (`generate_nb3_wardrobe.py`)
- **Distinguish headwear sub-types carefully:** Check BOTH `item_id` AND `display_name` when detecting eyewear vs hats (e.g. `pinkpop_aqua_star_shades` = *"Star Shades Fuzzy Hat"* has `"hat"` only in `display_name`, NOT `item_id`!), and branch separately for hair accessories (`bow`, `clips`, `headband`, `headphones`).
- **Distinguish accessory anchors:** Waist/belt clips (`belt`, `thermos_clip`) vs crossbody (`bag`, `satchel`, `sling`) vs neck/collar (`scarf`, `choker`, `pendant`, `ribbon`, `bow_tie`, `chains`).
- **Never hardcode one dress's sleeve style in `one_piece`** — match the canonical Image 2 neckline/straps/sleeves/hem generically.
- **Direct AI Studio API Batch Safety:** Read `GEMINI_API_KEY` from an external `chmod 600` env file outside the git repo (`~/.config/luvli/ai_studio.env` — NEVER print, echo, log, or commit the key). Always run a **1-pair canary + `read_file` visual inspection FIRST** per wave before launching `--workers 5`. Auto-skip existing outputs, and **abort immediately on HTTP `402` (prepayment credits depleted)** without retrying or on 3 consecutive `429`/`503` errors.

### Pure-Pixel Registration & Halo Decontamination
1. Flood-fill/alpha-key pure `#FFFFFF` exterior (never threshold-destroy pale cream interiors!).
2. Decontaminate semi-transparent edge pixels against dark Bedtime background **`#141826`** (`light_rim_pixels == 0`).
3. When a snugger garment or extended limb exceeds the old `rig_metrics.json` rect, **expand/shift `rect` and `center` in `rig_metrics.json`** (and sync the updated node transform live) rather than clipping pixels!
4. **Exception (pure-pixel deterministic extension):** For uniform opaque dark tights (`leg_near`, `leg_far`) that must lock sub-pixel-exact to existing calves while reaching hip pivots and clearing ankle boot-collar rims, deterministic Python canvas extension + matched tights gradient/grain beats image generation.

---

## 2. Complete 7-Gate Automated QA Matrix

Every defect caught manually during live play-testing is encoded below as a hard automated gate:

| Gate | Tool / Script | Hard Pass Criteria (0 P0 / 0 P1) |
|---|---|---|
| **Gate 1 — Asset Hygiene, Fit & Skin Sync** | `verify_assets.py --require-bare-arms` + `scripts/check_rive_character_gates.py --check-assets` | `pieces=1`, `specks=0`, `holes=0`, `light_rim_px=0` on `#141826`; **`gate_skin_tone_sync()` PASS** (face `head_skin` and all bare body/arm/hand sprites synced to canonical alive tone within `<= 1.0–2.0` RGB); `12/12` solid top wrist rows on all hands; `0 px` bare-arm poke outside all sleeves; **`0 px` hat-to-hair air gap** across left temple, crown, and right temple while clearing bangs V-part apex across `HatBone ±2.5°`; **unclipped hair** (complete rounded crown, `0` ear-cutout pale slivers, `0` double/extra face outlines); full upper thighs reaching hip pivots + clean tapered ankles (no baked boot-collar tabs). |
| **Gate 2 — RML Schema, Uniqueness & Mesh Math** | `build_scene.py` + `rive --verify` + `rive inspect --summary` + `scripts/check_rive_character_gates.py --check-rig` | `0 errors, 0 warnings`, `"problems": []`, zero `states-overlap`, zero duplicate `Image`/`Bone` nodes (`1 HeadSkin`, `1 HairFront`, `0 HairBack`/`HairBackBone`), `n_verts <= 128` (or valid ULEB128), **`0` negative-area LBS inverted triangles** on `LegNear`, `LegFar`, `Skirt`, `TorsoHipsSkin`, `OuterSleeve*`, `Arm*Skin` across peak poses (with tightened `SLEEVE_BAND` `48–50 px`), **`wb_err == 0.00 px`** on waist-pinned `SkirtMesh` (`SkirtBone` parented to `Torso`). |
| **Gate 3 — Live Rive.app Sync & Structure** | `sync_to_rive_editor.py` (`check_rest_pose` Design-mode guard + `sync_slot_canvases()`) | Live `<Char>SE` matches `scene.rml` draw order 1:1 (including padded `slotCanvases` mesh boxes, bare arms, leg meshes, waist-pinned skirt/torso-hips meshes, fitted hat transform), `validate_structure: valid, 0 violations`, all 7 `simulateStateMachine` scenarios (`walk`, `sit-sleep`, `sleep-from-idle`, `walk-to-sleep`, `wave-to-sleep`, `wave`, `happy`) + all expressions PASS. |
| **Gate 4 — Multi-Pose Live-vs-CLI Parity** | Native `600×800` live capture vs `rive` CLI render | `mean_channel_diff < 0.5 / 255` on `Idle` (and spot-check `SitDown f12`, `Sit`, `Sleep` when verifying live mesh sync). |
| **Gate 5 — Numeric Motion & Restraint** | `gate5_clips.py` + `scripts/check_rive_character_gates.py --check-clips` | `HairBackBone` absent (`0°` static hair); `Walk` shoulder swing `<= ±10°`; **`Walk` `ScarfBone.dRot == 0.0°` (static scarf)**; `Walk`/`Idle` `Head.dRot <= ±1.5°`; **`Happy` `ArmNear` front-facing (never twisted backward behind back), `HandNear/HandFar == 0.0°`, zero `wave_open` blob swap in `Happy` or `Wave`**; `SitDown`/`StandUp` peak knee bend `<= +58°` (grounded crouch, no mid-air float); max joint angular velocity `<= 25°/f` (zero teleport pops); exact loop wraps (`v(end) == v(0)`); `0 px` `Sit`/`Sleep` skirt-to-shadow daylight gap. |
| **Gate 6 — Triple-Locked `Sleep` Closed Eyes** | Headless Rive CLI / WASM iris-pixel probe | `iris_px == 0` on standalone `Sleep` (`f0/f90/f179`), `Idle->SitDown->Sleep` (eyes OPEN through `SitDown`, `3f half`, strictly `0` blinks across `f30..f240`), `Sit->Sleep`, `Walk->Sleep`, `Wave->Sleep`; instant reopen (`iris_px > 100`) on `isSleeping = false`; 2-4-2 `BlinkLoop` intact. |
| **Gate 7 — 4-Shard Visual & `0.2x` Slow-Mo MP4 QA** | 4 parallel cold-start reviewers (`read_file` on PNGs + `0.2x` MP4s) | **Always render `0.2x` slow-mo MP4s** (`idle_blink`, `wave`, `walk`, `happy`, `sit`, `sleep`, `sitdown`, `standup`) because `read_file` samples MP4s at 1 fps! Plus 2f `SitDown`/`StandUp` zoomed leg+waist strip, 3× zooms on beret fit, hair/ear/face outline, cable-knit scarf, bust, left wrist, ankles, Default + Alt outfits, naked base body on WarmCream & `#141826`. Ship bar: **`0 P0, 0 P1`**. |

---

## 3. Checklist of Every Human-Caught Failure Mode (Never Regress!)

1. **Missing bare base model under clothes** -> Always ship complete `TorsoHipsSkin`, `ArmNearSkin`/`ArmFarSkin`, solidified wrists, full-thigh `LegNear`/`LegFar`.
2. **Flat/boxy bust lost on female torso or tops** -> Verify bust contour & waist taper naked AND clothed (Default + Alt) against locked v5 mannequin.
3. **Beret poking through middle hair part OR floating with left/right temple gap** -> Verify BOTH `0 px` air gap along full temple-to-temple brim AND `>= 6 px` clearance above forehead bangs V-part apex across `HatBone ±2.5°`.
4. **Two-layer hair sliding / clipped hair / ear cutout sliver / extra face outline** -> Single unclipped static `HairFront` locked rigidly to `Head`, `0` `HairBack`/`HairBackBone`, zero ear-cutout pale sliver, zero double face outline.
5. **Under-detailed blurry accessories (scarf, buttons, trim)** -> Match `p-F-0` Closet line crispness, stitch/knit detail, and clean knotted tassels via Nano Banana 3.
6. **Left-leg tearing, missing upper thigh, inverted knee fold, or ankle boot-collar tabs in `SitDown`/`StandUp`** -> Full-thigh legs reaching hip pivots, no UV-reversal `LEG_TUCK`, `LEG_BAND = 36`, knee bend `<= +56°`, ankle cleanup, AND live `sync_legs()`.
7. **Skirt waistband clipping into torso / sliding sideways in `Sit`/`Sleep`/`Walk`** -> `SkirtBone` parented to `Torso` at under-waistband hinge, 2-bone skinned `SkirtMesh` + `TorsoHipsSkinMesh` (`wy <= waistband_bottom_y` -> `100% Torso`, `wb_err == 0.00 px`).
8. **Walk arms swinging too wide / wobbly neck / flapping scarf** -> Subtle cozy `Walk` arms (`±8°`), steady `Head` (`<= ±1.2°`), **completely static scarf (`ScarfBone.dRot == 0.0°`)**.
9. **Open eyes or blinking during `Sleep` (or sleepwalking)** -> Triple-locked `Sleep` (`BodyLayer` + `BlinkLayer` + `FaceLayer` + `reset="true"` + early `Walk`/`Wave`/`Happy` -> `SitDown`).
10. **Live Rive Editor mismatch (Animate-mode keyframe pollution, stale legacy meshes, or shrunk padded `slotCanvases`)** -> Enforce `check_rest_pose` Design-mode guard, `rename_objects` with `"id"`, `K_INSTANCE_BOOL = 593`, `sync_slot_canvases()`, and sync every skinned mesh live.
11. **Blob `wave_open` hands, rubber-hose sleeves, or backward-twisted `Happy` right arm** -> Keep clean shaded `hand_far_rest.png` in BOTH `Wave` and `Happy`, tighten `SLEEVE_BAND` (`48–50 px`), use front-facing `ArmNear` tuck (`-18°..-28°`) + `HandNear/HandFar = 0.0°` in `Happy`, and use Option 1 stylized bouncy chibi `Wave` (`96f`, `70 ms` crossfade, smooth `EASE` entry).
12. **Face-to-body skin tone mismatch or flat lifeless beige skin** -> Unify all 7–8 bare skin sprites (`head_skin`, `torso_hips_skin`, `arm_*`, `hand_*`, bare legs) to canonical alive tone (Mina Ivory `#F6E0CE`, Theo `#F2CAA3`) with soft highlight/rosy shading/watercolor grain and enforce `gate_skin_tone_sync()`.
13. **Step 2 isolation erasing built-in collars/peplums on 2-in-1 layered garments** -> Always pass BOTH `[fitted_im, canonical_png]` into Step 2 (`Isolated-on-#FFFFFF`) and verify a 1-pair canary per wave via `read_file`.
14. **Shorts/trousers crotch stretch or midriff peek in `SitDown f12`** -> Split shorts/trousers into 3 articulated pieces (`bottom` + `bottomLegNear` + `bottomLegFar`) and raise high-waisted bottom waistbands to overlap the inner tee hem (`0 px` midriff skin).
15. **Accidental `rive --publish` quota burn or `House/` overwrite during wardrobe sync** -> Never call `rive --publish` for PNG-only wardrobe swaps (use free `rive --verify` / `rive --commands`) and always sync Flutter with `--no-house-plates`.
