# Animator-Judge Dailies Rubric & Verification Protocol

Use this reference whenever acting as an **Animator-Judge** or configuring automated animation QA gates. Synthesized from Pixar/Disney dailies, Animation Mentor / iAnimate rubrics, AAA game animation gates (blocking -> spline -> polish), SyncSketch frame-accurate review workflows, Spine/Rive mobile QA, and 2024–2026 VLM-as-a-Judge anti-bias research (*Critic-V*, *MM-CRITIC*, *VIABLE*, *Judging Without Seeing*).

---

## 1. Gate A — Deterministic Kinematics, Mesh & State Machine Gates

Run Gate A in `< 2 s` via Python/CLI **before** rendering video or invoking any VLM Judge. Any Gate A `P0` = automatic **REJECT** (do not burn Judge tokens on mathematically broken motion).

| Check | Exact Criterion (`600×800 @ 60 fps` baseline; scale linearly for other fps) | Hard Fail (`P0`) / Soft Flag (`P1`) |
|---|---|---|
| **A1. Velocity, Accel & Jerk (Pop Detection)** | Dense 1-frame cubic Bézier evaluation (not keyframes only): $\omega_t = \theta_{t+1}-\theta_t$, $\alpha_t = \omega_{t+1}-\omega_t$, $j_t = \alpha_{t+1}-\alpha_t$. | **P0:** $\|\omega_t\| > 25^\circ/\text{f}$ (`1500°/s`) or zero-duration `hold` teleport on bone tracks. **P1:** $\|\omega_t\| > 15^\circ/\text{f}$ on core/head/shoulders outside explicit launch beat, or 1-frame velocity-sign reversal with $\|\Delta\omega\| > 12^\circ/\text{f}$. |
| **A2. Loop $C^0/C^1$ & Return-to-Rest Continuity** | For `loop=="loop"`: exact key at `f = durationFrames`; $C^0$: $\|v(T)-v(0)\| \le 10^{-4}$; $C^1$: $\|v'(T^-)-v'(0^+)\| \le 1.5^\circ/\text{f}$ (`<= 1.0 px/f`). For one-shots returning to `Idle`: $\|v(0)\|, \|v(T)\| \le 0.5^\circ$ (or `0.5 px`) & $\|v'(T^-)\| \le 1.0^\circ/\text{f}$. | **P0:** Any $C^0$ mismatch or missing terminal key. **P1:** $C^1$ slope kink across loop seam or abrupt non-eased tail causing crossfade hitch. |
| **A3. World-Space Arc Smoothness & Dead-Hold Check** | Dense 2D FK on `HandNear`, `HandFar`, `Head`, `Hips`, `FootNear`, `FootFar`. Turning angle $\kappa_t = \arccos(\hat{\mathbf{u}}_t \cdot \hat{\mathbf{u}}_{t+1})$ for $\|\mathbf{u}_t\| > 0.5\text{ px}$. Check arc sagitta on sweeps $> 40\text{ px}$. Check all-bone stillness window. | **P1:** Unplanned arc kink $\kappa_t > 35^\circ$ outside intentional apex/reversal; straight-line sweep (max sagitta $< 1.5\text{ px}$ over $> 40\text{ px}$ travel); **dead hold** ($< 0.15\text{ px}$ & $< 0.1^\circ$ across all bones for $> 9\text{ f}$ / `150 ms` in active clips, excluding `reduceMotion` `*Rest`/`Sleep`). |
| **A4. 2D LBS Mesh Jacobian & Waist-Pin** | Deform every skinned mesh via 2D LBS across **every 2nd frame** (catches cubic-overshoot foldover missed by keyframe-only checks). Signed area ratio $\det(\mathbf{J}_k) = A_{\text{def},k} / A_{\text{rest},k}$. Check valid varint/ULEB128 vertex counts and waist-pin weights (`100% Torso` above waistband). | **P0:** Any inverted/collapsed triangle $\det(\mathbf{J}_k) \le 0$, non-canonical ULEB128, or waist-pin error $> 0.001\text{ px}$. **P1:** Severe candy-wrapper pinch $\det(\mathbf{J}_k) < 0.20$ or stretch $> 2.5$. |
| **A5. Foot-Plant Slip & Ground-Shadow Contact** | During stance phases (non-hop frames), track FK foot-sole world $(x, y)$ vs ground plane $Y_{\text{ground}}$. For `Sit`/`Sleep`, track deformed lower-garment/pelvis bottom vs `GroundShadow`. | **P0:** Ground sink/float $> 6\text{ px}$ (`Sit`/`Sleep` shadow gap $> 2.0\text{ px}$). **P1:** Planted horizontal **foot skate** $> 1.5\text{ px/f}$ or $> 4.0\text{ px}$ cumulative drift per stance window; vertical drift $> 3.0\text{ px}$ off $Y_{\text{ground}}$. |
| **A6. Physiological / Cozy ROM, Anti-Tubing, Anti-Twinning & Phase-Lag** | Enforce natural one-way elbow hinge & cozy restraint (NO tubing/rubber-hose or uncanny big swings): `ArmNear ∈ [-32°, +10°]`, `ForearmNear ∈ [-30°, +4°]` (NEVER hyper-extend backward `> +6°`), `ArmFar ∈ [-88°, +12°]`, `ForearmFar ∈ [-36°, +8°]` (NEVER hyper-extend backward `> +10°`), knee `Shin* [-8°, +58°]`, `Hand* <= ±22°`, `Torso <= ±22°`, `Head` emote world tilt `<= ±18°`, `HatBone <= ±2.5°`, `0 HairBackBone`. Check `ArmNear` vs `ArmFar` symmetry and bone peak frame diversity. | **P0:** Any backward elbow hyper-extension (`ForearmNear > +6°` or `ForearmFar > +10°`), hard ROM, `HairBackBone`, or `wave_open` violation. **P1:** Rubber-hose/drastic arm bend (`ArmNear < -32°`, `ForearmNear < -30°`, `ArmFar < -88°`, `ForearmFar < -36°`), twinning, or welded rig peaks. |
| **A7. State Machine Graph, Layer Isolation & Crossfade** | Static DFS/BFS from `Entry`: `0` unreachable states, `0` non-terminal sinks, `0` dangling inputs, `0` overlapping states, `0` cross-layer property fights, `0` compiler errors (`rive --verify`, `rive inspect`). Fuzz pairwise transitions + rapid trigger spam + sleep-iris lock. | **P0:** Compiler error/warning, unreachable/stuck state, sleep open-eye leak, or crossfade pop $> 25^\circ/\text{f}$. **P1:** Non-interruptible emote ignoring `isWalking`/`isSitting`/`isSleeping`/`reduceMotion` or `0 ms` mix on non-snap transitions. |

