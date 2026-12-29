---
name: rive-2d-character-animation
description: End-to-end automated playbook for creating, rigging, animating, live-syncing, and visually verifying 2D modular storybook characters in Rive (RML CLI + live Rive.app MCP) using Nano Banana 3 isolated/fitted raster art, front-3/4 only mirroring, waist-pinned skinned meshes, triple-locked State Machines, and 7 automated quality gates including 0.2x slow-motion MP4 multimodal QA. This skill should be used when building new Rive 2D characters from existing assets, generating modular outfits/hair/accessories for Rive Data Binding, fixing Rive mesh skinning or State Machine bugs, or running automated visual QA on Rive character rigs.
license: MIT
---

# Rive 2D Character Modeling, Rigging & Animation

Automate the full creation of illustrated 2D modular characters in **Rive** (`rive` CLI RML compiler + live `/Applications/Rive.app` `rive-editor` MCP) from approved hero mocks and closet garment assets—shipping cozy, studio-grade characters without Blender/BVH MOCAP drift, cookie-cutter garment tearing, or manual guesswork.

Use this skill for **all 2D character modeling, rigging, wardrobe authoring, and animation** (use `2d-character-object-craft` strictly for isometric room furniture, architecture, and circadian room shaders). Load the bundled references and script on demand:

| Need | Path |
|---|---|
| Rive RML + live `rive-editor` MCP dual-compiler architecture, single-layer static hair & head rules, waist-pinned `SkirtMesh` + full-thigh `LegMesh` math, ULEB128/LBS invariants, and Triple-Locked `Sleep` State Machine spec | `references/rive-rig-and-state-machine-spec.md` |
| Nano Banana 3 (`image-generator`) 2-step fitted-then-isolated generation recipes, pure-pixel extraction rules, and complete Gates 1–7 automated QA specification (encoding every human-caught defect) | `references/nano-banana-asset-and-qa-gates.md` |
| Reusable deterministic pre-check & regression verifier (hat-to-hair air gap, duplicate layers/bones, ULEB128 & LBS inverted-triangle Jacobian math, waist-pin check, wrist solidity, `#141826` halo check) | `scripts/check_rive_character_gates.py` |

---

## 1. Iron Laws (Hard-Won Production Invariants)

Follow these eight non-negotiable rules on every character, outfit, and animation pass:

1. **Rive-First, Front-3/4 Only (`SE` + horizontal mirror `SW`, NO `NE`/`NW` back view).**
   - Author every character in front-3/4 (`SE`) only; mirror horizontally at runtime (`scaleX = -1`) with a snappy `TurnFlipPop` (`0.11 s`, `1.0 -> 0.42 -> swap -> 1.06 -> 1.0`, instant snap on `reduceMotion`) and lexicographic `(steps, turns)` A* routing. Never waste days rigging/animating uncanny back-view (`NE`) arms or MOCAP retargeting.
