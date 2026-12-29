# Rive 2D Rig, Skinned Mesh & State Machine Specification

Technical reference for `rive-2d-character-animation`. Encodes every proven architecture pattern and bug fix from the Hero Mina SE production pilot (`tools/rive-pilot/mina_se/`).

---

## 1. Dual-Compiler Single Source of Truth

Every Rive character pilot lives in `tools/rive-pilot/<char_slug>/` with one canonical layout:

```text
tools/rive-pilot/<char_slug>/
|-- rig_metrics.json          # Artboard size, bone world coords, part rects & centers
|-- <char>_common.py          # Single source of truth: BONES, SECONDARY_BONES, CLOTHING_SLOTS,
|                             #   clip validation, compile_timelines(), state_machine_spec()
|-- build_scene.py            # Compiles -> scene.rml (radians) -> `rive --publish` -> build/<char>.riv
|-- sync_to_rive_editor.py    # Syncs PNGs, meshes, bones, timelines, SM, ViewModel live into Rive.app (degrees)
|-- verify_assets.py          # Gate 1 asset hygiene verifier
|-- gate5_clips.py            # Gate 5 numeric kinematics verifier
|-- assets/*.png              # Registered, zero-halo, unclipped modular PNGs (never overwrite with prep script)
|-- clips/
|   |-- SCHEMA.md
|   |-- idle_blink.json
|   |-- walk.json
|   |-- wave.json
|   |-- happy_faces.json
|   `-- sit_sleep.json
`-- build/<char>.riv          # Published binary for Flutter runtime (`rive ^0.14.11`)
```

**Critical Parity & Operational Rules:**
1. **`build_scene.py` uses radians; `sync_to_rive_editor.py` uses degrees.** Both compute local rest transforms from `rig_metrics.json` + `SECONDARY_BONES` via `<char>_common.py:rest_pose()`.
2. **Design-Mode Guard (`check_rest_pose`):** Before `sync_to_rive_editor.py` writes ANY live asset, mesh, or node transform to `/Applications/Rive.app`, it queries current bone rotations against `rest_pose()`. If any bone differs from rest (editor is in **Animate mode** on a clip frame), abort cleanly and instruct the user to switch to **Design mode (`Tab`)**—never write transforms in Animate mode or Rive will keyframe the active animation.
3. **Live `rive-editor` MCP Schema Gotchas:**
   - `rename_objects` expects `"id"` (NOT `"objectId"`).
   - ViewModel instance boolean property key is **`K_INSTANCE_BOOL = 593`** (NOT `562`).
   - Whenever slot PNG dimensions are expanded to unified padded **`slotCanvases`**, run **`sync_slot_canvases()`** inside `sync_to_rive_editor.py` so live Rive.app updates each Image/Mesh bounding box and vertex layout—otherwise replacing a larger padded PNG inside an older smaller mesh box visibly shrinks the garment in the live editor.
4. **Conserve Rive CLI Monthly Publish Quota (`50/month`):** `rive --publish` consumes monthly workspace publishes; `rive --verify` and `rive --commands` (used by `qa_wardrobe_article.py`) are unlimited/free. Once unified 15-slot `slotCanvases` are published in `<char>.riv`, never run `rive --publish` for PNG-only wardrobe additions.
5. **Flutter Asset Sync Safety (`--no-house-plates`):** Always run `python3 scripts/sync_game_assets.py --targets flutter --no-house-plates` so unrelated `app/assets/game/House/` commits on `HEAD` are never overwritten.
6. **Never re-run legacy extraction scripts (`prep_assets.py`)** after Nano Banana 3 / clean assets are registered.

---

## 2. Front-3/4 Standard & Mobile Runtime Movement Contract