---

## 2. Gate B — Mandatory Dailies Visual Proof Pack

Standard `1.0x` video is insufficient for VLM judges because video `read_file` samples at `1 fps`, hiding fast snaps, wrist creases, and pops. Every Judge packet MUST include these **6 offline-rendered diagnostic artifacts** (zero cloud/publish quota):

1. **Dual-Speed MP4s (`1.0x` Real-Time @ 60fps + `0.2x` Slow-Motion @ 12fps playback):**
   - `1.0x` evaluates cozy rhythm, weight, and emotional appeal.
   - `0.2x` exposes every 5th source frame to `read_file` (1 fps sampling), making single-beat pops, blink timing, elbow pinches, and State Machine crossfade blends unmistakable.
2. **Annotated Key-Beat Contact Strip:**
   - 6–10 frames stamped `fXX | <BeatName>` (`Rest`, `Anticip`, `Reach/Launch`, `Apex/Contact`, `Overshoot`, `Settle`, `Return`), plus dense every-2f strips for high-deformation intervals.
3. **Pure-Black Silhouette Readability Strip (`#000000` alpha-fill on `#F5F0E7`):**
   - Strips internal texture so Line of Action (C/S-curve), negative space around limbs, limb-to-torso tangents, and twinning pop out immediately.
4. **Arc-Trail & Onion-Skin Overlay Strip:**
   - Ghosted neighbor frames (`t-4f` blue, `t-2f` cyan, `t` solid, `t+2f` amber) + plotted FK motion trails with per-frame spacing dots on `HandNear`, `HandFar`, `Head`, and `Hips`. Exposes straight-line arcs, linear spacing, hitches, and dead holds in a single glance.