2. **AI-Generated Art Only (`gemini-nano-banana-3` / `image-generator`) — ZERO Procedural Drawing, ZERO Pixel-Warping, ZERO Procedural Face-Shape Mesh-Morphing.**
   - **Never procedurally draw, pixel-warp, or mesh-morph organic character variations** (face shapes, body type cards, hairstyles, eyes, expressions, or garments). Procedural drawing (`ImageDraw`, Flutter `CustomPainter` silhouettes), 2D pixel-warping, and low-poly Rive vertex morphing on faces inevitably produce uncanny wonkiness (distorted smiles, spiky/chopped chins, wavy outlines, faceted jaws, stretched clothing textures).
   - **Always generate genuine AI art (`image-generator` / Nano Banana 3)** anchored on the locked canonical character art for every anatomy/style variation — e.g., AI-generate dedicated `head_skin_<faceShape>.png` sprites (Warm Oval, Heart, Soft Square) and swap them cleanly through the Rive ViewModel `headSkin` `AssetImage` slot (skin-tinted across all skin tones at runtime) instead of warping a single head mesh; and use genuine AI-rendered portraits for every Studio Body & Face card.
   - Never slice garments off dressed illustrations (leaves missing chunks & torn edges).
   - Never use Comfy Cloud Qwen for stylized chibi character art (drifts bust anatomy and inflates hair crowns).
   - Restrict Pillow `ImageDraw` strictly to QA overlays/labels and thin uniform vignette border strokes on finished AI plates — never for drawing anatomy, hair, faces, or garments.
   - Use **2-step Fitted-On-Character → Dual-Ref Isolated-on-`#FFFFFF`** generation via Nano Banana 3 (built-in `image-generator` for small passes, or direct AI Studio `models/gemini-nano-banana-3` script reading `GEMINI_API_KEY` from `~/.config/luvli/ai_studio.env` for 50–200+ wardrobe rollouts — **never print/log/commit the key**, run a **1-pair canary first**, and abort immediately on HTTP `402` or 3 consecutive `429`/`503`).
   - **Always pass BOTH `[fitted_im, canonical_im]` into Step 2 (`Isolated-on-#FFFFFF`)** so layered 2-in-1 garments (e.g., blouse + waistcoat, ruffle collars, peplum hems, capelets) keep 100% of their canonical parts while removing only body/skin/non-garment clothes.
   - **Industry-Standard Modular Hair × Head Accessories:**
     - Author every modular hairstyle with **pure neutral greyscale `_fill.png` (`R==G==B`, `std >= 22`)** and **pure `#45342A` ink-only `_line.png` (`line/fill <= 0.35`, zero baked brown shading)** so light dyes (Honey Blonde, Silver, Pastel) tint brightly and cleanly.
     - Use a **Dynamic Hat-Brim Clip Mask** (Sims 4 Hat Chop + Live2D inverted brim masking) in the runtime compositor keyed to the equipped crown hat's exact alpha silhouette (`0 px` poke-through above the brim while preserving 100% of bangs, side locks, and locs below `widest_y`; swap `hat_back_tuck` on high updos).
     - Lock all non-crown head accessories (`headphones`, `headbands`, `bows`, `hair clips`) to one standardized skull-hug anchor shifted by each rig's exact cranial offset (`earcups` on ears, `bows/clips` on universal left-temple hairline) so nothing levitates or slices across hairstyles.
   - Reserve deterministic pure-pixel extension strictly for uniform opaque pieces needing sub-pixel lock to existing limbs (e.g., extending opaque tights upward to hip pivots and cleaning flared boot-collar pixels at ankles).
3. **Lock Canon First, Sync Alive Skin Tone Across Every Sprite & Keep Complete Unclipped Base Anatomy.**
   - Lock the exact approved hero mock and base mannequin before generating garments (preserving intentional silhouette features such as feminine bust contour & tapered waist).
   - **Keep face and body skin tones 100% synced and alive:** Lock every bare skin sprite (`head_skin`, `torso_hips_skin`, `arm_near_skin`, `arm_far_skin`, `hand_near`, `hand_far_rest`, `hand_far_wave_open`, plus bare legs) to the character's canonical alive skin tone (e.g., Hero Mina SE Ivory `#F6E0CE`, Hero Theo SE light beige `#F2CAA3`) with soft top-right warmth, subtle rosy jawline/ear/fingertip shading, subtle watercolor grain, and recalibrated cheek blush — enforced deterministically by `gate_skin_tone_sync()`.
   - Keep a **complete, unbroken bare base body** underneath all garments: full unclipped bald head + ear (`HeadSkin`), full bare torso (`TorsoHipsSkin`), 2-bone skinned bare arms (`ArmNearSkin`/`ArmFarSkin`) directly beneath sleeves, solidified wrists (`HandNear`/`HandFarSolo`), and full-thigh legs (`LegNear`/`LegFar`) extending all the way up to the hip pivots.
   - Keep **unclipped hair** (complete rounded crown that works hatless, zero ear-cutout slivers, zero double/extra outlines around the face).
