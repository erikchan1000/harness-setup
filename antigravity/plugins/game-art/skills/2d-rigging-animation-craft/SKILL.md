---
name: 2d-rigging-animation-craft
description: Studio-grade playbook for authoring, reviewing, and hillclimbing 2D skeletal rigged character animations (solo emotes and paired character interactions) using industry animator workflows, blind VLM Animator-Judge dailies, and deterministic FK/kinematics gates. Use whenever creating or refining rigged 2D character clips (Rive, Spine, Live2D, Harmony, Blender 2D), designing couple/social interaction animations (hug, blow kiss, dance, cheer, pet/cuddle), running animation dailies QA, or orchestrating multi-agent rigging animation pipelines. Complements `rive-2d-character-animation` (which owns Rive-specific mesh skinning, wardrobe slots, and publish quotas).
---

# 2D Rigging & Character Animation Craft

This skill encodes the industry-standard rigging animator workflow (Spine 2D, Rive, Live2D, Toon Boom Harmony, *Spiritfarer*, *Cult of the Lamb*, *Animal Crossing*, Duolingo Rive, Disney/Pixar 12 Principles), studio animation dailies QA, and proven 2024–2026 agentic rigging-animation patterns.

**Core rule:** Never author rigged character motion by eyeballing raw dense keyframes in one shot. Follow **Beat Sheet → Stepped Blocking → Arcs & Breakdowns → Cubic Spline + Moving Holds → Wave-Principle Phase Lags → Deterministic Gate A → Blind VLM Dailies Judge (Gate B/C) → Bounded Targeted Hillclimb**.

For Rive-specific rig invariants (front-3/4 only mirroring, waist-pinned meshes, `< 128` ULEB128 vertices, 15-slot wardrobe Data Binding, triple-locked sleep eyes, `50/month` `rive --publish` quota), also load `rive-2d-character-animation`.

---

## 1. Six-Stage Studio Rigging-Animator Pipeline

Execute these 6 stages in order for every clip:

### Stage 1 — Reference & Beat Breakdown (Timing / Dope Sheet)
Before writing any bone angles, lock the clip into **4–7 named beats**:
`Rest -> Anticipation -> Action/Reach -> Apex/Contact -> Overshoot -> Settle/Moving Hold -> Return`

- **Bind/Rest-Pose Contract:** `f = 0` and `f = durationFrames` MUST share identical rest-pose deltas (`0.0`) for one-shots returning to Idle, and exact `C0 + C1` wrap continuity for loops (`v(T) == v(0)` and `|v'(T-) - v'(0+)| <= 1.5°/f`).
- **Timing Budgets by Feel:**
  - *Snappy UI/reaction* (*Duolingo*, *Hollow Knight*): `2–4f @ 24fps` (`5–10f @ 60fps`, `80–165 ms`) anticipation.
  - *Cozy emotional interaction* (*Spiritfarer*, *Animal Crossing*): `4–8f @ 24fps` (`10–20f @ 60fps`, `165–330 ms`) anticipation and `350–700 ms` (`21–42f @ 60fps`) living holds.
- **Paired Character Interactions:** Author against a **Shared Interaction Beat Clock** pinning exact frame indices (`cue`, `reach`, `contact_start`, `peak_hold`, `partner_reaction`, `release`, `settle`) BEFORE spawning clip authors. Offset the receiver by **`+4–8f @ 60fps`** (`+2–3f @ 24fps`) so the initiator leads and the partner reacts organically.

### Stage 2 — Blocking (Strong Key Poses First)
Design the 5–7 structural story poses as if playback were **Stepped** (no interpolation crutches):
1. **Anticipation:** Opposite direction to primary action (hip drop, knee coil, torso lean back) to telegraph intent and store energy.
2. **Contact / Reach:** Moment limbs/weight engage the target or ground plane.
3. **Extreme / Apex:** Peak silhouette clarity, highest extension, or deepest hug/crouch compression.
4. **Overshoot:** `5–15%` past the resting target pose (`4–8f @ 60fps`) to communicate mass and inertia.
5. **Decaying Settle:** Each rebound must shrink in **both amplitude and duration** (e.g., `12f -> 8f -> 5f @ 60fps`), never equal intervals.

### Stage 3 — Breakdowns, Line of Action & Motion Arcs
- **Line of Action:** Every key pose follows one sweeping curve from `Head -> Torso -> Hips -> weight-bearing foot`:
  - **C-curve:** Compression, lean, hug squeeze, crouch, pet-pat, forward thrust.
  - **S-curve:** Contrapposto, hip-vs-shoulder counter-tilt, cozy dance sway, playful blow-kiss poise.
