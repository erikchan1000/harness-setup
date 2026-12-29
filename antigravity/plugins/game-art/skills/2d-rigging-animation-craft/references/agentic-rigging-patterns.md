# Agentic Rigging & Character Animation Patterns (2024–2026 Synthesis)

Distilled from 2024–2026 academic systems and production MCP/CLI pipelines for AI-authored rigged character animation.

---

## 1. Architectural Shift: Code/Schema-First + Deterministic FK + Blind VLM Critics

Across 2024–2026 research and studio tooling, reliable agentic character animation converged away from black-box raw frame/pixel regression toward **structured sparse keyframe programs + deterministic kinematic/mesh engines + closed-loop blind VLM critics**:

- **Hierarchical Decomposition (Planner vs. Author):**
  - *FreeMotion* (`arXiv:2406.10740`): Splits MLLMs into a **Keyframe Designer** (semantic body-part beats) -> **Animator** -> kinematic/physics infilling tracker.
  - *Keyframer* (Tseng et al., Apple CHI 2024) & *LogoMotion* (`arXiv:2405.07065`): Decomposed prompting + visually grounded code synthesis & localized program repair on structured 2D hierarchies decisively beats one-shot generation.
  - *ArtiMo* (2026) & *Agentic Programming of Articulated Motion* (CMU/Adobe/CIIRC CTU, 2026): Agents emit compact parametric skeleton/motion scripts -> deterministic engine solves kinematics/meshes -> rendered visual diagnostics drive targeted line-by-line edits.
  - *AniMaker* (2025) & *AnimAgents* (2025): Multi-agent pre-production separating **Director** (timing/beat sheet), **Executor**, shared **Stage Memory** (prevents partner/shot drift), and independent **Reviewer (`AniEval`)**.
- **Blind VLM-as-a-Judge & Anti-Bias Design:**
  - *Critic-V* (CVPR 2025), *MM-CRITIC* (`arXiv:2511.09067`), *AniMINT* (2026): Multi-criteria visual critics paired with targeted localized repair outperform unconstrained self-critique.
  - *VIABLE* (EMNLP 2026) & *Judging Without Seeing* (`arXiv:2604.17768`): Frontier VLMs show `>90%` self-preference bias when evaluating their own outputs and shortcut onto author text explanations instead of inspecting pixels. **Mitigation:** Cold-start isolated judge context + zero author notes/diffs + mandatory **Analyze-then-Judge** (pixel-observed beat table before scores) + specialized diagnostic visuals (`0.2x` slow-mo MP4, pure-black silhouette strip, onion-skin/arc-trail overlay).

---

## 2. Three Root Failure Modes of Naive LLM Keyframing & Exact Mitigations

### Failure Mode 1 — Spatial & Kinematic Blindness (*Correspondence Gap*)
- **Why LLMs fail:** Language models lack an internal Euclidean Forward Kinematics solver. Guessing local bone rotations causes cumulative chain drift, hand-through-head clipping, elbow foldover, and floating/skating feet (*IKMo*, *Re2MoGen*, *KINO* `arXiv:2609.18869`).
- **Agentic Fix:**
  1. Author strictly in **rest-pose deltas** (`dRot`, `dx`, `dy`, `dLen`) accompanied by an explicit signed-axis cheatsheet.
  2. Equip every Clip Author with an inline read-only **FK checker CLI** (`scripts/fk_clip_check.py`) that prints world `(x, y)` coordinates of hands, feet, head, and clearance margins at every key beat.
  3. Run deterministic ROM + LBS mesh Jacobian + ground-plane invariance gates (`Gate A`) before rendering.
  4. Verify visually with `0.2x` slow-mo MP4 + 3× joint crops (*VLM-R³* zoom pattern).

### Failure Mode 2 — Tidy-JSON Pathologies (Twinning, Dead Holds, Linear Curves, Welded Secondary)
- **Why LLMs fail:** LLMs naturally emit clean, symmetrical JSON: identical L/R arm angles on identical frame numbers, duplicated hold values across 30+ frames, default `linear` or symmetrical `[0.42, 0, 0.58, 1]` curves, and every child bone keyed on `Hips`' exact frame.
- **Agentic Fix:**
  1. Require a **Beat-Sheet Schema** naming explicit `anticipation`, `apex`, `overshoot`, `moving_hold` (`1–3%` drift), and `settle` beats.
  2. Supply named **Cubic Bézier** presets per beat; lint-flag `linear` primary limb segments.
  3. Enforce a **Wave-Principle Phase-Lag Table** (`Hips 0f -> Torso +2–4f -> Head +5–8f -> LeadArm +4–6f / OffArm +6–10f -> Forearm +7–10f -> Hand +10–14f -> Hat/Scarf/Bottom +10–18f @ 60fps`) + automated **anti-twinning** and **welded-peak** checks in `fk_clip_check.py`.