4. **Zero Duplicate Copies of Any Body Part or Hair Layer.**
   - Maintain **exactly 1 `HeadSkin`**, **1 static `HairFront`** rigidly attached to `Head` (**NO `HairBack` / NO `HairBackBone`**), and 1 slot per body/garment layer across both `scene.rml` and live `/Applications/Rive.app`.
   - Separate moving back-hair bones create visible two-layer scissoring/sliding; keep hair static and clean.
5. **Single Source of Truth Dual-Compiler (`common.py` → `build_scene.py` + `sync_to_rive_editor.py`) & Unified `slotCanvases`.**
   - Store skeleton metrics (`rig_metrics.json`, including unified padded **`slotCanvases`** across all wardrobe slots so runtime PNG swaps never need `.riv` recompilation), clip deltas (`clips/*.json`), and State Machine spec in ONE shared Python module consumed by both the RML `.riv` compiler (`build_scene.py`, radians) and the live Rive Editor sync script (`sync_to_rive_editor.py`, degrees).
   - **Conserve Rive CLI monthly publish quota (`50/month`):** `rive --publish` consumes monthly quota while `rive --verify` and `rive --commands` (used by `qa_wardrobe_article.py`) are unlimited/free. Never run `rive --publish` for PNG-only wardrobe swaps once unified `slotCanvases` are published.
   - **Never write live transforms while `/Applications/Rive.app` is in Animate mode** (accidentally keyframes the active timeline). Enforce a `check_rest_pose` guard requiring Design mode (`Tab`), use `rename_objects` with `"id"` (not `"objectId"`), use `K_INSTANCE_BOOL = 593` (not `562`), and always run **`sync_slot_canvases()`** alongside skinned mesh syncs so padded slot PNGs never shrink inside old mesh boxes.
   - Always pass **`--no-house-plates`** when running Flutter asset sync (`scripts/sync_game_assets.py --targets flutter --no-house-plates`) so unrelated house scene assets on `HEAD` are never clobbered.
6. **True-Cloth Waist-Pinned Skinned Meshes, 3-Piece Articulated Bottoms & Tightened `SLEEVE_BAND`.**
   - Never attach a skirt rigidly to a pivot below the waistband or parent `SkirtBone` to `Hips` when `TopTorso`/`OuterwearTorso` ride on `Torso` (causes up to 22° waist scissoring in `Sleep`/`Sit`).
   - Reparent `SkirtBone` / `BottomBone` to **`Torso`** at the under-waistband hinge, and skin **both `SkirtMesh`/`BottomMesh` and `TorsoHipsSkinMesh`** with `[Torso, SkirtBone]` where all waistband vertices (`wy <= waistband_bottom_y`) are **100% `Torso`** (`0.00 px` waistband error across every clip) and lower pleats blend smoothly to `SkirtBone`. Keep high-waisted bottoms overlapping the inner tee hem (`0 px` midriff peek in `SitDown f12`).
   - Split shorts/trousers into **3 articulated pieces** (`bottom` + `bottomLegNear` + `bottomLegFar`, with shorts cuffs ending cleanly above bare knees) so legs articulate cleanly across `Walk`/`SitDown`/`Sit`/`Sleep`.
   - Sweep **`SLEEVE_BAND`** down to the tightest zero-foldover value across padded `slotCanvases` (`48 px` Mina / `50 px` Theo; `26 px` causes LBS inverted triangles on padded corners) to eliminate floppy "rubber hose" sleeves.
   - Never use UV-reversal `LEG_TUCK` hacks; extend leg assets cleanly to hip pivots, set `LEG_BAND >= 36 px` (`ROW_STEP <= 10 px`), cap `SitDown`/`StandUp` knee flexion `<= +56°` (0 negative-area triangles), enforce `< 128` vertices or valid ULEB128 encoding on `triangleIndexBytes`, and use `trace=False, subdivisions=3` for concave meshes in live Rive.app.