- **Curved Arcs:** Insert mid-transition breakdown keys whenever a hand, elbow, or head travels `> 40 px` so trajectories curve cleanly instead of taking straight A-to-B diagonals.
- **Silhouette & Tangent Rule:** Imagine filling the character solid `#000000`. The pose must read immediately at mobile scale (`~78 pt`). Eliminate **tangents** (an arm/hand kissing the torso or cheek contour) by either opening clear negative space (`>= 10–14 px`) or overlapping decisively (`>= 15–20%`).

### Stage 4 — Spline / Graph Polish & Moving Holds
Replace default linear or lazy symmetric `[0.42, 0.0, 0.58, 1.0]` easing with **beat-specific Cubic Bézier handles** `[x1, y1, x2, y2]`:

| Beat Transition | Cubic Bézier `[x1, y1, x2, y2]` | Physical Feel |
|---|---|---|
| **Snappy Launch / Fast-Out-Slow-In** (`Action -> Apex`) | `[0.15, 0.85, 0.25, 1.0]` | Steep explosive burst, cushioned arrival |
| **Heavy Wind-Up / Slow-In-Fast-Out** (`Rest -> Anticip -> Snap`) | `[0.55, 0.0, 0.85, 0.25]` | Builds tension, releases crisply |
| **Tightened Weight Shift** (`Ease-In-Out`, non-mushy) | `[0.35, 0.0, 0.25, 1.0]` | Grounded shift without floaty symmetrical drift |
| **Cozy Cushion / Settle** (`Overshoot -> Rest`) | `[0.22, 0.68, 0.36, 1.0]` | Soft, settled arrival (use explicit overshoot key if runtime clamps `y ∈ [0, 1]`) |

- **Moving Holds (NEVER Freeze):** Any hold `> 150 ms` (`> 9f @ 60fps`) MUST stay alive with `1–3%` continuous arc drift + subtle chest/hip breath (`±1–2 px` `dLen`) + delayed head/hat/skirt micro-settle. Zero frozen statues.

### Stage 5 — Secondary Action & Wave Principle ("Successive Breaking of Joints")
Never start or stop all bones on the same frame. Momentum radiates outward from `Hips` on initiation and **reverses on braking** (hips stop first; distal parts overshoot and whip back).

| Chain Node | Cumulative Phase Lag (`@ 24fps`) | Cumulative Phase Lag (`@ 60fps`) | Acting Role |
|---|---|---|---|
| **Hips / Root** | `0f` | `0f` | Initiates weight shift & brakes first |
| **Torso / Spine** | `+1–2f` | `+2–4f` | Core mass drag & C/S counter-rotation |
| **Head / Neck** | `+2–3f` | `+5–8f` | Heavy chibi head lags torso; tilts into emotion |
| **Lead Arm (Upper)** | `+2f` | `+4–6f` | Driven by shoulder/torso lift |
| **Off Arm (Upper)** | `+3–4f` | `+6–10f` | Offset from lead arm to prevent twinning |
| **Forearm** | `+3–4f` | `+7–10f` | Elbow drag on launch, whip overshoot on stop |
| **Hand / Wrist** | `+4–6f` | `+10–14f` | Trailing tip within clean wrist ROM (`<= ±22°`) |
| **Hat / Scarf / Skirt / Bottom** | `+5–8f` | `+10–18f` | Soft pendulum follow-through on **skirt/bottom** ONLY; keep **`HatBone == 0.0°`** (rigid-seat headwear) and `ScarfBone <= ±1.2°` (`0.0°` in `Walk`) |

### Stage 6 — State Machine Layering & Mix Durations
- **Strict Layer Separation:** `BodyLayer` (bones + ground shadow) · `BlinkLayer` (autonomous blink loop / sleep lock) · `FaceLayer` (mouth, blush, non-neutral expressions & paired reaction smiles).
- **Cross-Timeline Baseline Keys (Critical in Rive/Spine):** Every property animated by *any* clip in a layer MUST have an explicit baseline key in *all* peer clips on that layer so transitions never leak stale values or cause fly-away snaps.
- **Mix Durations:**
  - `Idle <-> Walk / Emote`: `150–250 ms` (ease-in-out).
  - Snappy reaction entry (`Idle -> Wave/BlowKiss/Cheer`): `70–150 ms`.
  - Cozy return (`Emote -> Idle` at `exitTime = 100%`): `200–250 ms`.
  - Early user interrupts (`isWalking`, `isSitting`, `isSleeping`): `120–150 ms` (never trap a user in a 2-second emote when they tap to walk!).
  - `reduceMotion` / solo swaps / draw-order pops: `0 ms`.