- **Characters are authored front-3/4 (`SE`) only.** Mirror horizontally (`scaleX = -1`) at runtime for `SW`; do **not** build back-view (`NE`/`NW`) rigs.
- **Runtime movement rules (Flutter / Flame / Unity):**
  - Facing stays `front: true`: `screenDx > 0 -> SE`, `screenDx < 0 -> SW`, pure vertical holds prior horizontal facing.
  - On horizontal flip, trigger a crisp **`TurnFlipPop`** (`0.11 s`: `scaleX 1.0 -> 0.42` -> swap facing -> overshoot `1.06 -> 1.0`; instant snap when `reduceMotion` is enabled).
  - Use **lexicographic `(steps, turns)` A* tie-breaking** so diagonal room walks take clean L-bends instead of staircase zigzags that spam left/right flips.
  - Collapse any `ne`/`nw` furniture interaction sockets to `SE`/`SW`.

---

## 3. Zero-Duplicate Hierarchy & Draw Order

Keep **zero duplicate copies** of any body part, head, or hair layer across both `scene.rml` and live `/Applications/Rive.app`:

| Z-Order (Front → Back) | Node Name | Parent / Skin | Notes |
|---|---|---|---|
| Top (front) | `HatFront` | `HatBone` (child of `Head`) | DataBind `hatFront` (`default`/`alt`) |
| | `HairFront` | `Head` (rigid, 100% static!) | **Single unclipped hair layer**; NO `HairBack` / NO `HairBackBone` |
| | `EyesSolo` (`open`/`half`/`closed`/`happy`) | `Head` | 2-4-2 blink + expressions + Sleep closed |
| | `MouthSolo` (`idle`/`happy`/`giggle`/`surprised`/`shy`/`sleepy`) | `Head` | `mouth_idle` = soft smile; `mouth_sleepy` = yawn (not for Sleep loop) |
| | `CheekBlush` | `Head` | Animatable opacity (`90..100`) |
| | `HeadSkin` | `Head` | **Single complete unclipped bald head + ear**; zero double outline with hair |
| | `OuterSleeveNear` | 2-bone mesh `[ArmNear, ForearmNear]` | DataBind `outerSleeveNear` |
| | `ArmNearSkin` | 2-bone mesh `[ArmNear, ForearmNear]` | Complete bare arm directly behind near sleeve (`0 px` poke) |
| | `HandNear` | `HandNear` bone (1.0 rigid) | Solid wrist root (`12/12` top rows) tucked inside cuff |
| | `NeckAccessory` | `ScarfBone` (child of `Torso`) | DataBind `neckAccessory`; crisp knit detail |
| | `OuterwearTorso` | `Torso` | DataBind `outerwearTorso` (e.g., Sage Cardi / Starlight Velvet Cardi) |
| | `Skirt` | **2-bone mesh `[Torso, SkirtBone]`** | DataBind `skirt`; waistband 100% `Torso`, pleats -> `SkirtBone` |
| | `TopTorso` | `Torso` | DataBind `topTorso`; conforms cleanly to bust & waist |
| | `TorsoHipsSkin` | **2-bone mesh `[Torso, SkirtBone]`** | Complete bare mannequin; hip rows follow `SkirtBone` so hip corners never peek |
| | `FootNear` / `LegNear` | `FootNear` / **2-bone mesh `[ThighNear, ShinNear]`** | Full upper thigh reaching hip pivot + clean tapered ankle |
| | `FootFar` / `LegFar` | `FootFar` / **2-bone mesh `[ThighFar, ShinFar]`** | Full upper thigh reaching hip pivot + clean tapered ankle |
| | `OuterSleeveFar` | 2-bone mesh `[ArmFar, ForearmFar]` | DataBind `outerSleeveFar` |
| | `ArmFarSkin` | 2-bone mesh `[ArmFar, ForearmFar]` | Complete bare arm directly behind far sleeve (`0 px` poke) |
| | `HandFarSolo` (`rest`/`wave_open`) | `HandFar` bone (1.0 rigid) | Solid wrist roots tucked inside far cuff |
| Bottom (back) | `GroundShadow` | Artboard root (animatable `dx`, `scaleX`, `scaleY`, `opacity`) | Shrinks on `Happy` hops; `0 px` gap under seated `Skirt` |