7. **Cozy Storybook Motion Restraint, Rigid-Seat Headwear (`HatBone == 0.0°`), Chibi-Native `Wave`/`Happy` & Triple-Locked State Machines.**
   - Favor gentle, cozy storybook restraint over energetic mocap: subtle `Walk` arms (`<= ±8°–10°` shoulder), steady neck/head (`Walk Head <= ±1.2°`), **completely static scarf in `Walk` (`ScarfBone.dRot == 0.0°`)**, **completely rigid-seat headwear across ALL clips (`HatBone.dRot == 0.0°`, enforced by Gate 5 `HAT_BONE_MAX_DEG = 0.0`)** so hats never wave floppily and glasses/bows/clips/headphones never shear off the head, static hair (`0°`), grounded crouch descent in `SitDown`/`StandUp` (no mid-air float), and `0 px` skirt-to-shadow gap in `Sit`/`Sleep`.
   - **Front-facing `Happy` arms & zero blob hands:** Never twist `ArmNear` backward (`+60°..+110°`) behind the back/hair in `Happy` — keep it tucked front-facing (`-18°..-28°` / `ForearmNear -34°..-52°`), keep `HandNear`/`HandFar = 0.0°`, and **never** swap in splayed `wave_open` blob hands in `Happy` or `Wave` (always keep clean shaded `hand_far_rest.png`).
   - **Stylized Bouncy Chibi `Wave` (Option 1 Pattern):** Don't try to fake human forearm-pronation waves without hand swaps; use a bouncy chibi wag (`96f`, `ArmFar -106°..-121°`, shallow `ForearmFar -12°..-24°` `+3f` lag, gentle `HandFar ±11°` `+5f` lag on `hand_far_rest.png`, `+7.5°` net world head tilt, subtle hat/skirt/bottom bounce, planted feet, smooth `EASE` on `ArmFar f=6` keeping `max_vel <= 15°/f`, and snappy `70 ms` `Idle -> Wave` crossfade).
   - Triple-lock `Sleep` closed eyes across **all 3 State Machine layers** (`BodyLayer: Sleep` keys `eyes=closed` for standalone timeline playback; `BlinkLayer: Blink [reset=true] <-> BlinkSleep` pauses blinking on `isSleeping=true` and resets cleanly on wake; `FaceLayer: FallAsleepStand [28f] / FallAsleepSit [4f] -> looping Face_Sleep` with peaceful closed `mouth_idle`, never open-yawn `mouth_sleepy`) + early `isSleeping=true` exits from `Walk`/`Wave`/`Happy` and every awake face state.
8. **Automate Every Check + `0.2x` Slow-Mo MP4 Multimodal QA (NEVER Ship Blind).**
   - `read_file` samples `.mp4` videos at **1 fps**, so real-time 1–2 s clips hide fast glitches. Always render **`0.2x` slow-motion MP4s** + 2f zoomed `SitDown`/`StandUp` strips + 3× zooms on beret fit, hair/ear/face outlines, scarf, bust, left wrist, ankles, waist/skirt, and `#141826` dark bg.
   - Ship only at **`0 P0, 0 P1`** across all 7 gates (Gates 1–6 deterministic + Gate 7 4-shard parallel cold-start visual QA).

---

## 2. End-to-End Automated Pipeline (6 Stages)

### Stage 1 — Canon Audit & Isolated/Fitted Asset Generation (Parallel Fan-Out)
1. Identify the locked hero mock, base mannequin (`a1IQM` / `torso_*.png`), and approved closet items (`p-F-0` / `items/*.png`). Confirm `rig_metrics.json` bounding rects and pivots.
2. Fan out **parallel `image-generator` (Nano Banana 3) subagents** (one per logical garment/body cluster, never serial):
   - Export exact artboard crops of the target character region (e.g., `400×400` hatless head for hats/hair, `320×320` neck/shoulders for scarves, torso crop for tops/cardigans).
   - Generate **Image 1 (fitted directly on target character crop)** to lock exact 3D wrap, proportions, and zero air gaps, then **Image 2 (isolated on pure `#FFFFFF`)** referencing Image 1 with identical scale, tilt, outline weight (`#45342A`), and cozy watercolor/gouache texture.
3. Visually inspect every generated raw image via `read_file` before registration; regenerate any drifted output immediately.