5. **Mobile Target-Scale (`~78 pt`) & Paired Dual-Character Staging Strip:**
   - Downscaled strip/composite showing the character at actual phone size (and **Partner A + Partner B facing each other at real House separation** for paired interactions like `Hug`, `BlowKiss`, `Dance`, `Cheer`, `PetPat`) to verify gesture clarity, partner beat sync, and spatial framing.
6. **Light (`#F5F0E7`) & Dark (`#141826`) Background Edge Check + 3× Detail Zooms:**
   - Peak poses on both daytime warm cream and bedtime navy to expose bright halos, edge fringe, ink contrast loss, waist-pin gaps, elbow/wrist creases, and ground-shadow contact.

---

## 3. Gate C — Blind Scoring Rubric, Ship Threshold & Hillclimb Rules

### A. Seven Weighted 1–10 Dimensions
*Scale anchors:* **1–3** Broken/amateur · **4–6** Functional but stiff/floaty/muddy · **7–8** Clean production quality · **9–10** Studio-grade (*Pixar* / *Duolingo* / *Spiritfarer*) craft.

| Dimension | Weight | Evaluation Focus |
|---|---|---|
| **D1. Silhouette & Line of Action** | `15%` | Instant solid-black pose read; clear C/S-curve; negative space around limbs; zero tangents or twinning. |
| **D2. Anticipation, Overshoot & Settle (Timing & Spacing)** | `20%` | Clear preparatory wind-up; intentional fast-out/slow-in cubic spacing; decaying overshoot/settle; living moving holds. |
| **D3. Weight & Groundedness** | `15%` | Believable center-of-gravity shift & squash/stretch; feet planted cleanly on ground plane (zero skate/hover); grounded crouch/landing mass. |
| **D4. Secondary Overlap & Follow-Through** | `15%` | Visible Wave Principle cascade (`Hips -> Torso -> Head -> Arms -> Wrists -> Hat/Scarf/Bottom`); nothing stops like a welded statue; cozy restraint. |
| **D5. Emotional Readability & Appeal at `~78 pt`** | `15%` | Expression + body language communicate warmth/intent instantly at mobile scale; charming asymmetry; synced partner choreography. |
| **D6. Rig / Mesh / Edge Integrity** | `10%` | Zero elbow/knee pinch or foldover, rock-solid waist pin, clean hands, zero bare-skin poke, crisp ink on `#F5F0E7` and `#141826`. |
| **D7. State Machine Crossfade & Interruptibility** | `10%` | Smooth entry/exit mixes (`70–250 ms`), zero transition pops, snappy walk/sit/sleep/reduceMotion interrupts, clean face/blink isolation. |

### B. Severity Definitions & Hard Ship Gate
- **`P0` (Blocker — Mandatory Fix):** Gate A failure, mesh tear/inversion, velocity pop, limb detachment/severe clipping, unreadable/broken pose, wrong hand/face swap, dark-bg halo, or State Machine lock/sleep-eye leak.
- **`P1` (Major — Blocks Sign-Off):** Twinning, robotic linear or mushy symmetric spacing, missing anticipation, dead hold (`> 150 ms`), foot skate/float, flat straight-line arc, welded simultaneous stop (no overlap), silhouette tangent at `78 pt`, harsh crossfade hitch, or partner beat/alignment mismatch.
- **`P2` (Polish — Non-Blocking after Round 2):** Micro-polish (`±1–2f` beat nuance, `±1–2°` charm tilt) on already-shipping motion.

