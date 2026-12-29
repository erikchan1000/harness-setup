#!/usr/bin/env python3
"""Automated deterministic gate verifier for Rive 2D character pilots.

Supports both Mina SE (`Skirt` / `SkirtBone`) and Theo SE (`Bottom` / `BottomBone`)
by reading `rig_metrics.json` (`parts`, `bones`, optional `character` config).
Encodes all geometric, pixel, rigging, ULEB128, 2D LBS Jacobian, waist-pinning,
wrist solidity, bare-arm/leg poke, `#141826` halo, and clip kinematics invariants.

Usage:
  python3 check_rive_character_gates.py --pilot-dir tools/rive-pilot/mina_se
  python3 check_rive_character_gates.py --pilot-dir tools/rive-pilot/theo_se --check-assets --strict
  python3 check_rive_character_gates.py --pilot-dir tools/rive-pilot/mina_se --strict
"""
from __future__ import annotations

import argparse
import base64
import binascii
import json
import math
import sys
import xml.etree.ElementTree as ET
from collections import Counter, deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

try:
    from scipy import ndimage as _ndi
except ImportError:  # pragma: no cover - optional fallback
    _ndi = None


SPECK_MAX_AREA = 40

CLIP_TO_RML_ALIASES: dict[str, tuple[str, ...]] = {
    "Hips": ("Hips",),
    "Torso": ("Torso",),
    "Head": ("Head",),
    "ArmNear": ("ArmNear", "ShoulderNear"),
    "ForearmNear": ("ForearmNear", "ElbowNear"),
    "HandNear": ("HandNear",),
    "ArmFar": ("ArmFar", "ShoulderFar"),
    "ForearmFar": ("ForearmFar", "ElbowFar"),
    "HandFar": ("HandFar",),
    "ThighNear": ("ThighNear", "HipNear"),
    "ShinNear": ("ShinNear", "KneeNear"),
    "FootNear": ("FootNear",),
    "ThighFar": ("ThighFar", "HipFar"),
    "ShinFar": ("ShinFar", "KneeFar"),
    "FootFar": ("FootFar",),
    "HatBone": ("HatBone",),
    "ScarfBone": ("ScarfBone",),
    "SkirtBone": ("SkirtBone", "BottomBone"),
    "BottomBone": ("BottomBone", "SkirtBone"),
}

BASE_REQUIRED_PARTS = (
    "head_skin",
    "hair_front",
    "torso_hips_skin",
    "arm_near_skin",
    "arm_far_skin",
    "hand_near",
    "hand_far_rest",
    "hand_far_wave_open",
    "leg_near",
    "leg_far",
)


def _load_rgba(path: Path) -> np.ndarray:
    return np.array(Image.open(path).convert("RGBA"))


def _is_blank_png(path: Path, arr: np.ndarray | None = None) -> bool:
    """Return True for <=4x4 sentinels (e.g. transparent_1x1.png) or fully transparent PNGs."""
    if arr is None:
        arr = _load_rgba(path)
    h, w = arr.shape[:2]
    if h <= 4 and w <= 4:
        return True
    return int((arr[..., 3] > 0).sum()) == 0