### Stage 2 — Pure-Pixel Registration & Zero-Halo Extraction (Parallel Disjoint Tracks)
Fan out file-disjoint asset workers (e.g., `torso/tops`, `hair/hats`, `arms/wrists/legs`, `accessories`):
1. Key `#FFFFFF` cleanly via flood-fill + alpha unmixing, decontaminate fringes against `#141826` dark bg (`light_rim_pixels == 0`), preserve continuous `#45342A` outlines, and register into exact `rig_metrics.json` rects (updating `rect`/`center` in `rig_metrics.json` whenever a snugger fit or full-thigh extension requires a larger canvas rather than clipping pixels!).
2. Run **`python3 scripts/check_rive_character_gates.py --pilot-dir <dir>`** (and project `verify_assets.py --require-bare-arms`) to verify all asset invariants in `< 2 s`:
   - `0` holes/specks/whiskers/`#141826` halos
   - `12/12` solid top wrist rows on hands
   - `0 px` bare-arm poke outside sleeves
   - `0 px` hat-to-hair air gap across left temple, crown, and right temple while clearing the forehead bangs V-part across `HatBone ±2.5°`
   - `0` ear-cutout slivers or double face outlines
   - Full upper thighs reaching hip pivots + clean tapered ankles (no baked boot-collar tabs).

### Stage 3 — Dual-Compiler Rig & State Machine Build
1. Author/update the shared `common.py` (skeleton, `SECONDARY_BONES`, `CLOTHING_SLOTS` ViewModel Data Binding, `compile_timelines`, `state_machine_spec`), `build_scene.py` (RML generator), and `sync_to_rive_editor.py` (live MCP syncer) per `references/rive-rig-and-state-machine-spec.md`.
2. Ensure zero duplicate layers (`1 HeadSkin`, `1 HairFront`, `0 HairBack`/`HairBackBone`), waist-pinned 2-bone skinned `SkirtMesh` + `TorsoHipsSkinMesh`, full-thigh `LegNearMesh`/`LegFarMesh` (`LEG_BAND=36`, `< 128` verts / ULEB128), 2-bone skinned `ArmNearSkin`/`ArmFarSkin`, and Triple-Locked `Sleep` State Machine (`reset="true"` / `K_STATE_FLAGS=536, FLAG_STATE_RESET=2`).

### Stage 4 — Parallel Cozy Animation Authoring (File-Disjoint Clip JSONs)
Fan out one worker per clip JSON (`idle_blink.json`, `walk.json`, `wave.json`, `happy_faces.json`, `sit_sleep.json`):
- Keep bone tracks as **deltas from rest pose** (`fps: 60`, exact loop wrap `v(end) == v(0)`).
- Enforce cozy storybook amplitudes: `Walk` arms `<= ±8°..10°`, `Head` `<= ±1.2°` (`Walk`/`Idle`), **`Walk` `ScarfBone == 0.0°` (completely static)**, static hair (`0°`), **`Happy` front-facing `ArmNear` (`-18°..-28°`) with `HandNear/HandFar == 0.0°` and no `wave_open` swap**, **Option 1 bouncy chibi `Wave` (`96f`, `ArmFar -106°..-121°`, `ForearmFar -12°..-24°` `+3f` lag, `HandFar ±11°` `+5f` lag on `hand_far_rest`, smooth `EASE` on `f=6`, `70 ms` `Idle->Wave` crossfade)**, `SitDown`/`StandUp` knee flexion `<= +56°` with grounded crouch descent, `SkirtBone` relative to `Torso` (`Sit -16°..-15°`, `Sleep -21°..-20°` over `Torso +9°..+11°`), `BlinkLoop` crisp 2-4-2 cadence + `BlinkSleep`, `Face_FallAsleepStand`/`Face_FallAsleepSit` -> looping `Face_Sleep`.