**Mandatory Ship Threshold (ALL 4 required):**
1. **Gate A:** `100% PASS` (0 P0 errors).
2. **Severity:** **`0 P0`** AND **`0 P1`**.
3. **Weighted Score:** **`>= 8.0 / 10`**.
4. **Floor:** **Every individual dimension `>= 7.0 / 10`**.

### C. Strict Blindness & System-2 Analyze-then-Judge Protocol
To defeat VLM self-preference (`>90%` bias in *VIABLE*) and text-shortcutting (*Judging Without Seeing*):
1. **Cold-Start Isolation:** Spawn the Judge in a fresh context with **ZERO** author chat, excuses, keyframe JSON, or git diffs. Pass ONLY `[1-line acting brief, rig bone/sign table, Gate A numeric report, Gate B visual files]`.
2. **Analyze-then-Judge (Mandatory Output Order):**
   - **Step 1 — Pixel Observations First:** Before giving any score, write down the exact pixel-observed frame numbers for `Anticipation`, `Apex/Contact`, `Overshoot`, `Settle`, `Secondary Lag`, and any visible `Clipping / Tangent / Skate / Halo` seen in the rendered MP4s and strips.
   - **Step 2 — Dimension Scores Table:** Score `D1–D7` (`1–10`) + compute weighted average.
   - **Step 3 — Actionable Notes (Exact 1-Line Schema):** Every `P0`/`P1`/`P2` note MUST specify exact frames, bones, observed defect, and concrete numeric delta fix:
     ```
     [P0|P1|P2] [D#] | f<start>-f<end> | <Bone / Track> | Defect: <exact visual/physical flaw> | Fix: <exact numeric delta / frame shift / cubic curve>
     ```
     *Examples:*
     - `[P1] [D1] | f18-f32 | ArmNear, ForearmNear | Defect: Near elbow kisses torso contour creating a muddy tangent on the 78pt silhouette strip. | Fix: Shift ArmNear dRot -8° (-18° -> -26°) and ForearmNear -10° (-32° -> -42°) to open >=14px negative space.`
     - `[P1] [D2] | f00-f14 | Hips.dy, Torso.dRot | Defect: Straight linear lift into Cheer apex lacks preparatory weight dip. | Fix: Insert anticipation at f08 (Hips dy +12px, Torso dRot +5°) with cubic [0.55, 0.0, 0.85, 0.25] into f22 launch [0.15, 0.85, 0.25, 1.0].`
     - `[P1] [D4] | f44-f62 | Head, HatBone, BottomBone | Defect: All bones stop simultaneously at f48 (welded-statue settle). | Fix: Offset Head settle to f52 (+4f, +2° overshoot), BottomBone to f55 (+7f, -2.5°), HatBone to f58 (+10f, +2°).`
   - **Step 4 — Verdict:** `PASS` or `FAIL (Hillclimb Round N+1)`.

### D. Pass-Matched Critique & 3-Round Convergence Cap
- **Round 1 (Blocking & Mechanics):** Prioritize silhouette, Line of Action, anticipation/apex/settle timing, grounded weight, curved arcs, and P0/P1 rig integrity. Do not nitpick `±1°` hat polish if core posing is broken.
- **Round 2 (Spline, Overlap & Polish):** Tighten cubic spacing, moving holds, Wave Principle offsets, `~78 pt` mobile read, partner sync, and crossfade smoothness.
- **Round 3 (Final Verification — P0/P1 Cap):** Strictly `P0` and `P1` ONLY — forbidden to open new `P2` nitpicks.
- **Escalation Rule:** Cap at **3 rounds max**. If a clip still fails after Round 3, stop hillclimbing and escalate to the coordinator to revise the beat sheet or rig constraint.