---

## 2. Cozy Front-3/4 Chibi & Couple Interaction Recipes

### Structural Guardrails for Front-3/4 Modular Chibi Rigs
- **Zero Procedural Art / Zero Procedural Anatomy Warping Law (AI-Generated Sprites Only):**
  - **Never procedurally draw, pixel-warp, or vertex-morph organic character variations** (face shapes, body type selection art, hairstyles, eyes, garments, or expressions). Procedural drawing (`Canvas`/`CustomPainter`/`ImageDraw`) and procedural warping/mesh-pinching on faces or portraits produce wonky, choppy silhouettes (distorted smiles, spiky/wavy chins, faceted jawlines, stretched clothing).
  - **Always generate genuine AI illustrations (`image-generator` / Nano Banana 3)** anchored on the locked canonical character art and swap them cleanly through Rive ViewModel `AssetImage` slots (e.g., AI-generated `head_skin_<faceShape>.png` sprites swapped into `headSkin` and skin-tinted cleanly at runtime). Reserve skeletal/mesh deformation strictly for **kinematic animation** (joint bends, cloth follow-through), NOT for faking organic face-shape illustrations.
- **Anti-Tubing / One-Way Elbow Hinge & Cozy Restraint Law (No Rubber-Hose or Uncanny Arms):**
  - **Elbows hinge ONE way — NEVER hyper-extend backward!** Keep `ForearmNear` in `[-28°, +4°]` and `ForearmFar` in `[-36°, +8°]`. Bending a forearm `+15°..+28°` backward creates an immediate uncanny rubber-tube reverse elbow.
  - **Restrained Natural Cozy Arcs (No Drastic Swings or Arm Flailing):** Keep `ArmNear` within `[-30°, +8°]` and `ArmFar` within `[-86°, +12°]`. For repetitive contact motions like `PetPat`, keep the upper arm steady (`<= 4°` shoulder breathe) and let the forearm/wrist do slow, tender `7–8°` pats (`~20f`/pat, `< 4°/f`) — never rapid 6–8f flaps! Keep hops cozy (`14–20 px`) and crouches grounded (`14–20 px`).
  - **Rigid-Seat Headwear Law (`HatBone.dRot == 0.0°`):** When a headwear slot (`HatFront`) carries hats, berets, beanies, glasses, headphones, headbands, bows, and hair clips, keep **`HatBone.dRot == 0.0°` across ALL clips** (enforced deterministically in Gate A / Gate 5). Let `Head.dRot` + `Torso.dRot` carry 100% of expressive tilt — oscillating `HatBone` causes rubbery waving AND shears glasses/clips/bows off the hair/eyes by `8–15 px`, and splits dynamic hat-brim hair-clip seams!
  - **Rigid-Collar Scarf Calmness Law:** When `NeckAccessory` is a single rigid wrapped-collar PNG on `ScarfBone` (child of `Torso`), rotating `ScarfBone` by `±5°..±10°` detaches and swings the entire collar off the neck (worse if the pivot sits below the collar!). Keep `ScarfBone.dRot` strictly within **`[-1.2°, +1.2°]`** (`±0.4°–0.6°` ideal) so it breathes softly while staying locked to the collar.
  - Let **expression, gentle head tilt, torso breath, hip shift, and subtle wrist/skirt follow-through** carry 70% of the charm — restrained, natural human-like limb arcs always beat exaggerated contortions on 2D skinned-mesh rigs.
- **Volume-Preserving Squash/Stretch:** Subtle `±4–8%` for cozy emotes, `±10–14%` max on energetic jumps.
- **Preventing Sleeve Foldover & Elbow Pop:**
  - Keep torso and arms as separate skinned meshes; never twist `ArmNear` sharply backward (`> +15°`) or over-fold stubby elbows past mesh Jacobian safety (`det(J) > 0.20`).
  - Split big reaches across `Torso + Arm + Forearm + Hand` rather than cranking one joint to its limit.
  - On front-3/4 `SE` rigs (mirrored `scaleX = -1` for `SW`), verify arm clearances with `scripts/fk_clip_check.py` before compiling.