### Stage 5 — Serial Compile, Automated Gates 1–6 & Live Rive.app Sync
Run strictly serially (`concurrency = 1`) through one integrator:
1. **Gate 1:** `verify_assets.py --require-bare-arms` + `scripts/check_rive_character_gates.py` -> exit `0`.
2. **Gate 2:** `build_scene.py` -> `rive <dir> --verify` (`0 errors, 0 warnings`) -> `rive inspect <dir> --summary` (`"problems": []`) -> `rive <dir> --publish` (`build/<char>.riv`).
3. **Gate 3:** Verify `/Applications/Rive.app` is in **Design mode** (`check_rest_pose`), run `sync_to_rive_editor.py` (uploads PNGs, syncs meshes/bones/animations/State Machine/Data Binding), assert `validate_structure` (`0 violations`) and all `simulateStateMachine` scenarios (`walk`, `sit-sleep`, `sleep-from-idle`, `walk-to-sleep`, `wave-to-sleep`, `wave`, `happy`, all expressions) PASS.
4. **Gate 4:** Capture live artboard + key poses (`Idle`, `SitDown f12`, `Sit`, `Sleep`) and assert native live-vs-CLI `mean_channel_diff < 0.5 / 255`.
5. **Gate 5:** Run numeric clip kinematics gate (`gate5_clips.py` + `check_rive_character_gates.py --check-clips` — zero velocity pops `> 25°/f`, zero inverted LBS triangles, `0.00 px` waistband error, `0 px` ground-shadow gap).
6. **Gate 6:** Run automated `Sleep` closed-eyes iris-pixel probe across standalone `Sleep` (`f0/f90/f179`), `Idle->SitDown->Sleep`, `Sit->Sleep`, `Walk->Sleep`, `Wave->Sleep`, and wake-up (`0` blinks during sleep, instant reopen on wake).

### Stage 6 — 4-Shard Parallel Cold-Start Visual + `0.2x` Slow-Mo MP4 QA (Gate 7)
Render proof pack (`live_capture_artboard.png`, hero Default + Alt comparison with 3× zooms, naked base body on WarmCream & `#141826`, 2f `SitDown`/`StandUp` leg+waist zoom strip, `Sleep` closed-eyes strip, and `0.2x` slow-mo MP4s for `idle_blink`, `wave`, `walk`, `happy`, `sit`, `sleep`, `sitdown`, `standup`) and dispatch **4 parallel cold-start QA reviewers** (workhorse model):
- **Shard 1 (Lead / Parity / Silhouette):** Gates 1–6 logs, live-vs-CLI parity, overall silhouette, bust, wrists, `Idle` & `Wave` slow-mo.
- **Shard 2 (Head / Hair / Hat / Face / Sleep):** Zero-gap hat fit, unclipped static hair, single face outline (zero extra/double outline or ear sliver), 6 expressions, 2-4-2 blink, all `Sleep` + wake paths.
- **Shard 3 (Motion / Walk / Happy / Stability):** Subtle `Walk` arms, steady neck/collar/scarf, rock-solid waist, zero bare-arm poke, seamless loops, zero pops.
- **Shard 4 (Pose / Cloth / SitDown / StandUp / Sit / Sleep):** Every 2f frame of `SitDown`/`StandUp` (zero left-leg tearing, zero missing thigh, zero knee creases, zero ankle tabs), waist-pinned skirt drape (`0 px` torso clipping, `0 px` shadow gap), `#141826` dark bg, Alt outfit parity.

Fix every **P0/P1** defect and re-verify before sign-off; independently inspect the final live capture and slow-mo MP4s via `read_file` before reporting done.

---

## 3. Parallel Orchestration & Model Routing
- **Workhorse tier (`inherit` / Neon):** Architecture, deep root-cause debugging (`deep-reasoner`), and all 4 cold-start QA reviewers.
- **Fast tier (`Model="Gemini Helium (High)"`):** File-disjoint asset extraction, clip JSON authoring, and integration/build scripts. Never use flagship/Carbon or Hydrogen models.
- **Parallelize:** Nano Banana 3 generation (up to 6+ concurrent `image-generator` calls), file-disjoint asset registration, file-disjoint clip authoring, and 4-shard visual QA.
- **Serialize (`concurrency = 1`):** `build_scene.py`, `rive` CLI builds/renders, and live `/Applications/Rive.app` MCP writes.