### Failure Mode 3 — Multi-Character Interaction Misalignment
- **Why LLMs fail:** Authoring Partner A and Partner B independently yields missed hug/pat contacts, mistimed reactions, and awkward silhouette collisions (*InterGen*, *ComMDM*, *InterControl*, *InterMask*).
- **Agentic Fix:**
  1. **Shared Interaction Beat Clock (`interaction_beats.json`):** Lock one canonical beat JSON BEFORE authoring Partner A and Partner B. Both clip authors compile against the exact same shared frame indices:
     ```json
     {
       "fps": 60,
       "stage_dx_px": 170,
       "interactions": {
         "Hug": {
           "durationFrames": 120,
           "beats": {
             "rest": 0,
             "anticipation": 14,
             "reach": 26,
             "contact_start": 36,
             "partner_reaction_offset": 5,
             "peak_hold_mid": 60,
             "squeeze_end": 84,
             "release_overshoot": 102,
             "return_rest": 120
           }
         }
       }
     }
     ```
  2. **Mirrored Staging Anchors:** Verify paired FK world clearance (`--pair-clip --stage-dx`) where Partner B is mirrored horizontally (`scaleX = -1`) at canonical room separation `stage_dx`, AND render a **paired dual-character composite MP4/strip** for the blind VLM Judge.

---

## 3. Production Tooling & Multi-Agent Wave Topology

### Tooling Patterns by Engine
- **Rive (RML + CLI + MCP):** `.rml` XML + modular `clips/*.json` as plain-text source of truth; offline unlimited `rive --verify` & `rive inspect`; single-GPU-context `rive --commands` (`advance` / `screenshot`) -> `ffmpeg -framerate 12` for zero-quota `0.2x` slow-mo MP4s during hillclimb; `rive-mcp-server` (`riv_render_frame`, `riv_ab_compare`, `riv_lint`) for post-build `.riv` regression checks; burn `rive --publish` **once per rig** at final sign-off.
- **Blender (`mcp-for-blender` / `bpy`):** Atomic `bpy` scripts over local socket MCP + headless viewport/Eevee renders into blind VLM critic loops.
- **Spine (`spine-animation-ai`):** Structured Spine JSON compilation + automated Spine Web Player frame capture for visual dailies.

### Optimal Multi-Agent Execution Topology (Max Wall-Clock Speed, Zero Race, Zero OOM)
| Wave | Concurrency | Role(s) | Ownership & Rules |
|---|---|---|---|
| **Wave 0** | `1` (Serial) | Beat Planner / Coordinator | Lock `interaction_beats.json`, bone sign/ROM cheatsheet, and State Machine trigger contract. |
| **Wave 1** | `N` (Parallel Fan-Out) | Clip Authors (`1` per clip per character) + Wiring Workers | **Strictly file-disjoint:** each author edits ONE `clips/<clip>.json` and runs only `<0.5s` read-only `fk_clip_check.py`. Wiring workers edit common/SM/runtime files. **Zero concurrent compiles, renders, or tests.** |
| **Wave 2** | `1` (Serial) | Compiler / Gate A / Renderer | Compile RML/rig, run Gate A (`gate5_clips.py` + `rive --verify`), and batch-render all Gate B artifacts (solo + paired dual-character composites) in one GPU session. |
| **Wave 3** | `M` (Parallel Read-Only) | Blind Animator-Judges (`1` per interaction pair) | Fresh cold-start context, **zero author history**. Inspect `0.2x`/`1.0x` MP4s + strips + Gate A report against `animator-judge-rubric.md`. Emit structured scores + 1-line targeted notes. |
| **Wave 4** | `K` Parallel Fixes → `1` Serial Verify | Clip Authors (failing clips only) -> Serial Gate/Render -> Blind Re-Judge | Apply localized delta patches only to clips with `P0/P1 > 0` or `< 8.0` (max 3 rounds; Round 3 `P0/P1` cap). Once all pass, run single-shot `rive --publish` and serial app test suite. |