- **Planted Feet & Ground Plane:** Whenever `Hips.dy` lowers/shifts during stance/crouch beats (no hop), counter-animate `Thigh*` / `Shin*` / `Foot*` so foot soles stay grounded (`<= 3 px` vertical drift, `<= 4 px` skate). Keep `GroundShadow` synced (`scaleX`/`opacity` shrink on hops, widen on crouch/sit).

### Proven Recipes for Core House Interactions
1. **`Hug` (`120f / 2.0s`):** Weight dip anticipation (`f00–f16`, arms opening gently outward) → warm forward `C-curve` lean (`f16–f36`, both arms reaching front-facing within safe sleeve arcs, `ArmNear` ahead of `ArmFar` by `4f`) → cozy compression **moving hold** (`f36–f86`, gentle synchronized breathing sway + head nestle tilt, `eyes="happy"`, warm blush) → micro-squeeze release & unwrap (`f86–f120`, torso pulls back first, arms trail `+5–8f`).
2. **`BlowKiss` (`96f / 1.6s`):** Back-foot poise & chest open `S-curve` (`f00–f14`) → `ArmFar` + `ForearmFar` arc **outside the torso silhouette** up near cheek/mouth without creating a chin tangent (`f14–f30`, `ArmNear` counter-balances softly) → affectionate kiss beat **moving hold** (`f30–f44`, head tilt, `eyes="wink"`, `mouth="flirty"`, blush peak) → forward `C-curve` throw & forearm whip outward (`f44–f62`, hand apex cues heart particle burst) → buoyant overshoot & settle (`f62–f96`).
3. **`Dance` (`120f / 2.0s`, 2-bar cozy groove):** Asymmetric `S-curve` hip-sway + double-bounce beat (`f00–f120`, grounded feet with alternating heel/knee dips `<= 28°`, never floating) → contrapposto shoulders + alternating out-of-phase arms (`ArmNear`/`ArmFar` staggered by `6–10f` and unequal heights, floppy wrist lag `+8–10f`) → playful head bob (`+5f`) + hat/scarf/bottom wave (`+10–14f`) → soft rebound settle to rest (`f100–f120`).
4. **`Cheer` (`96f / 1.6s`):** Crisp crouch anticipation (`f00–f14`, `Hips dy +10..14`, knees `<= +32°`, arms swing down-back to load) → explosive upward launch & joy hop (`f14–f30`, `Hips dy -16..-22`, `GroundShadow scaleX 0.82 / opacity 70`, asymmetric V-arms with `ArmFar` high fist-pump and `ArmNear` front-raised pump `4f` staggered, clean air gap from oversized chibi head) → apex hang-time + celebratory double-pump (`f30–f54`) → grounded landing squash (`f54–f68`) → decaying rebound & trailing arm/hat settle (`f68–f96`).
5. **`PetPat` (`96f / 1.6s`):** Warm grounded lean/crouch toward floor-level pet (`f00–f18`, `Hips dy +12..16`, `Torso +10°..+14°`, `Head` tilts gently down `+8°..+12°`, knees `<= +34°`, planted feet) → tender high-arc reach down-forward (`f18–f28`) → 3 soft rhythmic patting strokes (`f28–f72`, minimal shoulder travel `±6°`, forearm leads down-stroke and wrist drags `+4–6f` on up-stroke, warm smile) → lingering affectionate lift & upright settle (`f72–f96`).

### Top 7 Amateur / AI Pitfalls to Ban
| Pitfall | Instant Fix |
|---|---|
| **Twinning** (mirrored L/R angles & timing) | Break contrapposto symmetry + stagger L/R limb peaks by `4–10f @ 60fps`. |
| **Linear / Floaty Spacing** | Use beat-specific Cubic Béziers; never use `linear` for primary limb motion or symmetrical `[0.42,0,0.58,1]` everywhere. |
| **Dead Holds** (`> 150 ms` frozen) | Add `1–3%` arc drift + chest breath + secondary settle on every hold. |
| **Over-Rotated Shoulders / Wrists** | Distribute motion across `Torso -> Arm -> Forearm -> Hand`; stay inside rig ROM. |
| **Floating / Skating Feet** | Counter-animate legs on every `Hips.dy` beat; verify world foot Y via `scripts/fk_clip_check.py`. |
| **Welded Secondary Motion** | Stagger `Hips -> Torso -> Head -> Limbs -> Hat/Scarf/Bottom` per the Wave Principle table. |
| **Mesh Foldover / Elbow Pop** | Keep `ArmNear` front-facing, avoid hyper-acute elbow folds, and pass LBS Jacobian `det(J) > 0.20`. |

---

## 3. Five-Stage Agentic Rigging & Animation Loop

