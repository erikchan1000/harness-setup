# Cardinality, Mirror Math, Isometric Grid & Occlusion Reference

Detailed specification for 2-way vs 4-way facing (`SE`, `SW`, `NE`, `NW`), runtime mirroring, `2:1` isometric architectural alignment, furniture footprint rotation, and painter-order occlusion checks.

---

## 1. Complete Cardinality Decision Matrix

| Category | Examples | Authored Facings | Runtime Derivation | Required Manifest Metadata |
|---|---|---|---|---|
| **Symmetric Character Base & Clothing** | Body skin, eyes, facial hair, tees, hoodies, trousers, skirts, symmetric coats, sneakers, boots | `SE`, `NE` (2) | Mirror `SE → SW`, `NE → NW` around foot pivot `x = 192` | `asymmetric: false` (default) |
| **Asymmetric Wearables & Hair** | Crossbody satchels, side-tilted berets, side braids, hair clips, one-shoulder straps, asymmetric bows, held mugs/umbrellas | `SE`, `NE`, `SW`, `NW` (4) | No mirroring on override facings; load explicit `sw/` & `nw/` textures + `cropRect` | `asymmetric: true`, `overrides: { sw: {...}, nw: {...} }` |
| **Freestanding Asymmetric Furniture** | Beds, sofas, L-desks, bookshelves, kitchen counters, armchairs, sideboards, dressers | `SE`, `SW`, `NE`, `NW` (4) — or `SE`, `NE` (2) if horizontally mirror-safe | If 2-way mirrorable (`SE↔SW`, `NE↔NW`), flip around `footAnchorInSpritePx` and swap `(w, d) ↔ (d, w)` | `footprint: [w, d]`, `footAnchorInSpritePx` per facing, `mirrored` flag |
| **Wall-Locked Furniture** | Wall shelves, hanging art, clocks, headboards locked to back walls, windows | `SE` (left wall) and/or `SW` (right wall) (1–2) | Never rotate onto open front edges (`NE`/`NW` omitted) | `wallLocked: true`, allowed orientations list |
| **Radial / Strictly Symmetric Objects** | Round rugs, round stools, round café tables, symmetric potted plants, floor cushions | `SE` (1) — or `SE`, `SW` (2) if grain/leaf asymmetry matters | Reuse canonical sprite (must use strictly flat top-center neutral `D65` lighting so shading never contradicts room direction) | `footprint: [w, w]`, centered `footAnchorInSpritePx` |
| **Architectural Cuts & Railings** | Staircases, mezzanine railings, archways, half-walls, partition dividers | Fixed per room plate (`plateCut`) | Never rotated at runtime; split into back-plate + foreground `railCut` slices for painter interleaving | `floor`, `footprint: GridRect`, strict `2:1` slope |

---

## 2. Mirror-Pivot & Footprint Rotation Math

### 2.1 Modular Character Mirroring (`384×768` Master Canvas)
- Ground foot pivot is locked at **`(192, 728)`**.
- To render `SW` from `SE` (or `NW` from `NE`) on symmetric parts:
  1. Translate canvas to pivot `x = 192`.
  2. Scale `(-1.0, 1.0)`.
  3. Translate back by `-192`.
- **Asymmetric override rule:** When `part.asymmetric == true` and facing is `SW` (or `NW`), **bypass the horizontal mirror transform for that part** and draw `overrides.sw.file` (or `overrides.nw.file`) at its explicit `overrides.sw.cropRect` in un-mirrored `384×768` coordinates.
- **Why:** Mirroring a crossbody satchel or side-tilted beret teleports the strap from left-shoulder to right-shoulder mid-turn and reverses asymmetrical collars/pockets.

### 2.2 Isometric Furniture Mirroring & Footprint Swap
For an isometric piece with canonical footprint `(w, d)` in grid cells:
- `SE` and `NW` occupy **`(w, d)`** cells.
- `SW` and `NE` rotate 90° and occupy **`(d, w)`** cells.
- Given sprite dimensions `(sizeW, sizeH)` in world points, scaled anchor `(anchorX, anchorY)` derived from `footAnchorInSpritePx`, and projected world foot `(foot.x, foot.y)`:

```text
left   = foot.x + (art.mirrored ? (anchorX - sizeW) : -anchorX)
right  = left + sizeW
top    = foot.y - anchorY
bottom = top + sizeH
```

- **Anchor invariant:** Every `SE`, `SW`, `NE`, and `NW` sprite for a piece must align its bottom-most front grid corner (or diamond center, consistently across the entire project) to `footAnchorInSpritePx` within **`±1 px`** at `1x`. Verify by rendering a magenta crosshair at `foot` over every orientation in a QA contact sheet.

---

## 3. Strict 2:1 Isometric Projection (`26.565°`) Validation

Cozy isometric rooms use dimetric **`2:1` pixel-ratio projection** (`atan(0.5) = 26.565051°`, `dx : dy = 2 : 1`), **not** true `30°` isometric (`1.732:1`). Mixing `30°` generated props into a `2:1` room makes furniture appear tilted and floating.

### Prompt & Verification Rules
1. **Explicitly specify `2:1 dimetric isometric projection (26.565 degrees, horizontal-to-vertical step ratio 2:1), orthographic parallel edges, zero perspective convergence`** in Comfy Cloud prompts for every furniture and architectural asset.
2. **Mathematically check collinearity with a ruler overlay:**
   - Draw parallel `dx = +2k, dy = +1k` (SE axis) and `dx = -2k, dy = +1k` (SW axis) guide lines over rendered stairs, railings, bed rails, tables, and room wall baseboards.
   - Measure slope error `|dy/dx - 0.5|` on primary horizontal edges. Reject any architectural cut or hero furniture piece whose edge drifts more than **`±1.5°`** (`dy/dx` outside `[0.47, 0.53]`) or bends across a span.
3. **Verticals stay strictly vertical (`dx = 0`):** Walls, table legs, doorframes, and stair balusters must have zero camera pitch/roll convergence.

---

## 4. Painter Depth Sorting & Occlusion Gate (`isCellOccluded`)

### 4.1 Painter Order Rule
In a `2:1` grid where `+x` moves down-right (`SE`) and `+y` moves down-left (`SW`):
- An entity occupying cell `(cx, cy)` (or rect `[minX, maxX) × [minY, maxY)`) lies **strictly behind** a standing piece `r` whenever:

```text
behindPiece = (cx + 1 <= r.minX) || (cy + 1 <= r.minY)
```

- Draw layers in strict order:
  1. Floor plate & flat rugs (`FurnitureDrawLayer.floor`).
  2. Topologically sorted standing furniture, characters, pets, and foreground architectural `railCuts` (`FurnitureDrawLayer.standing`), using the `behindPiece` partial order.
  3. Wall-mounted overlays / upper ceiling trims / floating HUD labels.

### 4.2 Spawn, Wander & Rest Occlusion Gate (`isCellOccluded`)
Never allow a character or pet to spawn, idle, or path-settle in a cell hidden behind tall furniture or a foreground stair railing/archway. Run `isCellOccluded(layout, cell)` before accepting any candidate cell:

1. Compute world foot `(footX, footY)` and mid-torso sample `torsoY = footY - actorMidHeightPt` (e.g., `12 pt` for a `27 pt` pet; `26 pt` for a `60 pt` character).
2. For every same-floor standing furniture piece `item` where `behindPiece == true`:
   - Compute `item`'s world sprite bounding box `[left, right] × [top, bottom]` using the exact mirror-anchor formula in §2.2.
   - Inset `left`, `right`, and `top` by **`12%`** (`mx = sizeW * 0.12`, `myTop = sizeH * 0.12`) so transparent padding never falsely disqualifies adjacent visible cells.
   - If `footX ∈ [left + mx, right - mx]` AND `torsoY ∈ [top + myTop, bottom]`, return **`occluded = true`**.
3. For every same-floor foreground architectural `railCut` with footprint `r`:
   - If the cell sits immediately behind the cut along either grid edge:
     - `(cx + 1 == r.minX && cy >= r.minY && cy < r.maxY)` OR
     - `(cy + 1 == r.minY && cx >= r.minX && cx < r.maxX)`
   - Return **`occluded = true`**.
4. Verify in QA by overlaying an **occluded-cell heat grid** on the live room plate: every green walkable/spawnable cell must keep the actor's head and torso clearly visible.