def _connected_components_8(mask: np.ndarray) -> list[int]:
    """Return pixel areas of all 8-connected True components in a 2D bool mask."""
    if not mask.any():
        return []
    if _ndi is not None:
        lab, cnt = _ndi.label(mask, structure=np.ones((3, 3), dtype=int))
        counts = np.bincount(lab.ravel())
        return [int(counts[i]) for i in range(1, cnt + 1)]

    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    areas: list[int] = []
    ys, xs = np.where(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        q = deque([(sy, sx)])
        visited[sy, sx] = True
        area = 0
        while q:
            cy, cx = q.popleft()
            area += 1
            y0, y1 = max(0, cy - 1), min(h, cy + 2)
            x0, x1 = max(0, cx - 1), min(w, cx + 2)
            for ny in range(y0, y1):
                for nx in range(x0, x1):
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        q.append((ny, nx))
        areas.append(area)
    return areas


def _edt_1d(f: np.ndarray) -> np.ndarray:
    """Exact 1D squared Euclidean distance transform (Felzenszwalb & Huttenlocher)."""
    n = len(f)
    v = np.zeros(n, dtype=np.int32)
    z = np.zeros(n + 1, dtype=np.float64)
    k = 0
    v[0] = 0
    z[0] = -1e18
    z[1] = 1e18
    for q in range(1, n):
        while True:
            r = v[k]
            s = ((f[q] + q * q) - (f[r] + r * r)) / (2.0 * (q - r))
            if s > z[k]:
                break
            k -= 1
        k += 1
        v[k] = q
        z[k] = s
        z[k + 1] = 1e18
    d = np.empty(n, dtype=np.float64)
    k = 0
    for q in range(n):
        while z[k + 1] < q:
            k += 1
        r = v[k]
        diff = q - r
        d[q] = diff * diff + f[r]
    return d


def _edt_2d(binary: np.ndarray) -> np.ndarray:
    """Exact 2D Euclidean distance transform matching scipy.ndimage.distance_transform_edt."""
    if _ndi is not None:
        return _ndi.distance_transform_edt(binary)
    h, w = binary.shape
    f = np.where(binary, 1e18, 0.0)
    for x in range(w):
        f[:, x] = _edt_1d(f[:, x])
    for y in range(h):
        f[y, :] = _edt_1d(f[y, :])
    return np.sqrt(f)


def _exterior_mask(solid: np.ndarray) -> np.ndarray:
    """Return True for exterior transparent pixels (connected to image border, excluding interior holes)."""
    if _ndi is not None:
        return ~_ndi.binary_fill_holes(solid)
    h, w = solid.shape
    ext = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not solid[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not solid[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not ext[ny, nx] and not solid[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))
    return ext


def light_rim_pixels(im: np.ndarray) -> int:
    """Light pixels in the 2.5px exterior edge band sitting OUTSIDE darker ink (pale rim on #141826)."""
    fl = im.astype(np.float64)
    a = fl[..., 3]
    lum = fl[..., 0] * 0.299 + fl[..., 1] * 0.587 + fl[..., 2] * 0.114
    ext = _exterior_mask(a >= 64)
    d = _edt_2d(~ext)
    band = (a > 0) & (d <= 2.5) & (lum > 95)
    ink = (a >= 64) & (lum < 80)
    h, w = a.shape
    n = 0
    for y, x in zip(*np.where(band)):
        y0, y1, x0, x1 = max(0, y - 2), min(h, y + 3), max(0, x - 2), min(w, x + 3)
        if (ink[y0:y1, x0:x1] & (d[y0:y1, x0:x1] > d[y, x] + 0.5)).any():
            n += 1
    return n


def _resolve_part_rect(
    parts: dict[str, Any],
    name: str,
    arr_shape: tuple[int, int],
    artboard_size: tuple[int, int],
    fallbacks: list[str] | None = None,
) -> tuple[int, int, int, int] | None:
    aw, ah = artboard_size
    if name in parts and "rect" in parts[name]:
        rx, ry, rw, rh = parts[name]["rect"]
        if (rh, rw) == arr_shape:
            return int(rx), int(ry), int(rw), int(rh)
    for fb in fallbacks or []:
        if fb in parts and "rect" in parts[fb]:
            rx, ry, rw, rh = parts[fb]["rect"]
            if (rh, rw) == arr_shape:
                return int(rx), int(ry), int(rw), int(rh)
    if arr_shape == (ah, aw):
        return 0, 0, aw, ah
    return None


def _place_mask(
    arr: np.ndarray,
    rect: tuple[int, int, int, int],
    aw: int,
    ah: int,
    thresh: int = 20,
) -> np.ndarray:
    rx, ry, rw, rh = rect
    mask = np.zeros((ah, aw), dtype=bool)
    x0 = max(0, rx)
    y0 = max(0, ry)
    x1 = min(aw, rx + rw)
    y1 = min(ah, ry + rh)
    if x1 <= x0 or y1 <= y0:
        return mask
    sx0, sy0 = x0 - rx, y0 - ry
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    mask[y0:y1, x0:x1] = arr[sy0:sy1, sx0:sx1, 3] > thresh
    return mask


# ---------------------------------------------------------------------------
# Gate 1: Asset Hygiene, Fit, Wrists, Poke, Dark-Bg Halos
# ---------------------------------------------------------------------------
def check_required_base_parts(pilot_dir: Path, metrics: dict) -> list[str]:
    errs: list[str] = []
    assets_dir = pilot_dir / "assets"
    parts = metrics.get("parts", {})
    for part_name in BASE_REQUIRED_PARTS:
        p = (pilot_dir / parts[part_name]["file"]) if part_name in parts else (assets_dir / f"{part_name}.png")
        if not p.exists():
            errs.append(f"MISSING_BASE_ASSET [{part_name}]: expected {p}")
        elif _is_blank_png(p):
            errs.append(f"BLANK_BASE_ASSET [{part_name}]: base anatomy PNG is blank/sentinel")
    return errs


def check_hat_fit(pilot_dir: Path, metrics: dict) -> list[str]:
    """Verify 0 px temple-to-temple air gap between hat and hair while clearing bangs V-part."""
    errs: list[str] = []
    parts = metrics.get("parts", {})
    if "hair_front" not in parts:
        return errs

    aw, ah = [int(v) for v in metrics.get("artboardSize", [600, 800])]
    hair_path = pilot_dir / parts["hair_front"]["file"]
    if not hair_path.exists() or _is_blank_png(hair_path):
        return errs
    hx, hy, hw, hh = [int(v) for v in parts["hair_front"]["rect"]]
    hair_rgba = _load_rgba(hair_path)
    if hair_rgba.shape[:2] != (hh, hw):
        errs.append(
            f"RECT_MISMATCH [hair_front]: image {hair_rgba.shape[1]}x{hair_rgba.shape[0]} != rect {hw}x{hh}"
        )
        return errs
    hair_full = _place_mask(hair_rgba, (hx, hy, hw, hh), aw, ah, thresh=20)

    # Forehead bangs V-part apex (if head_skin present)
    vpart_x = 0
    vpart_y: int | None = None
    sx = sy = sw = sh = 0
    if "head_skin" in parts:
        head_path = pilot_dir / parts["head_skin"]["file"]
        if head_path.exists() and not _is_blank_png(head_path):
            sx, sy, sw, sh = [int(v) for v in parts["head_skin"]["rect"]]
            head_rgba = _load_rgba(head_path)
            if head_rgba.shape[:2] == (sh, sw):
                head_full = _place_mask(head_rgba, (sx, sy, sw, sh), aw, ah, thresh=200)
                vis_face = head_full & (~hair_full)
                y0, y1 = max(hy + 20, sy + 20), min(hy + hh, sy + sh - 40)
                x0, x1 = sx + sw // 4, sx + (3 * sw) // 4
                if y1 > y0 and x1 > x0:
                    ys, xs = np.where(vis_face[y0:y1, x0:x1])
                    if len(ys):
                        i = int(np.argmin(ys))
                        vpart_x, vpart_y = int(xs[i]) + x0, int(ys[i]) + y0

    # Discover ALL hat_front* assets in rig_metrics.json and assets/ (never fail when absent/blank)
    candidates: dict[str, Path] = {}
    for k, spec in parts.items():
        if k == "hat_front" or k.startswith("hat_front_"):
            candidates[k] = pilot_dir / spec["file"]
    assets_dir = pilot_dir / "assets"
    if assets_dir.exists():
        for p in sorted(assets_dir.glob("*hat_front*.png")):
            candidates.setdefault(p.stem, p)

    for hat_name, hat_path in sorted(candidates.items()):
        if not hat_path.exists():
            continue
        hat_rgba = _load_rgba(hat_path)
        if _is_blank_png(hat_path, hat_rgba):
            continue
        hat_rect = _resolve_part_rect(
            parts,
            hat_name,
            hat_rgba.shape[:2],
            (aw, ah),
            fallbacks=["hat_front_default", "hat_front"],
        )
        if hat_rect is None:
            errs.append(
                f"MISSING_RECT [{hat_name}]: cannot place {hat_rgba.shape[1]}x{hat_rgba.shape[0]} on {aw}x{ah}"
            )
            continue
        hat_full = _place_mask(hat_rgba, hat_rect, aw, ah, thresh=20)
        hat_xs = np.where(hat_full.any(axis=0))[0]
        if not len(hat_xs):
            continue

        x_lo = max(int(hat_xs[0]) + 28, hx + 35)
        x_hi = min(int(hat_xs[-1]) - 6, hx + hw - 35)
        head_mid_y = (sy + sh // 2) if ("head_skin" in parts and sh > 0) else (hy + hh // 2)
        gap_cols: list[tuple[int, int]] = []
        if x_lo <= x_hi:
            for x in range(x_lo, x_hi + 1):
                hy_col = np.where(hair_full[:, x])[0]
                ty_col = np.where(hat_full[:, x])[0]
                if len(hy_col) and len(ty_col) and int(hy_col[0]) <= head_mid_y:
                    gap = int(hy_col[0]) - int(ty_col[-1])
                    if gap > 2:
                        gap_cols.append((x, gap))
        if gap_cols:
            max_gap = max(g for _, g in gap_cols)
            errs.append(
                f"HAT_GAP [{hat_name}]: {len(gap_cols)} crown columns have >2px air gap under hat "
                f"(max={max_gap}px, x={gap_cols[0][0]}..{gap_cols[-1][0]})"
            )

        if vpart_y is not None:
            ty_at_part = np.where(hat_full[:, vpart_x])[0]
            if len(ty_at_part) and int(ty_at_part[-1]) >= vpart_y - 3:
                errs.append(
                    f"HAT_VPART_POKE [{hat_name}]: brim y={int(ty_at_part[-1])} too close to "
                    f"forehead V-part apex ({vpart_x},{vpart_y}); need >=4px clearance"
                )
    return errs


def check_wrists(pilot_dir: Path) -> list[str]:
    """Assert 12/12 top wrist rows have solid pixels (alpha > 128) and 0 detached specks."""
    errs: list[str] = []
    assets_dir = pilot_dir / "assets"
    if not assets_dir.exists():
        return errs
    for hname in ("hand_near", "hand_far_rest", "hand_far_wave_open"):
        p = assets_dir / f"{hname}.png"
        if not p.exists():
            errs.append(f"MISSING_HAND_ASSET [{hname}.png]: missing from assets/")
            continue
        arr = _load_rgba(p)
        a = arr[..., 3]
        if a.shape[0] < 12:
            errs.append(f"WRIST_TOO_SHORT [{hname}.png]: height {a.shape[0]}px (<12)")
            continue
        missing_rows = [r for r in range(12) if not (a[r] > 128).any()]
        if missing_rows:
            errs.append(
                f"WRIST_NOT_SOLID [{hname}.png]: {12 - len(missing_rows)}/12 top wrist rows "
                f"have alpha > 128 (missing rows={missing_rows})"
            )
        comp_areas = _connected_components_8(a > 16)
        specks = [s for s in comp_areas if s < SPECK_MAX_AREA]
        if specks:
            errs.append(
                f"WRIST_SPECKS [{hname}.png]: {len(specks)} detached speck(s) (areas={specks[:6]})"
            )
    return errs


def check_bare_arm_and_leg_poke(pilot_dir: Path, metrics: dict, strict: bool = False) -> list[str]:
    """Verify 0 px bare-arm poke above cuff for long sleeves and 0 px bare-leg poke for trouser overlays."""
    errs: list[str] = []
    assets_dir = pilot_dir / "assets"
    if not assets_dir.exists():
        return errs

    aw, ah = [int(v) for v in metrics.get("artboardSize", [600, 800])]
    parts = metrics.get("parts", {})
    bones = metrics.get("bones", {})

    # 1. Long-sleeve bare-arm poke
    for side in ("near", "far"):
        arm_key = f"arm_{side}_skin"
        arm_path = (pilot_dir / parts[arm_key]["file"]) if arm_key in parts else (assets_dir / f"{arm_key}.png")
        if not arm_path.exists():
            if strict:
                errs.append(f"MISSING_BARE_ARM [{arm_key}.png]: required for bare-arm poke check")
            continue
        arm_arr = _load_rgba(arm_path)
        if _is_blank_png(arm_path, arm_arr):
            errs.append(f"BLANK_BARE_ARM [{arm_key}.png]: bare arm skin must not be blank")
            continue
        arm_rect = _resolve_part_rect(
            parts,
            arm_key,
            arm_arr.shape[:2],
            (aw, ah),
            fallbacks=[
                f"outer_sleeve_{side}_default",
                f"outer_sleeve_{side}",
                f"top_sleeve_{side}_default",
                f"top_sleeve_{side}",
            ],
        )
        if arm_rect is None:
            errs.append(
                f"MISSING_RECT [{arm_key}]: cannot map {arm_arr.shape[1]}x{arm_arr.shape[0]} to artboard"
            )
            continue
        arm_mask = _place_mask(arm_arr, arm_rect, aw, ah, thresh=20)
        arm_ys = np.where(arm_mask.any(axis=1))[0]
        if not len(arm_ys):
            continue
        arm_top_y, arm_bot_y = int(arm_ys[0]), int(arm_ys[-1])
        elbow_y = bones.get(f"forearm_{side}", {}).get("y")
        wrist_y = bones.get(f"hand_{side}", {}).get("y")

        sleeve_candidates: dict[str, Path] = {}
        for k, spec in parts.items():
            if (
                k == f"outer_sleeve_{side}"
                or k.startswith(f"outer_sleeve_{side}_")
                or k == f"top_sleeve_{side}"
                or k.startswith(f"top_sleeve_{side}_")
            ):
                sleeve_candidates[k] = pilot_dir / spec["file"]
        for pat in (f"*outer_sleeve_{side}*.png", f"*top_sleeve_{side}*.png"):
            for p in sorted(assets_dir.glob(pat)):
                sleeve_candidates.setdefault(p.stem, p)

        for sl_key, sl_path in sorted(sleeve_candidates.items()):
            if not sl_path.exists():
                continue
            sl_arr = _load_rgba(sl_path)
            if _is_blank_png(sl_path, sl_arr):
                continue
            sl_kind = parts.get(sl_key, {}).get("sleeve_kind")
            if sl_kind in ("short", "sleeveless"):
                continue
            sl_rect = _resolve_part_rect(
                parts,
                sl_key,
                sl_arr.shape[:2],
                (aw, ah),
                fallbacks=[
                    f"outer_sleeve_{side}_default",
                    f"top_sleeve_{side}_default",
                    arm_key,
                ],
            )
            if sl_rect is None:
                errs.append(
                    f"MISSING_RECT [{sl_key}]: cannot map {sl_arr.shape[1]}x{sl_arr.shape[0]} to artboard"
                )
                continue
            sl_mask = _place_mask(sl_arr, sl_rect, aw, ah, thresh=20)
            sl_ys = np.where(sl_mask.any(axis=1))[0]
            if not len(sl_ys):
                continue
            sl_bot_y = int(sl_ys[-1])

            if sl_kind != "long":
                if elbow_y is not None and wrist_y is not None:
                    mid_forearm = float(elbow_y) + 0.50 * (float(wrist_y) - float(elbow_y))
                    if sl_bot_y < mid_forearm:
                        continue  # Short sleeve stopping above mid-forearm
                elif sl_bot_y < arm_top_y + 0.65 * (arm_bot_y - arm_top_y):
                    continue

            cuff_cut_y = sl_bot_y - 6
            if wrist_y is not None:
                cuff_cut_y = min(cuff_cut_y, int(round(float(wrist_y))) + 2)
            if cuff_cut_y <= arm_top_y:
                continue
            # Ensure cuff zone itself has sleeve ink
            cuff_lo = max(0, cuff_cut_y)
            cuff_hi = min(ah, sl_bot_y + 1)
            if not sl_mask[cuff_lo:cuff_hi, :].any():
                continue

            poke_mask = arm_mask[: cuff_cut_y + 1, :] & (~sl_mask[: cuff_cut_y + 1, :])
            poke_px = int(poke_mask.sum())
            if poke_px > 0:
                pys, pxs = np.where(poke_mask)
                errs.append(
                    f"BARE_ARM_POKE [{sl_key} vs {arm_key}]: {poke_px} bare-arm px outside "
                    f"long sleeve above cuff y<={cuff_cut_y} "
                    f"(bbox x={int(pxs.min())}..{int(pxs.max())}, y={int(pys.min())}..{int(pys.max())})"
                )

    # 2. Trouser/tights bare-leg poke
    for side in ("near", "far"):
        leg_key = f"leg_{side}"
        leg_path = (pilot_dir / parts[leg_key]["file"]) if leg_key in parts else (assets_dir / f"{leg_key}.png")
        bl_candidates: dict[str, Path] = {}
        for k, spec in parts.items():
            if k == f"bottom_leg_{side}" or k.startswith(f"bottom_leg_{side}_"):
                bl_candidates[k] = pilot_dir / spec["file"]
        for p in sorted(assets_dir.glob(f"*bottom_leg_{side}*.png")):
            bl_candidates.setdefault(p.stem, p)

        non_blank_bls: list[tuple[str, Path, np.ndarray]] = []
        for bl_key, bl_path in sorted(bl_candidates.items()):
            if not bl_path.exists():
                continue
            bl_arr = _load_rgba(bl_path)
            if not _is_blank_png(bl_path, bl_arr):
                non_blank_bls.append((bl_key, bl_path, bl_arr))

        if not non_blank_bls:
            continue
        if not leg_path.exists():
            errs.append(f"MISSING_BARE_LEG [{leg_key}.png]: required when {non_blank_bls[0][0]} is present")
            continue
        leg_arr = _load_rgba(leg_path)
        leg_rect = _resolve_part_rect(
            parts, leg_key, leg_arr.shape[:2], (aw, ah), fallbacks=[non_blank_bls[0][0]]
        )
        if leg_rect is None:
            errs.append(
                f"MISSING_RECT [{leg_key}]: cannot map {leg_arr.shape[1]}x{leg_arr.shape[0]} to artboard"
            )
            continue
        leg_mask = _place_mask(leg_arr, leg_rect, aw, ah, thresh=20)
        foot_y = bones.get(f"foot_{side}", {}).get("y")

        for bl_key, _bl_path, bl_arr in non_blank_bls:
            bl_rect = _resolve_part_rect(
                parts, bl_key, bl_arr.shape[:2], (aw, ah), fallbacks=[leg_key, f"bottom_leg_{side}_default"]
            )
            if bl_rect is None:
                errs.append(
                    f"MISSING_RECT [{bl_key}]: cannot map {bl_arr.shape[1]}x{bl_arr.shape[0]} to artboard"
                )
                continue
            bl_mask = _place_mask(bl_arr, bl_rect, aw, ah, thresh=20)
            bl_ys = np.where(bl_mask.any(axis=1))[0]
            if not len(bl_ys):
                continue
            bl_bot_y = int(bl_ys[-1])
            ankle_cut_y = bl_bot_y - 6
            if foot_y is not None:
                ankle_cut_y = min(ankle_cut_y, int(round(float(foot_y))))
            if ankle_cut_y <= 0:
                continue
            poke_mask = leg_mask[: ankle_cut_y + 1, :] & (~bl_mask[: ankle_cut_y + 1, :])
            poke_px = int(poke_mask.sum())
            if poke_px > 0:
                pys, pxs = np.where(poke_mask)
                errs.append(
                    f"BARE_LEG_POKE [{bl_key} vs {leg_key}]: {poke_px} bare-leg px outside "
                    f"trouser overlay above ankle y<={ankle_cut_y} "
                    f"(bbox x={int(pxs.min())}..{int(pxs.max())}, y={int(pys.min())}..{int(pys.max())})"
                )

    return errs


def check_dark_bg_halos(pilot_dir: Path, metrics: dict) -> list[str]:
    """Check EVERY non-blank assets/*.png for bright white/cream halo pixels on #141826 dark bg."""
    errs: list[str] = []
    assets_dir = pilot_dir / "assets"
    if not assets_dir.exists():
        return errs

    if (assets_dir / "hair_back.png").exists():
        errs.append("FORBIDDEN_HAIR_BACK_ASSET: assets/hair_back.png must be deleted (single static HairFront only)")

    legacy_rim = metrics.get("character", {}).get("legacy_rim_max_px")
    max_rim_px = min(8, max(0, int(legacy_rim))) if legacy_rim is not None else 0

    for png in sorted(assets_dir.glob("*.png")):
        if png.name == "hair_back.png":
            continue
        arr = _load_rgba(png)
        if _is_blank_png(png, arr):
            continue
        a = arr[..., 3]
        rgb = arr[..., :3].astype(np.float64)
        lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        halo_px = int(((a >= 12) & (a <= 140) & (lum > 235)).sum())
        # Facial interior overlays (eye_*, mouth_*, cheek_*) composite inside HeadSkin and
        # legitimately contain un-outlined white sclera/teeth below dark lashes/lips.
        is_facial_interior = png.name.startswith(("eye_", "mouth_", "cheek_"))
        rim_px = 0 if is_facial_interior else light_rim_pixels(arr)
        if halo_px > max_rim_px:
            errs.append(
                f"DARK_HALO [{png.name}]: {halo_px} bright semi-transparent rim pixels (max {max_rim_px})"
            )
        if rim_px > max_rim_px:
            errs.append(
                f"LIGHT_RIM_HALO [{png.name}]: {rim_px} light rim px outside dark ink on #141826 (max {max_rim_px})"
            )
    return errs


def check_head_hair_interior_slivers(pilot_dir: Path, metrics: dict) -> list[str]:
    """Detect enclosed transparent holes/slivers inside HeadSkin + HairFront."""
    errs: list[str] = []
    parts = metrics.get("parts", {})
    if "head_skin" not in parts or "hair_front" not in parts:
        return errs
    aw, ah = [int(v) for v in metrics.get("artboardSize", [600, 800])]
    solid = np.zeros((ah, aw), dtype=bool)
    for k in ("head_skin", "hair_front"):
        p = pilot_dir / parts[k]["file"]
        if not p.exists() or _is_blank_png(p):
            return errs
        x, y, w, h = [int(v) for v in parts[k]["rect"]]
        arr = _load_rgba(p)
        if arr.shape[:2] != (h, w):
            errs.append(f"RECT_MISMATCH [{k}]: image {arr.shape[1]}x{arr.shape[0]} != rect {w}x{h}")
            return errs
        solid |= _place_mask(arr, (x, y, w, h), aw, ah, thresh=30)

    ext = np.zeros((ah, aw), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(aw):
        for y in (0, ah - 1):
            if not solid[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    for y in range(ah):
        for x in (0, aw - 1):
            if not solid[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < ah and 0 <= nx < aw and not ext[ny, nx] and not solid[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))
    enclosed_holes = (~solid) & (~ext)
    hole_px = int(enclosed_holes.sum())
    if hole_px > 0:
        ys, xs = np.where(enclosed_holes)
        errs.append(
            f"HEAD_HAIR_SLIVER: {hole_px} enclosed transparent gap px inside HeadSkin+HairFront "
            f"(bbox x={int(xs.min())}..{int(xs.max())}, y={int(ys.min())}..{int(ys.max())})"
        )
    return errs


def check_scarf_not_occluded_by_hair(pilot_dir: Path, metrics: dict) -> list[str]:
    """Ensure HairFront (drawn above NeckAccessory) does not cover the scarf collar wrap."""
    errs: list[str] = []
    parts = metrics.get("parts", {})
    if "hair_front" not in parts:
        return errs
    hair_path = pilot_dir / parts["hair_front"]["file"]
    if not hair_path.exists() or _is_blank_png(hair_path):
        return errs

    aw, ah = [int(v) for v in metrics.get("artboardSize", [600, 800])]
    hx, hy, hw, hh = [int(v) for v in parts["hair_front"]["rect"]]
    hair_arr = _load_rgba(hair_path)
    if hair_arr.shape[:2] != (hh, hw):
        return errs
    hair = _place_mask(hair_arr, (hx, hy, hw, hh), aw, ah, thresh=30)

    for nk in sorted(k for k in parts if k == "neck_accessory" or k.startswith("neck_accessory_")):
        scarf_path = pilot_dir / parts[nk]["file"]
        if not scarf_path.exists():
            continue
        scarf_arr = _load_rgba(scarf_path)
        if _is_blank_png(scarf_path, scarf_arr):
            continue
        nx, ny, nw, nh = [int(v) for v in parts[nk]["rect"]]
        if scarf_arr.shape[:2] != (nh, nw):
            continue
        scarf = _place_mask(scarf_arr, (nx, ny, nw, nh), aw, ah, thresh=30)
        collar = scarf.copy()
        collar[ny + int(nh * 0.45) :, :] = False
        collar_px = int(collar.sum())
        if collar_px > 0:
            covered = int((collar & hair).sum())
            ratio = covered / collar_px
            if ratio > 0.35:
                errs.append(
                    f"HAIR_OCCLUDES_SCARF_COLLAR [{nk}]: HairFront covers {covered}/{collar_px} px "
                    f"({ratio * 100:.1f}% > 35%) of NeckAccessory collar wrap"
                )
    return errs


def check_unclipped_crown_and_ear(pilot_dir: Path, metrics: dict) -> list[str]:
    """Ensure hair crown is not flat-clipped at canvas top (y=0) and left ear is not clipped by HairFront."""
    errs: list[str] = []
    parts = metrics.get("parts", {})
    if "hair_front" in parts:
        hair_path = pilot_dir / parts["hair_front"]["file"]
        if hair_path.exists() and not _is_blank_png(hair_path):
            ha = _load_rgba(hair_path)[..., 3] > 20
            if ha[0, :].any():
                errs.append("CLIPPED_HAIR_CROWN: hair_front.png touches top edge y=0 (needs >=1px margin)")
    if "hair_front" in parts and "head_skin" in parts:
        hair_path = pilot_dir / parts["hair_front"]["file"]
        head_path = pilot_dir / parts["head_skin"]["file"]
        if (
            hair_path.exists()
            and head_path.exists()
            and not _is_blank_png(hair_path)
            and not _is_blank_png(head_path)
        ):
            aw, ah = [int(v) for v in metrics.get("artboardSize", [600, 800])]
            hx, hy, hw, hh = [int(v) for v in parts["hair_front"]["rect"]]
            sx, sy, sw, sh = [int(v) for v in parts["head_skin"]["rect"]]
            hair_arr = _load_rgba(hair_path)
            head_arr = _load_rgba(head_path)
            if hair_arr.shape[:2] == (hh, hw) and head_arr.shape[:2] == (sh, sw):
                hair = _place_mask(hair_arr, (hx, hy, hw, hh), aw, ah, thresh=128)
                head = _place_mask(head_arr, (sx, sy, sw, sh), aw, ah, thresh=128)
                ear_mask = np.zeros((ah, aw), dtype=bool)
                ex1 = sx + max(24, int(sw * 0.14))
                ey0, ey1 = sy + int(sh * 0.56), sy + int(sh * 0.80)
                ear_mask[ey0:ey1, sx:ex1] = head[ey0:ey1, sx:ex1]
                ear_px = int(ear_mask.sum())
                if ear_px > 50:
                    cov = int((ear_mask & hair).sum())
                    if cov / ear_px > 0.28:
                        errs.append(
                            f"CLIPPED_EAR: HairFront covers {cov}/{ear_px} px ({cov / ear_px * 100:.1f}% > 28%) of left ear"
                        )
    return errs


def check_skin_tone_sync(pilot_dir: Path) -> list[str]:
    """Ensure face (`head_skin`) and bare body/arm/hand sprites share one synced skin tone."""
    errs: list[str] = []
    assets_dir = pilot_dir / "assets"
    skin_parts = (
        "head_skin",
        "torso_hips_skin",
        "arm_near_skin",
        "arm_far_skin",
        "hand_near",
        "hand_far_rest",
        "hand_far_wave_open",
    )
    medians: dict[str, np.ndarray] = {}
    for name in skin_parts:
        p = assets_dir / f"{name}.png"
        if not p.exists():
            continue
        arr = _load_rgba(p)
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        m = (arr[..., 3] >= 240) & (lum >= 140)
        if int(m.sum()) < 20:
            continue
        medians[name] = np.median(arr[m][:, :3].astype(np.float64), axis=0)

    if "head_skin" not in medians:
        return errs
    head_med = medians["head_skin"]
    for name, med in medians.items():
        if name == "head_skin":
            continue
        dist = float(np.linalg.norm(med - head_med))
        limit = 4.5 if name == "torso_hips_skin" else 8.0
        if dist > limit:
            errs.append(
                f"SKIN_TONE_MISMATCH [{name}]: med=#{int(med[0]):02X}{int(med[1]):02X}{int(med[2]):02X} "
                f"vs head_skin=#{int(head_med[0]):02X}{int(head_med[1]):02X}{int(head_med[2]):02X} "
                f"(RGB dist={dist:.2f} > {limit:.1f})"
            )
    return errs


# ---------------------------------------------------------------------------
# ULEB128 & 2D LBS Rig Math Helpers
# ---------------------------------------------------------------------------
def decode_uleb128(data: bytes) -> tuple[list[int], bool]:
    """Decode unsigned LEB128 varint sequence; returns (values, valid)."""
    out: list[int] = []
    i = 0
    n = len(data)
    while i < n:
        val = 0
        shift = 0
        while True:
            if i >= n:
                return out, False
            b = data[i]
            i += 1
            val |= (b & 0x7F) << shift
            if (b & 0x80) == 0:
                break
            shift += 7
            if shift > 28:
                return out, False
        out.append(val)
    return out, True


def encode_uleb128(values: list[int]) -> bytes:
    buf = bytearray()
    for n in values:
        v = n
        while v >= 0x80:
            buf.append((v & 0x7F) | 0x80)
            v >>= 7
        buf.append(v)
    return bytes(buf)


def _decode_vertex_weights(v_el: ET.Element, tendon_bone_ids: list[str]) -> dict[str, int]:
    """Decode packed 4-lane Rive <Weight values=... indices=...> into {boneId: weight_0_255}."""
    w_el = v_el.find("Weight")
    if w_el is None:
        return {}
    values = int(w_el.attrib.get("values", "0"))
    indices = int(w_el.attrib.get("indices", "0"))
    out: dict[str, int] = {}
    for lane in range(4):
        t_idx = (indices >> (8 * lane)) & 0xFF
        w_val = (values >> (8 * lane)) & 0xFF
        if t_idx > 0 and t_idx <= len(tendon_bone_ids) and w_val > 0:
            bid = tendon_bone_ids[t_idx - 1]
            out[bid] = out.get(bid, 0) + w_val
    return out


def _cubic_bezier_eval(t: float, x1: float, y1: float, x2: float, y2: float) -> float:
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(24):
        u = 0.5 * (lo + hi)
        omt = 1.0 - u
        bx = 3.0 * omt * omt * u * x1 + 3.0 * omt * u * u * x2 + u * u * u
        if bx < t:
            lo = u
        else:
            hi = u
    u = 0.5 * (lo + hi)
    omt = 1.0 - u
    return 3.0 * omt * omt * u * y1 + 3.0 * omt * u * u * y2 + u * u * u


def _eval_track(keys: list[dict[str, Any]], frame: float) -> float:
    if not keys:
        return 0.0
    if frame <= keys[0]["f"]:
        return float(keys[0]["v"])
    if frame >= keys[-1]["f"]:
        return float(keys[-1]["v"])
    for k0, k1 in zip(keys, keys[1:]):
        f0, f1 = float(k0["f"]), float(k1["f"])
        if f0 <= frame <= f1:
            v0, v1 = float(k0["v"]), float(k1["v"])
            interp = k0.get("interp", "linear")
            if interp == "hold" or f1 <= f0:
                return v0
            s = (frame - f0) / (f1 - f0)
            if interp == "cubic" and "cubic" in k0:
                x1, y1, x2, y2 = [float(c) for c in k0["cubic"]]
                s = _cubic_bezier_eval(s, x1, y1, x2, y2)
            return v0 + (v1 - v0) * s
    return float(keys[-1]["v"])


def _load_all_clips(pilot_dir: Path) -> dict[str, dict[str, Any]]:
    clips_dir = pilot_dir / "clips"
    out: dict[str, dict[str, Any]] = {}
    if not clips_dir.exists():
        return out
    for jf in sorted(clips_dir.glob("*.json")):
        data = json.loads(jf.read_text())
        for c in data.get("clips", []):
            out[c["name"]] = c
    return out


class _RmlSkeleton:
    """2D FK solver over the `<Node name="Root">` bone hierarchy in scene.rml."""

    def __init__(self, rml_root: ET.Element):
        self.root_x = 0.0
        self.root_y = 0.0
        self.root_bones: list[ET.Element] = []
        self.bones_by_name: dict[str, ET.Element] = {}
        self.bones_by_id: dict[str, ET.Element] = {}
        self.children_of: dict[ET.Element, list[ET.Element]] = {}

        root_node = None
        for node in rml_root.iter("Node"):
            if node.attrib.get("name") == "Root":
                root_node = node
                break
        if root_node is not None:
            self.root_x = float(root_node.attrib.get("x", "0.0"))
            self.root_y = float(root_node.attrib.get("y", "0.0"))
            for ch in root_node:
                if ch.tag in ("RootBone", "Bone"):
                    self.root_bones.append(ch)
                    self._index_bone(ch)

    def _index_bone(self, el: ET.Element) -> None:
        name = el.attrib.get("name", "")
        bid = el.attrib.get("id", "")
        if name:
            self.bones_by_name[name] = el
        if bid:
            self.bones_by_id[bid] = el
        kids: list[ET.Element] = []
        for ch in el:
            if ch.tag in ("RootBone", "Bone"):
                kids.append(ch)
                self._index_bone(ch)
        self.children_of[el] = kids

    def _resolve_rml_name(self, clip_bone: str) -> str | None:
        if clip_bone in self.bones_by_name:
            return clip_bone
        for alias in CLIP_TO_RML_ALIASES.get(clip_bone, ()):
            if alias in self.bones_by_name:
                return alias
        return None

    def world_transforms(
        self, clip_deltas: dict[str, dict[str, float]] | None = None
    ) -> dict[str, tuple[float, float, float, float, float, float]]:
        """Return `{boneId: (xx, xy, yx, yy, tx, ty)}` in world space for given delta pose."""
        deltas_by_rml: dict[str, dict[str, float]] = {}
        if clip_deltas:
            for cb, d in clip_deltas.items():
                rml_name = self._resolve_rml_name(cb)
                if rml_name:
                    deltas_by_rml[rml_name] = d

        out: dict[str, tuple[float, float, float, float, float, float]] = {}

        def dfs(
            el: ET.Element,
            pxx: float,
            pxy: float,
            pyx: float,
            pyy: float,
            ptx: float,
            pty: float,
            p_angle: float,
            p_len: float,
        ) -> None:
            name = el.attrib.get("name", "")
            bid = el.attrib.get("id", "")
            d = deltas_by_rml.get(name, {})
            if el.tag == "RootBone":
                lx = float(el.attrib.get("x", "0.0")) + d.get("dx", 0.0)
                ly = float(el.attrib.get("y", "0.0")) + d.get("dy", 0.0)
            else:
                lx = p_len + d.get("dx", 0.0)
                ly = d.get("dy", 0.0)
            lrot = float(el.attrib.get("rotation", "0.0")) + math.radians(d.get("dRot", 0.0))
            llen = float(el.attrib.get("length", "0.0")) + d.get("dLen", 0.0)
            tx = pxx * lx + pyx * ly + ptx
            ty = pxy * lx + pyy * ly + pty
            w_angle = p_angle + lrot
            xx = math.cos(w_angle)
            xy = math.sin(w_angle)
            yx = -xy
            yy = xx
            if bid:
                out[bid] = (xx, xy, yx, yy, tx, ty)
            for ch in self.children_of.get(el, []):
                dfs(ch, xx, xy, yx, yy, tx, ty, w_angle, llen)

        for rb in self.root_bones:
            dfs(rb, 1.0, 0.0, 0.0, 1.0, self.root_x, self.root_y, 0.0, 0.0)
        return out


class _ParsedMesh:
    """Parsed skinned `<Mesh>` ready for ULEB128 & 2D LBS triangle evaluation."""

    def __init__(self, img_name: str, mesh_el: ET.Element):
        self.img_name = img_name
        self.mesh_name = mesh_el.attrib.get("name", img_name)
        self.mesh_el = mesh_el
        self.verts: list[tuple[float, float]] = []
        self.weights: list[list[tuple[str, float]]] = []
        self.tendons: list[tuple[str, tuple[float, float, float, float, float, float]]] = []
        self.skin_tx = 0.0
        self.skin_ty = 0.0
        self.tris: np.ndarray = np.zeros((0, 3), dtype=np.int32)
        self.rest_pts: np.ndarray = np.zeros((0, 2), dtype=np.float64)
        self.rest_area2: np.ndarray = np.zeros((0,), dtype=np.float64)
        self.inv_binds: list[tuple[str, tuple[float, float, float, float, float, float]]] = []

    def parse_and_validate(self) -> list[str]:
        errs: list[str] = []
        skin_el = self.mesh_el.find("Skin")
        if skin_el is None:
            return [f"MISSING_SKIN [{self.img_name}.{self.mesh_name}]: <Mesh> missing <Skin>"]
        self.skin_tx = float(skin_el.attrib.get("tx", "0.0"))
        self.skin_ty = float(skin_el.attrib.get("ty", "0.0"))
        tendon_els = skin_el.findall("Tendon")
        tendon_bone_ids: list[str] = []
        for t in tendon_els:
            bid = t.attrib["boneId"]
            tendon_bone_ids.append(bid)
            mat = (
                float(t.attrib["xx"]),
                float(t.attrib["xy"]),
                float(t.attrib["yx"]),
                float(t.attrib["yy"]),
                float(t.attrib["tx"]),
                float(t.attrib["ty"]),
            )
            self.tendons.append((bid, mat))
            # Invert 2D affine bind transform
            xx, xy, yx, yy, tx, ty = mat
            det = xx * yy - yx * xy
            if abs(det) < 1e-9:
                errs.append(f"SINGULAR_TENDON [{self.img_name}.{self.mesh_name}]: tendon {bid} det=0")
                return errs
            ixx = yy / det
            ixy = -xy / det
            iyx = -yx / det
            iyy = xx / det
            itx = -(ixx * tx + iyx * ty)
            ity = -(ixy * tx + iyy * ty)
            self.inv_binds.append((bid, (ixx, ixy, iyx, iyy, itx, ity)))

        v_els = [c for c in self.mesh_el if c.tag in ("ContourMeshVertex", "MeshVertex")]
        n_verts = len(v_els)
        if n_verts < 3:
            errs.append(f"TOO_FEW_VERTS [{self.img_name}.{self.mesh_name}]: n_verts={n_verts}")
            return errs

        for v in v_els:
            vx = float(v.attrib["x"])
            vy = float(v.attrib["y"])
            self.verts.append((vx, vy))
            w_dict = _decode_vertex_weights(v, tendon_bone_ids)
            total = sum(w_dict.values())
            if total <= 0:
                # Fallback to first tendon if unweighted
                w_norm = [(tendon_bone_ids[0], 1.0)] if tendon_bone_ids else []
            else:
                w_norm = [(bid, w / float(total)) for bid, w in w_dict.items()]
            self.weights.append(w_norm)

        # Decode ULEB128 triangleIndexBytes
        b64 = self.mesh_el.attrib.get("triangleIndexBytes", "")
        if not b64:
            errs.append(f"MISSING_TRIANGLES [{self.img_name}.{self.mesh_name}]: empty triangleIndexBytes")
            return errs
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            errs.append(f"INVALID_BASE64 [{self.img_name}.{self.mesh_name}]: {exc}")
            return errs
        indices, ok = decode_uleb128(raw)
        if not ok or not indices:
            errs.append(
                f"INVALID_ULEB128 [{self.img_name}.{self.mesh_name}]: malformed ULEB128 varint stream"
            )
            return errs
        if raw != encode_uleb128(indices):
            errs.append(
                f"NONCANONICAL_ULEB128 [{self.img_name}.{self.mesh_name}]: triangleIndexBytes not canonical ULEB128"
            )
        if len(indices) % 3 != 0:
            errs.append(
                f"INVALID_TRIANGLE_COUNT [{self.img_name}.{self.mesh_name}]: {len(indices)} indices not divisible by 3"
            )
            return errs
        if max(indices) >= n_verts or min(indices) < 0:
            errs.append(
                f"OOB_TRIANGLE_INDEX [{self.img_name}.{self.mesh_name}]: index range {min(indices)}..{max(indices)} "
                f"outside 0..{n_verts - 1}"
            )
            return errs

        self.tris = np.array(indices, dtype=np.int32).reshape(-1, 3)
        self.rest_pts = np.array(
            [(self.skin_tx + vx, self.skin_ty + vy) for vx, vy in self.verts],
            dtype=np.float64,
        )
        self.rest_area2 = _triangle_signed_area2(self.rest_pts, self.tris)
        if (np.abs(self.rest_area2) <= 1e-6).any():
            n_deg = int((np.abs(self.rest_area2) <= 1e-6).sum())
            errs.append(
                f"DEGENERATE_REST_TRIANGLES [{self.img_name}.{self.mesh_name}]: {n_deg} zero-area rest triangles"
            )
        return errs

    def deform(self, world_bones: dict[str, tuple[float, float, float, float, float, float]]) -> np.ndarray:
        """Compute deformed 2D world coordinates for every vertex via 2D LBS."""
        inv_map = dict(self.inv_binds)
        skin_mats: dict[str, tuple[float, float, float, float, float, float]] = {}
        for bid, (ixx, ixy, iyx, iyy, itx, ity) in inv_map.items():
            wxx, wxy, wyx, wyy, wtx, wty = world_bones.get(
                bid, dict(self.tendons)[bid]
            )
            mxx = wxx * ixx + wyx * ixy
            mxy = wxy * ixx + wyy * ixy
            myx = wxx * iyx + wyx * iyy
            myy = wxy * iyx + wyy * iyy
            mtx = wxx * itx + wyx * ity + wtx
            mty = wxy * itx + wyy * ity + wty
            skin_mats[bid] = (mxx, mxy, myx, myy, mtx, mty)

        pts = np.zeros_like(self.rest_pts)
        for idx in range(len(self.rest_pts)):
            bx, by = self.rest_pts[idx]
            ox = oy = 0.0
            for bid, w in self.weights[idx]:
                mxx, mxy, myx, myy, mtx, mty = skin_mats[bid]
                ox += w * (mxx * bx + myx * by + mtx)
                oy += w * (mxy * bx + myy * by + mty)
            pts[idx, 0] = ox
            pts[idx, 1] = oy
        return pts


def _triangle_signed_area2(pts: np.ndarray, tris: np.ndarray) -> np.ndarray:
    p0 = pts[tris[:, 0]]
    p1 = pts[tris[:, 1]]
    p2 = pts[tris[:, 2]]
    return (p1[:, 0] - p0[:, 0]) * (p2[:, 1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (p2[:, 0] - p0[:, 0])


def _sample_clip_poses(clips: dict[str, dict[str, Any]]) -> list[tuple[str, dict[str, dict[str, float]]]]:
    """Collect rest pose plus all keyframe poses across body clips (SitDown, StandUp, Sit, Sleep, Walk, Wave, ...)."""
    poses: list[tuple[str, dict[str, dict[str, float]]]] = [("rest", {})]
    priority = ["SitDown", "StandUp", "Sit", "Sleep", "Walk", "Wave"]
    ordered_names = [n for n in priority if n in clips] + [
        n for n in sorted(clips) if n not in priority and clips[n].get("layer") == "body"
    ]
    for cname in ordered_names:
        clip = clips[cname]
        bones = clip.get("bones", {})
        frames = sorted(
            {float(k["f"]) for tr in bones.values() for ks in tr.values() for k in ks}
        )
        for fr in frames:
            deltas: dict[str, dict[str, float]] = {}
            for bn, tr in bones.items():
                deltas[bn] = {prop: _eval_track(ks, fr) for prop, ks in tr.items()}
            poses.append((f"{cname}@f{int(fr)}", deltas))
    return poses


# ---------------------------------------------------------------------------
# Gate 2: RML Uniqueness, Waist-Pinning, ULEB128 & 2D LBS Jacobian Math
# ---------------------------------------------------------------------------
def check_scene_rml(
    pilot_dir: Path,
    metrics: dict,
    clips_by_name: dict[str, dict[str, Any]] | None = None,
    strict: bool = False,
) -> list[str]:
    """Verify uniqueness, no HairBack, waist-pinning, ULEB128, and 0 inverted LBS triangles."""
    errs: list[str] = []
    rml_path = pilot_dir / "scene.rml"
    if not rml_path.exists():
        return [f"MISSING_RML: {rml_path} does not exist"]
    rml_text = rml_path.read_text()
    try:
        rml_root = ET.fromstring(rml_text)
    except ET.ParseError as exc:
        return [f"INVALID_RML_XML: {rml_path}: {exc}"]

    parent_of: dict[ET.Element, ET.Element] = {
        ch: parent for parent in rml_root.iter() for ch in parent
    }

    # 0. Transparent artboard (zero direct <Fill> child on <Artboard>)
    for ab in rml_root.iter("Artboard"):
        direct_fills = [ch for ch in ab if ch.tag == "Fill"]
        if direct_fills:
            fill_names = [f.attrib.get("name", "<unnamed>") for f in direct_fills]
            errs.append(
                f"OPAQUE_ARTBOARD_FILL: <Artboard name={ab.attrib.get('name', '?')!r}> has direct <Fill> child "
                f"{fill_names} (character .riv must have transparent backdrop)"
            )

    # 1. Duplicate Image names & forbidden HairBack
    img_els = [el for el in rml_root.iter("Image") if "name" in el.attrib]
    img_names = [el.attrib["name"] for el in img_els]
    dups = sorted(k for k, c in Counter(img_names).items() if c > 1)
    if dups:
        errs.append(f"DUPLICATE_IMAGES in scene.rml: {dups}")
    if "HairBack" in img_names:
        errs.append("FORBIDDEN_HAIR_BACK: HairBack image still present in scene.rml (keep single static HairFront)")

    # 2. Duplicate Bone/RootBone names & forbidden HairBackBone
    bone_els = [el for el in rml_root.iter() if el.tag in ("Bone", "RootBone") and "name" in el.attrib]
    bone_names = [el.attrib["name"] for el in bone_els]
    bdups = sorted(k for k, c in Counter(bone_names).items() if c > 1)
    if bdups:
        errs.append(f"DUPLICATE_BONES in scene.rml: {bdups}")
    if "HairBackBone" in bone_names:
        errs.append("FORBIDDEN_HAIR_BACK_BONE: HairBackBone still present in scene.rml (hair must be static)")

    # 3. Required single images (generalized Skirt vs Bottom)
    char_cfg = metrics.get("character", {})
    cfg_lower = char_cfg.get("lower_garment_node")
    if cfg_lower in ("Skirt", "Bottom"):
        lower_node = cfg_lower
    elif "Bottom" in img_names and "Skirt" not in img_names:
        lower_node = "Bottom"
    else:
        lower_node = "Skirt"

    for req in ("HeadSkin", "HairFront", lower_node, "TorsoHipsSkin"):
        if img_names.count(req) != 1:
            errs.append(f"REQUIRED_SINGLE_IMAGE [{req}]: found {img_names.count(req)} copies (expected 1)")

    # 4. SkirtBone / BottomBone MUST be parented directly inside <Bone name="Torso">
    expected_lower_bone = char_cfg.get("lower_garment_bone") or (
        "BottomBone" if lower_node == "Bottom" else "SkirtBone"
    )
    lower_bone_els = [el for el in bone_els if el.attrib["name"] in ("SkirtBone", "BottomBone")]
    if not lower_bone_els:
        errs.append(f"MISSING_LOWER_BONE: {expected_lower_bone} not found in scene.rml skeleton")
    else:
        for lbel in lower_bone_els:
            parent = parent_of.get(lbel)
            pname = parent.attrib.get("name") if parent is not None else None
            ptag = parent.tag if parent is not None else None
            if ptag not in ("Bone", "RootBone") or pname != "Torso":
                errs.append(
                    f"LOWER_BONE_BAD_PARENT [{lbel.attrib['name']}]: parent is <{ptag} name={pname!r}> "
                    "(must be parented directly inside Torso, never Hips)"
                )

    # 5. Waist-pinning vertex weight verification on Skirt/Bottom, WaistAccessory (if present), TorsoHipsSkin
    waistband_bottom_y = float(char_cfg.get("waistband_bottom_y", 458.0))
    torso_el = next((el for el in bone_els if el.attrib["name"] == "Torso"), None)
    torso_id = torso_el.attrib.get("id", "") if torso_el is not None else ""
    lower_bone_ids = {el.attrib.get("id", "") for el in lower_bone_els}

    img_by_name: dict[str, ET.Element] = {}
    for el in img_els:
        img_by_name.setdefault(el.attrib["name"], el)

    waist_targets = [lower_node, "TorsoHipsSkin"]
    if "WaistAccessory" in img_by_name:
        waist_targets.append("WaistAccessory")

    for target_name in waist_targets:
        img_el = img_by_name.get(target_name)
        if img_el is None:
            continue
        mesh_el = img_el.find("Mesh")
        if mesh_el is None:
            errs.append(
                f"RIGID_WAIST_MESH [{target_name}]: image must have a 2-bone skinned <Mesh> [Torso, {expected_lower_bone}]"
            )
            continue
        skin_el = mesh_el.find("Skin")
        if skin_el is None:
            errs.append(f"MISSING_SKIN [{target_name}]: <Mesh> missing <Skin>")
            continue
        tendon_ids = [t.attrib["boneId"] for t in skin_el.findall("Tendon")]
        if torso_id not in tendon_ids or not any(lb in tendon_ids for lb in lower_bone_ids):
            errs.append(
                f"WAIST_SKIN_BONES [{target_name}]: tendons {tendon_ids} must include Torso ({torso_id}) "
                f"and {expected_lower_bone} ({sorted(lower_bone_ids)})"
            )
            continue
        skin_ty = float(skin_el.attrib.get("ty", img_el.attrib.get("y", "0.0")))
        v_els = [c for c in mesh_el if c.tag in ("ContourMeshVertex", "MeshVertex")]
        bad_verts: list[str] = []
        for v in v_els:
            wy = skin_ty + float(v.attrib["y"])
            if wy <= waistband_bottom_y:
                wmap = _decode_vertex_weights(v, tendon_ids)
                w_torso = wmap.get(torso_id, 0)
                w_other = sum(val for bid, val in wmap.items() if bid != torso_id)
                if w_torso != 255 or w_other != 0:
                    bad_verts.append(f"{v.attrib.get('name', '?')}@{wy:.1f}={wmap}")
        if bad_verts:
            errs.append(
                f"WAIST_PIN_ERROR [{target_name}]: {len(bad_verts)} vertex/vertices with cy+y<={waistband_bottom_y:.1f} "
                f"lack exact [Torso=255, {expected_lower_bone}=0]: {bad_verts[:4]}"
            )

    # 6. State machine checks (BlinkSleep, reset="true", optional reduceMotion)
    anim_states = list(rml_root.iter("AnimationState"))
    if not any(
        any(la.attrib.get("id") == st.attrib.get("animationId") and la.attrib.get("name") == "BlinkSleep"
            for la in rml_root.iter("LinearAnimation"))
        or st.attrib.get("name") == "BlinkSleep"
        for st in anim_states
    ) and 'name="BlinkSleep"' not in rml_text:
        errs.append("MISSING_BLINK_SLEEP: BlinkLayer must include BlinkSleep state")
    if 'reset="true"' not in rml_text:
        errs.append('MISSING_STATE_RESET: Blink/FallAsleep states should set reset="true"')

    has_reduce_motion = bool(char_cfg.get("reduce_motion")) or any(
        vp.attrib.get("name") == "reduceMotion" for vp in rml_root.iter("ViewModelPropertyBoolean")
    )
    if has_reduce_motion:
        if not any(vp.attrib.get("name") == "reduceMotion" for vp in rml_root.iter("ViewModelPropertyBoolean")):
            errs.append("MISSING_REDUCE_MOTION_VM: ViewModelPropertyBoolean name='reduceMotion' missing in scene.rml")
        rml_anim_names = {la.attrib.get("name", "") for la in rml_root.iter("LinearAnimation")}
        for rest_name in ("IdleRest", "SitRest", "SleepRest", "BlinkRest"):
            if rest_name not in rml_anim_names:
                errs.append(f"MISSING_REDUCE_MOTION_ANIM [{rest_name}]: missing from scene.rml")

    # 7. Leg hip reach in rig_metrics.json
    bones = metrics.get("bones", {})
    parts = metrics.get("parts", {})
    for leg_k, bone_k in (("leg_near", "thigh_near"), ("leg_far", "thigh_far")):
        if leg_k in parts and bone_k in bones:
            leg_top = float(parts[leg_k]["rect"][1])
            hip_y = float(bones[bone_k]["y"])
            if leg_top > hip_y + 10.0:
                errs.append(
                    f"SHORT_THIGH [{leg_k}]: rect top y={leg_top} is {leg_top - hip_y:.1f}px below "
                    f"{bone_k} hip pivot y={hip_y:.1f} (must reach within 10px of hip pivot)"
                )

    # 8. ULEB128 & 2D LBS Inverted-Triangle Jacobian Math across rest + all clip peak poses
    parsed_meshes: list[_ParsedMesh] = []
    for img_el in img_els:
        iname = img_el.attrib["name"]
        for mesh_el in img_el.findall("Mesh"):
            pm = _ParsedMesh(iname, mesh_el)
            m_errs = pm.parse_and_validate()
            errs.extend(m_errs)
            if not m_errs:
                parsed_meshes.append(pm)

    if parsed_meshes:
        skel = _RmlSkeleton(rml_root)
        clips = clips_by_name if clips_by_name is not None else _load_all_clips(pilot_dir)
        poses = _sample_clip_poses(clips)
        reported_mesh_errors: set[str] = set()
        for pose_name, deltas in poses:
            w_bones = skel.world_transforms(deltas)
            for pm in parsed_meshes:
                m_key = f"{pm.img_name}.{pm.mesh_name}"
                if m_key in reported_mesh_errors:
                    continue
                def_pts = pm.deform(w_bones)
                def_area2 = _triangle_signed_area2(def_pts, pm.tris)
                flipped = (def_area2 * pm.rest_area2 <= 0.0) | (np.abs(def_area2) <= 1e-6)
                if flipped.any():
                    cnt = int(flipped.sum())
                    ratios = def_area2[flipped] / np.where(
                        np.abs(pm.rest_area2[flipped]) > 1e-9, pm.rest_area2[flipped], 1.0
                    )
                    errs.append(
                        f"LBS_INVERTED_TRIANGLES [{m_key} @ {pose_name}]: "
                        f"{cnt} inverted/collapsed triangle(s) (min area ratio={float(ratios.min()):.3f})"
                    )
                    reported_mesh_errors.add(m_key)

    return errs


# ---------------------------------------------------------------------------
# Gate 5: Clip Kinematics, ReduceMotion & GroundShadow Contact
# ---------------------------------------------------------------------------
def _check_sit_sleep_shadow_contact(
    pilot_dir: Path,
    metrics: dict,
    all_clips: dict[str, dict[str, Any]],
) -> list[str]:
    """Verify Sit/Sleep lower-garment/pelvis opaque bottom is within <= 2 px of GroundShadow."""
    errs: list[str] = []
    rml_path = pilot_dir / "scene.rml"
    if not rml_path.exists():
        return errs
    try:
        rml_root = ET.fromstring(rml_path.read_text())
    except ET.ParseError:
        return errs

    shadow_el = next((s for s in rml_root.iter("Shape") if s.attrib.get("name") == "GroundShadow"), None)
    if shadow_el is None:
        return errs
    ellipse_el = shadow_el.find("Ellipse")
    if ellipse_el is None:
        return errs
    shadow_y = float(shadow_el.attrib.get("y", "742.0"))
    base_shadow_h = float(ellipse_el.attrib.get("height", "24.0"))

    asset_files = {
        ia.attrib["id"]: ia.attrib["file"]
        for ia in rml_root.iter("ImageAsset")
        if "id" in ia.attrib and "file" in ia.attrib
    }
    char_cfg = metrics.get("character", {})
    cfg_lower = char_cfg.get("lower_garment_node")
    img_els = {el.attrib["name"]: el for el in rml_root.iter("Image") if "name" in el.attrib}
    lower_node = cfg_lower if cfg_lower in img_els else ("Bottom" if "Bottom" in img_els else "Skirt")

    target_img = None
    target_mesh_el = None
    target_rgba = None
    for cand in (lower_node, "TorsoHipsSkin"):
        el = img_els.get(cand)
        if el is None:
            continue
        mesh_el = el.find("Mesh")
        if mesh_el is None:
            continue
        aid = el.attrib.get("assetId", "")
        rel_file = asset_files.get(aid)
        if not rel_file:
            continue
        png_path = pilot_dir / rel_file
        if not png_path.exists():
            continue
        rgba = _load_rgba(png_path)
        if _is_blank_png(png_path, rgba):
            continue
        target_img = el
        target_mesh_el = mesh_el
        target_rgba = rgba
        break

    if target_img is None or target_mesh_el is None or target_rgba is None:
        return errs

    pm = _ParsedMesh(target_img.attrib["name"], target_mesh_el)
    if pm.parse_and_validate():
        return errs

    # Collect bottom-most opaque pixel per column in world rest space
    h_img, w_img = target_rgba.shape[:2]
    alpha = target_rgba[..., 3] > 20
    sample_pts: list[tuple[float, float]] = []
    for col in range(w_img):
        ys = np.where(alpha[:, col])[0]
        if len(ys):
            row = int(ys[-1])
            wx = pm.skin_tx + (col + 0.5 - w_img / 2.0)
            wy = pm.skin_ty + (row + 0.5 - h_img / 2.0)
            sample_pts.append((wx, wy))
    if not sample_pts:
        return errs

    # Precompute barycentric mapping (tri_idx, b0, b1, b2) in rest mesh for each bottom-edge pixel
    tri_map: list[tuple[int, float, float, float]] = []
    for px, py in sample_pts:
        best = None
        for ti, (i0, i1, i2) in enumerate(pm.tris):
            x0, y0 = pm.rest_pts[i0]
            x1, y1 = pm.rest_pts[i1]
            x2, y2 = pm.rest_pts[i2]
            denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(denom) < 1e-9:
                continue
            b0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / denom
            b1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / denom
            b2 = 1.0 - b0 - b1
            if b0 >= -1e-4 and b1 >= -1e-4 and b2 >= -1e-4:
                best = (ti, b0, b1, b2)
                break
        if best is None:
            dists = np.sum((pm.rest_pts - np.array([px, py])) ** 2, axis=1)
            vi = int(np.argmin(dists))
            ti = int(np.where((pm.tris == vi).any(axis=1))[0][0])
            row_t = pm.tris[ti]
            best = (ti, float(row_t[0] == vi), float(row_t[1] == vi), float(row_t[2] == vi))
        tri_map.append(best)

    skel = _RmlSkeleton(rml_root)
    for cname in ("Sit", "Sleep"):
        if cname not in all_clips:
            continue
        clip = all_clips[cname]
        bones = clip.get("bones", {})
        shadow_tracks = clip.get("shadow", {})
        frames = sorted({0.0} | {float(k["f"]) for tr in bones.values() for ks in tr.values() for k in ks})
        for fr in frames:
            deltas = {bn: {prop: _eval_track(ks, fr) for prop, ks in tr.items()} for bn, tr in bones.items()}
            def_pts = pm.deform(skel.world_transforms(deltas))
            def_ys = [
                b0 * def_pts[pm.tris[ti, 0], 1]
                + b1 * def_pts[pm.tris[ti, 1], 1]
                + b2 * def_pts[pm.tris[ti, 2], 1]
                for ti, b0, b1, b2 in tri_map
            ]
            garment_bot_y = max(def_ys)
            scale_y = _eval_track(shadow_tracks["scaleY"], fr) if "scaleY" in shadow_tracks else 1.0
            dy_sh = _eval_track(shadow_tracks["dy"], fr) if "dy" in shadow_tracks else 0.0
            sh_h = base_shadow_h * scale_y
            shadow_top = (shadow_y + dy_sh) - sh_h / 2.0
            shadow_bot = (shadow_y + dy_sh) + sh_h / 2.0
            gap = shadow_top - garment_bot_y
            sink = garment_bot_y - shadow_bot
            if gap > 2.0:
                errs.append(
                    f"SHADOW_GAP [{cname}@f{int(fr)}]: {target_img.attrib['name']} bottom y={garment_bot_y:.1f} "
                    f"is {gap:.1f}px above GroundShadow top y={shadow_top:.1f} (>2.0px)"
                )
                break
            if sink > 2.0:
                errs.append(
                    f"SHADOW_SINK [{cname}@f{int(fr)}]: {target_img.attrib['name']} bottom y={garment_bot_y:.1f} "
                    f"sinks {sink:.1f}px below GroundShadow bottom y={shadow_bot:.1f} (>2.0px)"
                )
                break
    return errs


def check_clips(pilot_dir: Path, metrics: dict | None = None, strict: bool = False) -> list[str]:
    """Verify cozy motion restraint, static hair, knee bend cap, Sleep eyes, reduceMotion, and shadow contact."""
    errs: list[str] = []
    clips_dir = pilot_dir / "clips"
    if not clips_dir.exists():
        if strict:
            return [f"MISSING_CLIPS_DIR: {clips_dir} does not exist"]
        return errs

    all_clips = _load_all_clips(pilot_dir)
    if strict and not all_clips:
        errs.append(f"EMPTY_CLIPS_DIR: no clips found in {clips_dir}")

    for name, c in all_clips.items():
        bones = c.get("bones", {})
        shadow = c.get("shadow", {})

        # Static hair rule
        if "HairBackBone" in bones:
            errs.append(f"STATIC_HAIR_VIOLATION [{name}]: HairBackBone track still present")

        # Loop wrap check
        if c.get("loop") == "loop":
            dur = c["durationFrames"]
            for bn, tracks in bones.items():
                for prop, keys in tracks.items():
                    if not keys or abs(keys[0]["v"] - keys[-1]["v"]) > 1e-6 or keys[-1]["f"] != dur:
                        errs.append(f"LOOP_WRAP [{name}.{bn}.{prop}]: does not wrap cleanly at f{dur}")
            for prop, keys in shadow.items():
                if not keys or abs(keys[0]["v"] - keys[-1]["v"]) > 1e-6 or keys[-1]["f"] != dur:
                    errs.append(f"LOOP_WRAP [{name}.shadow.{prop}]: does not wrap cleanly at f{dur}")

        # Max velocity pop check (<= 25 deg/frame)
        for bn, tracks in bones.items():
            drot = tracks.get("dRot", [])
            for k0, k1 in zip(drot, drot[1:]):
                df = max(1, k1["f"] - k0["f"])
                vel = abs(k1["v"] - k0["v"]) / df
                if vel > 25.0:
                    errs.append(
                        f"VELOCITY_POP [{name}.{bn}]: {vel:.1f} deg/f between f{k0['f']}..f{k1['f']} (>25)"
                    )

    # Walk restraint checks
    if "Walk" in all_clips:
        wb = all_clips["Walk"].get("bones", {})
        for arm in ("ArmNear", "ArmFar"):
            vals = [abs(k["v"]) for k in wb.get(arm, {}).get("dRot", [])]
            if vals and max(vals) > 10.5:
                errs.append(f"WALK_ARMS_WIDE [{arm}]: max |dRot|={max(vals):.1f} deg (>10.5 deg cozy cap)")
        head_vals = [abs(k["v"]) for k in wb.get("Head", {}).get("dRot", [])]
        if head_vals and max(head_vals) > 1.8:
            errs.append(f"WALK_HEAD_WOBBLE: max |Head.dRot|={max(head_vals):.1f} deg (>1.8 deg)")
        scarf_vals = [abs(k["v"]) for k in wb.get("ScarfBone", {}).get("dRot", [])]
        if scarf_vals and max(scarf_vals) > 0.1:
            errs.append(f"WALK_SCARF_WOBBLE: max |ScarfBone.dRot|={max(scarf_vals):.1f} deg (must be static 0.0 deg)")

    # Happy arm orientation & hand hygiene (front-facing ArmNear, static hands, zero wave_open blob)
    if "Happy" in all_clips:
        hb = all_clips["Happy"].get("bones", {})
        arm_near_vals = [float(k["v"]) for k in hb.get("ArmNear", {}).get("dRot", [])]
        if arm_near_vals and max(arm_near_vals) > 15.0:
            errs.append(
                f"HAPPY_ARM_BACKWARD_TWIST: max Happy.ArmNear.dRot={max(arm_near_vals):.1f} deg "
                "(>15 deg twists near arm behind back; keep front-facing tuck)"
            )
        for hn in ("HandNear", "HandFar"):
            h_vals = [abs(float(k["v"])) for k in hb.get(hn, {}).get("dRot", [])]
            if h_vals and max(h_vals) > 0.1:
                errs.append(f"HAPPY_HAND_ROT [{hn}]: max |dRot|={max(h_vals):.1f} deg (expected 0.0 deg)")
        for k in all_clips["Happy"].get("solos", {}).get("handFar", []):
            if k.get("v") == "wave_open":
                errs.append("HAPPY_WAVE_OPEN_BLOB: Happy must keep shaded 'rest' hand, never 'wave_open'")
                break

    # Wave hand hygiene (Option 1 bouncy chibi wave uses shaded hand_far_rest, never wave_open blob)
    if "Wave" in all_clips:
        for k in all_clips["Wave"].get("solos", {}).get("handFar", []):
            if k.get("v") == "wave_open":
                errs.append("WAVE_BLOB_HAND: Wave must keep shaded 'rest' hand, never 'wave_open' blob")
                break

    # SitDown / StandUp knee bend cap (<= +58 deg prevents LBS inverted triangles)
    for cname in ("SitDown", "StandUp"):
        if cname in all_clips:
            cb = all_clips[cname].get("bones", {})
            for shin in ("ShinNear", "ShinFar"):
                vals = [k["v"] for k in cb.get(shin, {}).get("dRot", [])]
                if vals and max(vals) > 58.0:
                    errs.append(
                        f"KNEE_INVERSION_RISK [{cname}.{shin}]: max dRot={max(vals):.1f} deg "
                        "(>58 deg causes LBS negative-area triangles)"
                    )

    # Sleep triple-lock clip checks
    if "Sleep" in all_clips:
        s_eyes = all_clips["Sleep"].get("solos", {}).get("eyes", [])
        if not s_eyes or s_eyes[0].get("v") != "closed":
            errs.append("SLEEP_EYES_OPEN: Sleep clip must key solos.eyes='closed' at f0")
    if "BlinkSleep" not in all_clips:
        errs.append("MISSING_BLINK_SLEEP_CLIP: idle_blink.json must define BlinkSleep")
    if "Face_Sleep" in all_clips:
        fs = all_clips["Face_Sleep"]
        if fs.get("loop") != "loop":
            errs.append(f"FACE_SLEEP_NOT_LOOP: Face_Sleep loop={fs.get('loop')!r} (expected 'loop')")
        m_keys = fs.get("solos", {}).get("mouth", [])
        if m_keys and m_keys[0].get("v") == "sleepy":
            errs.append("FACE_SLEEP_YAWN_MOUTH: Face_Sleep should use peaceful 'idle' mouth, not open-yawn 'sleepy'")

    # reduceMotion rest clips check (when configured in rig_metrics, scene.rml, or clips)
    rml_path = pilot_dir / "scene.rml"
    rml_has_rm = rml_path.exists() and 'name="reduceMotion"' in rml_path.read_text()
    metrics_has_rm = bool((metrics or {}).get("character", {}).get("reduce_motion"))
    clips_have_rm = any(k in all_clips for k in ("IdleRest", "SitRest", "SleepRest", "BlinkRest"))
    if rml_has_rm or metrics_has_rm or clips_have_rm:
        for rname, want_eye in (
            ("IdleRest", "open"),
            ("SitRest", "open"),
            ("SleepRest", "closed"),
            ("BlinkRest", "open"),
        ):
            if rname not in all_clips:
                errs.append(f"MISSING_REDUCE_MOTION_CLIP [{rname}]: reduceMotion rest clip missing")
                continue
            rc = all_clips[rname]
            for bn, tracks in rc.get("bones", {}).items():
                for prop, keys in tracks.items():
                    vals = [float(k["v"]) for k in keys]
                    if vals and (max(vals) - min(vals)) > 1e-6:
                        errs.append(
                            f"REDUCE_MOTION_OSCILLATION [{rname}.{bn}.{prop}]: rest clip must be static "
                            f"(span={max(vals) - min(vals):.3f})"
                        )
            eyes_keys = rc.get("solos", {}).get("eyes", [])
            if eyes_keys and eyes_keys[0].get("v") != want_eye:
                errs.append(
                    f"REDUCE_MOTION_EYES [{rname}]: eyes={eyes_keys[0].get('v')!r} (expected {want_eye!r})"
                )

    # Sit / Sleep GroundShadow contact check
    if metrics is not None:
        errs.extend(_check_sit_sleep_shadow_contact(pilot_dir, metrics, all_clips))

    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify Rive 2D character pilot gates.")
    ap.add_argument("--pilot-dir", required=True, type=Path, help="Path to tools/rive-pilot/<char>")
    ap.add_argument("--check-assets", action="store_true", help="Run asset hygiene, fit, wrist, poke, and halo gates")
    ap.add_argument("--check-rig", action="store_true", help="Run RML uniqueness, waist-pin, ULEB128, and LBS math gates")
    ap.add_argument("--check-clips", action="store_true", help="Run clip kinematics, reduceMotion, and shadow contact gates")
    ap.add_argument("--strict", action="store_true", help="Fail on missing base assets or missing clips directory")
    args = ap.parse_args()

    pilot_dir = args.pilot_dir.resolve()
    metrics_path = pilot_dir / "rig_metrics.json"
    if not metrics_path.exists():
        print(f"FAIL: missing {metrics_path}", file=sys.stderr)
        return 1
    metrics = json.loads(metrics_path.read_text())

    run_all = not (args.check_assets or args.check_rig or args.check_clips)
    do_assets = run_all or args.check_assets
    do_rig = run_all or args.check_rig
    do_clips = run_all or args.check_clips

    errors: list[str] = []
    if do_assets:
        if args.strict:
            errors.extend(check_required_base_parts(pilot_dir, metrics))
        errors.extend(check_hat_fit(pilot_dir, metrics))
        errors.extend(check_head_hair_interior_slivers(pilot_dir, metrics))
        errors.extend(check_scarf_not_occluded_by_hair(pilot_dir, metrics))
        errors.extend(check_unclipped_crown_and_ear(pilot_dir, metrics))
        errors.extend(check_wrists(pilot_dir))
        errors.extend(check_skin_tone_sync(pilot_dir))
        errors.extend(check_bare_arm_and_leg_poke(pilot_dir, metrics, strict=args.strict))
        errors.extend(check_dark_bg_halos(pilot_dir, metrics))

    if do_rig:
        errors.extend(check_scene_rml(pilot_dir, metrics, strict=args.strict))

    if do_clips:
        errors.extend(check_clips(pilot_dir, metrics=metrics, strict=args.strict))

    if errors:
        print(f"RIVE_CHARACTER_GATES FAIL ({len(errors)} issues):")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"RIVE_CHARACTER_GATES PASS (0 issues) — {pilot_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