Research (2024–2026: *FreeMotion*, *Keyframer*, *LogoMotion*, *ArtiMo*, *AniMaker*, *Critic-V*, *VIABLE*, *Judging Without Seeing*) shows naive one-shot LLM keyframing suffers from **spatial/kinematic blindness** and **>90% self-preference bias** when judging its own output. Run this closed-loop multi-agent workflow instead (deep reference in `references/agentic-rigging-patterns.md`):

1. **Wave 0 — Shared Beat Clock & Anchor Spec (1 Planner, Serial):**
   Emit `interaction_beats.json` locking clip durations, exact shared beat frame indices, stage separation `dx`, bone sign/ROM cheatsheet, Cubic Bézier presets, and phase-lag targets.
2. **Wave 1 — Parallel File-Disjoint Clip Authoring (Fan-Out):**
   Spawn **1 worker per clip per character** (e.g., 5 clips × 2 characters = 10 file-disjoint workers). Every author:
   - Writes its beat sheet comment/plan first, then authors rest-pose deltas in JSON.
   - Runs `python3 <skill_dir>/scripts/fk_clip_check.py --clip <file> --metrics <rig_metrics.json>` inline (`< 0.5 s`, read-only) to ground world hand/foot/head `(x, y)` coordinates, foot-plant stability, anti-twinning, and moving holds.
   - **Never** compiles scenes, renders video, or runs test suites concurrently.
3. **Wave 2 — Serial Compile, Gate A & Gate B Proof Pack (`concurrency = 1`, 0 publish quota):**
   A single serial runner compiles scenes, executes **Gate A** (velocity/jerk, C0/C1 continuity, 2D LBS mesh Jacobian, waist-pin, foot contact, ROM, anti-twinning, state-machine graph verify), and renders **Gate B** offline:
   - `1.0x` real-time MP4 + **`0.2x` slow-motion MP4** (12 fps playback of 60 fps frames so VLM `read_file` at 1 fps inspects every 5th source frame!).
   - Annotated key-beat contact strip + pure-black `#000000` silhouette strip + arc-trail/onion-skin overlay strip + `~78 pt` mobile-scale **paired dual-character composite** + light (`#F5F0E7`) & dark (`#141826`) background edge checks.
4. **Wave 3 — Blind VLM Animator-Judge Dailies (Parallel Read-Only Shards):**
   Spawn fresh cold-start blind Judge worker(s) — **1 per interaction pair** — with **ZERO author notes, JSON diffs, or excuses**. Each Judge receives ONLY `[1-line acting brief, rig bone/sign table, Gate A report, Gate B rendered proof pack]` + `references/animator-judge-rubric.md`.
   - Enforces **Analyze-then-Judge (System 2)**: Judge must first list pixel-observed beat frames & flaws before scoring 7 weighted dimensions (1–10) and issuing exact 1-line targeted notes (`[P0|P1|P2] [Dim#] | fStart–fEnd | Bone | Defect | Fix`).
   - **Ship Gate:** `Gate A 100% PASS` + **`0 P0` + `0 P1`** + **Weighted Total `>= 8.0 / 10`** + **every dimension `>= 7.0 / 10`**.
5. **Wave 4 — Targeted Parallel Refinement → Final Serial Verify → Single-Shot Publish:**
   Re-dispatch *only* clips with `P0/P1 > 0` or `< 8.0` in parallel, applying exact localized delta fixes (cap at **3 rounds**, Round 3 strictly `P0/P1` only). Only burn `rive --publish` quota **once per rig** after full sign-off.

---

## 4. Bundled References & Deterministic Tooling

- **`references/animator-judge-rubric.md`** — Full Gate A (`A1–A7`) tolerances, Gate B 6 dailies artifacts, Gate C 7-dimension scoring rubric, strict blindness rules, pass-matched critique rounds, and exact 1-line targeted note schema. **Give this file to every Animator-Judge worker.**
- **`references/agentic-rigging-patterns.md`** — 2024–2026 research synthesis, failure-mode fixes, Shared Interaction Beat Clock schema, Mirrored Staging Anchors, and Rive/Blender/Spine MCP & multi-agent topology.
- **`scripts/fk_clip_check.py`** — Fast (`< 0.5 s`) read-only FK coordinate printer + deterministic pre-flight checker (`A1/A2/A3/A5/A6`, anti-twinning, dead-hold, Wave Principle lag, and optional `--pair-clip` dual-character clearance). **Every Clip Author runs this on its clip JSON before posting done.**