---

## 4. Skinned Mesh & Rigging Math Invariants

### A. Waist-Pinned 2-Bone Skinned `SkirtMesh` & `TorsoHipsSkinMesh`
- **NEVER parent `SkirtBone` to `Hips` or pivot it below the waistband.** Because `TopTorso` and `OuterwearTorso` are children of `Torso`, parenting `SkirtBone` to `Hips` creates a 20°+ scissoring shear across the waist whenever `Torso` leans forward (e.g., `Sleep` `Torso +11°` vs `SkirtBone -11°`).
- **Required setup:**
  - Parent `SkirtBone` directly under **`Torso`** at the **under-waistband pleat hinge** (e.g., `(300.0, 466.0)`, `angle = +pi/2`, `length = 96.0`).
  - Build `SkirtMesh` (`14 rows × 7 cols = 98` verts `< 128` over union rect of default & alt skirts) with Tendon 1 = `Torso`, Tendon 2 = `SkirtBone`:
    - `wy <= waistband_bottom_y` (e.g., `458.0`): **`w_torso = 255, w_skirt = 0`** (locks waistband `0.00 px` to torso/cardigan across every pose!).
    - `waistband_bottom_y < wy < hem_y` (`458..568`): `t = (wy - 458.0) / 110.0`, `t_soft = 0.5 * t + 0.5 * (t*t*(3 - 2*t))`, `w_skirt = round(255 * t_soft)`, `w_torso = 255 - w_skirt`.
    - `wy >= hem_y`: `w_torso = 0, w_skirt = 255`.
  - Apply the **identical `[Torso, SkirtBone]` weight formula** to `TorsoHipsSkinMesh` (`16×5 = 80` verts) so rigid bare hip corners never peek out behind the draping skirt during `SitDown`/`Sit`/`Sleep`.
  - In live `/Applications/Rive.app` (`sync_to_rive_editor.py`), generate `Skirt` and `TorsoHipsSkin` meshes with **`trace=False, subdivisions=3`** (`9×9 = 81` grid verts) so concave waistlines never produce auto-trace holes, then explicitly set per-vertex `[Torso, SkirtBone]` weights.

### B. Full-Thigh `LegNearMesh` & `LegFarMesh` (Zero Tearing & Zero Inverted Triangles)
- **NEVER use UV-reversal `LEG_TUCK` hacks** (clamping `r=0` to an interior row while leaving `r=1` at an earlier transparent row reverses `v` and carves notches out of the thigh!).
- **Extend leg PNGs upward to reach the hip pivots** (`thigh_near`, `thigh_far`) with solid rounded hip caps, and remove any flared boot-collar rim pixels at the ankles so ankle dorsiflexion never pokes tabs out behind boots.
- **Mesh & Joint Limits:**
  - Use monotonic UVs `(ys[r] + hh) / h`, `ROW_STEP <= 10.0 px`, and wide knee smoothstep band **`LEG_BAND = 36.0 px`** (`< 128` verts per mesh).
  - Cap peak knee flexion in `SitDown`/`StandUp` at **`<= +56°`** (at `+86°` with `LEG_BAND=22 px`, concave back-of-knee vertices cross the bisector and create negative-area inverted triangles!).
  - **ULEB128 Guard:** Rive `triangleIndexBytes` encodes vertex indices as **ULEB128 varints** (1 byte only for `0..127`). Either enforce `n_verts <= 128` (`max_idx <= 127`) or emit true multi-byte ULEB128 varints—never write `bytes(tris)` with a `> 255` guard!
  - Explicitly sync `LegNear Mesh` and `LegFar Mesh` (centers, mesh verts, `[Thigh, Shin]` weights) in `sync_to_rive_editor.py` so live Rive.app never retains stale auto-traced meshes.

### C. Bare Base Arms, Tightened `SLEEVE_BAND` & Unified `slotCanvases`
- Skin both bare arms with 2-bone meshes `[ArmNear, ForearmNear]` / `[ArmFar, ForearmFar]` matching sleeve band geometry, positioned immediately behind `OuterSleeveNear` / `OuterSleeveFar` in draw order.
- Enforce **`0 px` bare-arm poke** outside every sleeve asset (default & alt) at rest and across `Walk`, `Wave`, `Happy`, `Sit`, `Sleep`.
- **Tightened `SLEEVE_BAND` (Zero Rubber-Hose Sleeves, Zero Foldover):** Avoid overly wide elbow bands (`68 px` makes sleeves bend like rubber hoses) AND overly tight bands (`26 px` causes LBS inverted triangles on padded `slotCanvases` corners at `Sleep@f0` and `Happy@f26`). Sweep `SLEEVE_BAND` across all clips to the tightest zero-inversion threshold: **`48.0 px` on Mina SE / `50.0 px` on Theo SE** in both `build_scene.py` and `sync_to_rive_editor.py`.
- **Unified 15-Slot `slotCanvases` & 3-Piece Articulated Bottoms:**
  - Define superset `slotCanvases` in `rig_metrics.json` covering all 96+ mix-and-match garment bounds (long trenches, wide puffers, tall boots, bags, headwear) so Flutter runtime `ImageAsset.decode(...)` swaps work without recompiling `.riv`.
  - Split shorts and trousers into **3 articulated pieces** (`bottom` + `bottomLegNear` + `bottomLegFar`; shorts cuffs end cleanly above bare knees) so legs articulate cleanly across `Walk`/`SitDown`/`Sit`/`Sleep`.
  - Keep high-waisted bottoms overlapping the inner tee hem (`0 px` midriff peek in `SitDown f12`).
  - In `rive_outfit_resolver.dart`, automatically layer `basic_inner_top_cream` under open outerwear when no inner top is equipped, and hide/tuck inner top sleeves under opaque outerwear sleeves.

### D. Cozy Chibi Motion Standards (`Walk`, `Happy`, `Wave`)
- **`Walk` Static Scarf:** Keep `ScarfBone.dRot == 0.0°` throughout `Walk` (even `±1.2°` wobble makes scarves look detached/busy).
- **`Happy` Front-Facing Right Arm (Zero Backward Twist, Zero Blob Hand):** Keep `ArmNear` strictly front-facing (cozy chest tuck `-18°..-28°` / `ForearmNear -34°..-52°`, never twisted `+60°..+110°` behind hair/back), keep `HandNear = 0.0°` and `HandFar = 0.0°`, and never swap `handFar` to `wave_open`.
- **`Wave` Option 1 (Stylized Bouncy Chibi Wave):** Instead of uncanny pseudo-realistic forearm pronation on a 2D rig without dedicated palm-flip hand sprites, use a bouncy stylized chibi wave (`96f`):
  - Side-to-side wag axis: `ArmFar -106°..-121°`
  - Shallow follow-through: `ForearmFar -12°..-24°` (`+3f` lag), `HandFar ±11°` (`+5f` lag) on clean shaded `hand_far_rest.png` (NEVER splayed `wave_open` blob)
  - Charming upper-body polish: `+7.5°` net world head tilt, subtle `HatBone`/`SkirtBone`/`BottomBone` bounce, planted feet
  - Smooth `EASE` (not `EASE_OUT`) on `ArmFar` `f=6` so peak angular velocity stays `~12.7°/f` (well under the `25°/f` `VELOCITY_POP` gate), paired with a snappy **`70 ms` `Idle -> Wave` crossfade** (down from `200 ms`).

### E. Alive Skin-Tone Calibration & Sync (`gate_skin_tone_sync`)
- Never leave face (`head_skin`) and body/limbs on mismatched skin palettes or flat lifeless beige.
- Lock every bare skin sprite (`head_skin`, `torso_hips_skin`, `arm_near_skin`, `arm_far_skin`, `hand_near`, `hand_far_rest`, `hand_far_wave_open`, plus bare legs) to the character's canonical alive base tone (Hero Mina SE Ivory **`#F6E0CE`**; Hero Theo SE light beige **`#F2CAA3`**) with soft top-right warmth, warm rosy jawline/chin/temple/ear-shell/fingertip shading, subtle watercolor grain, and recalibrated `cheek_blush` composite.
- Enforce `gate_skin_tone_sync()` in `verify_assets.py` (max median RGB spread `<= 1.0–2.0` from target across all bare skin sprites) and `check_skin_tone_sync()` in `check_rive_character_gates.py`.

---

## 5. Triple-Locked `Sleep` Closed-Eyes State Machine Pattern

Never rely on a single layer to close eyes during `Sleep`—`BodyLayer` standalone scrubbing, `BlinkLayer` timers, and `FaceLayer` transitions must **all three agree**:

1. **Layer Stack (`LAYER_ORDER = ["BodyLayer", "BlinkLayer", "FaceLayer"]`):**
   - **`BodyLayer`:** Keep `"eyes"` alongside `"handFar"` in `compile_timelines()` (`Sleep` keys `eyes = "closed"`, all other body clips default `eyes = "open"`). Guarantees scrubbing/playing the standalone `Sleep` timeline in Rive Editor shows closed eyes.
   - **`BodyLayer` Interrupts:** Add early transitions on `isSleeping == true` from `Walk`, `Wave`, and `Happy` -> `SitDown` (before lower-priority returns) so Mina never sleepwalks with closed eyes or leaks open-eye frames when interrupted mid-wave.
2. **`BlinkLayer`:**
   - States: `Blink` (`anim: "BlinkLoop"`, **`reset: true`**) and `BlinkSleep` (`anim: "BlinkSleep"`, `30f` loop keying `eyes = "closed"`).
   - Transitions: `Blink -> BlinkSleep` on `isSleeping == true`; `BlinkSleep -> Blink` on `isSleeping == false`.
   - `reset="true"` (`build_scene.py` `<AnimationState ... reset="true">`, live Rive.app property `K_STATE_FLAGS = 536`, `FLAG_STATE_RESET = 2`) restarts `BlinkLoop` at `f=0` (`eye_open`) on wake so waking never lands mid-blink.
3. **`FaceLayer`:**
   - `Face_Sleep`: **`loop: "loop"`** (never `oneShot`), `eyes = "closed"`, **`mouth = "idle"`** (peaceful closed smile—never `mouth_sleepy` open yawn), `blushOpacity = 90`.
   - Drowsy-close `oneShot` bridges (hold `half` for **`3 frames = 50 ms`**, `reset: true`):
     - `Face_FallAsleepStand` (`28f` matching `SitDown`: `f0 open -> f25 half -> f28 closed`) — keeps eyes open while sitting down, closes smoothly as she settles.
     - `Face_FallAsleepSit` (`4f`: `f0 half -> f3 closed`) — immediate drowsy close when already sitting.
   - From **every awake face state** (`Neutral`, `WaveSmile`, `HappySmile`, `Happy`, `Giggle`, `Surprised`, `Shy`), add high-priority transitions:
     - `[isSleeping == true, isSitting == true] -> FallAsleepSit`
     - `[isSleeping == true, isSitting == false] -> FallAsleepStand`
   - From `FallAsleepStand` & `FallAsleepSit`: `exit100 -> Sleepy`, and `[isSleeping == false] -> Neutral` (clean mid-crouch abort).
4. **Live Editor `simulateStateMachine` Scenarios:** Always verify all 7 scenarios (`walk`, `sit-sleep`, `sleep-from-idle`, `walk-to-sleep`, `wave-to-sleep`, `wave`, `happy`) + all expressions + `validate_structure` (`0 violations`).
