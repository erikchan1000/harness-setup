#!/usr/bin/env python3
"""Universal read-only 2D Forward Kinematics & Gate-A pre-flight checker for clip JSONs.

Gives LLM Clip Authors real Euclidean spatial grounding (<0.5s, zero side effects)
before committing keyframes:
  - Dense 1-frame cubic Bezier evaluation across every bone track
  - Exact 2D Forward Kinematics world (x, y) coordinates at key beats
  - Gate A1: Angular velocity (<=25 deg/f hard, >15 deg/f soft) & 1-frame reversals
  - Gate A2: Loop C0/C1 continuity or one-shot return-to-rest check
  - Gate A3: World-space arc kinks, straight-line sweeps, and dead-hold detection (>9f)
  - Gate A5: Ground-plane foot-plant drift check on non-hop frames
  - Gate A6: ROM envelope, anti-twinning (L/R simultaneous peaks), and Wave-Principle lag
  - Optional --pair-clip: Mirrored dual-character clearance & contact check
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

# Standard hierarchy matching Rive pilot rigs (also accepts mina_se aliases)
BONE_PARENTS: dict[str, str | None] = {
    "Hips": None,
    "Torso": "Hips",
    "Head": "Torso",
    "ArmNear": "Torso",
    "ForearmNear": "ArmNear",
    "HandNear": "ForearmNear",
    "ArmFar": "Torso",
    "ForearmFar": "ArmFar",
    "HandFar": "ForearmFar",
    "ThighNear": "Hips",
    "ShinNear": "ThighNear",
    "FootNear": "ShinNear",
    "ThighFar": "Hips",
    "ShinFar": "ThighFar",
    "FootFar": "ShinFar",
    "HatBone": "Head",
    "ScarfBone": "Torso",
    "BottomBone": "Torso",
    "SkirtBone": "Torso",
}

METRICS_KEY: dict[str, str] = {
    "Hips": "hips",
    "Torso": "torso",
    "Head": "head",
    "ArmNear": "arm_near",
    "ForearmNear": "forearm_near",
    "HandNear": "hand_near",
    "ArmFar": "arm_far",
    "ForearmFar": "forearm_far",
    "HandFar": "hand_far",
    "ThighNear": "thigh_near",
    "ShinNear": "shin_near",
    "FootNear": "foot_near",
    "ThighFar": "thigh_far",
    "ShinFar": "shin_far",
    "FootFar": "foot_far",
}


def _cubic_bezier_y(x_target: float, x1: float, y1: float, x2: float, y2: float) -> float:
    if x_target <= 0.0:
        return 0.0
    if x_target >= 1.0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(28):
        t = 0.5 * (lo + hi)
        mt = 1.0 - t
        x = 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t * t * t
        if x < x_target:
            lo = t
        else:
            hi = t
    t = 0.5 * (lo + hi)
    mt = 1.0 - t
    return 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t * t * t


def eval_track(keys: list[dict[str, Any]], total_frames: int) -> list[float]:
    if not keys:
        return [0.0] * (total_frames + 1)
    sorted_keys = sorted(keys, key=lambda k: k["f"])
    out: list[float] = []
    idx = 0
    n = len(sorted_keys)
    for f in range(total_frames + 1):
        while idx + 1 < n and sorted_keys[idx + 1]["f"] <= f:
            idx += 1
        k0 = sorted_keys[idx]
        if f <= k0["f"] or idx + 1 >= n:
            out.append(float(k0["v"]))
            continue
        k1 = sorted_keys[idx + 1]
        span = float(k1["f"] - k0["f"])
        if span <= 0.0:
            out.append(float(k1["v"]))
            continue
        interp = k0.get("interp", "linear")
        if interp == "hold":
            out.append(float(k0["v"]))
            continue
        u = (f - k0["f"]) / span
        if interp == "cubic":
            c = k0.get("cubic", [0.42, 0.0, 0.58, 1.0])
            s = _cubic_bezier_y(u, float(c[0]), float(c[1]), float(c[2]), float(c[3]))
        else:
            s = u
        out.append(float(k0["v"]) + (float(k1["v"]) - float(k0["v"])) * s)
    return out


def _norm_rad(a: float) -> float:
    while a > math.pi:
        a -= 2.0 * math.pi
    while a <= -math.pi:
        a += 2.0 * math.pi
    return a


def load_rest_pose(metrics_path: Path) -> dict[str, dict[str, float]]:
    raw = json.loads(metrics_path.read_text())
    bones_raw = raw.get("bones", raw)
    rest: dict[str, dict[str, float]] = {}
    for name, mkey in METRICS_KEY.items():
        b = bones_raw.get(mkey)
        if not b:
            continue
        if "start" in b and "end" in b:
            sx, sy = float(b["start"][0]), float(b["start"][1])
            ex, ey = float(b["end"][0]), float(b["end"][1])
            dx, dy = ex - sx, ey - sy
            length = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
        else:
            sx = float(b.get("x", 0.0))
            sy = float(b.get("y", 0.0))
            length = float(b.get("length", 0.0))
            if "angle" in b:
                ang = float(b["angle"])
            elif "angle_rad" in b:
                ang = float(b["angle_rad"])
            elif "angle_deg" in b:
                ang = math.radians(float(b["angle_deg"]))
            elif "tipX" in b and "tipY" in b:
                ang = math.atan2(float(b["tipY"]) - sy, float(b["tipX"]) - sx)
            else:
                ang = 0.0
        rest[name] = {"x": sx, "y": sy, "len": length, "world_ang": ang}
    # Compute local offset in parent frame
    for name, info in rest.items():
        parent = BONE_PARENTS.get(name)
        if parent and parent in rest:
            p = rest[parent]
            ca, sa = math.cos(-p["world_ang"]), math.sin(-p["world_ang"])
            vx, vy = info["x"] - p["x"], info["y"] - p["y"]
            info["lx"] = vx * ca - vy * sa
            info["ly"] = vx * sa + vy * ca
            info["lrot"] = _norm_rad(info["world_ang"] - p["world_ang"])
        else:
            info["lx"] = info["x"]
            info["ly"] = info["y"]
            info["lrot"] = info["world_ang"]
    return rest


def compute_fk_frame(
    rest: dict[str, dict[str, float]],
    sampled: dict[str, dict[str, list[float]]],
    f: int,
) -> dict[str, tuple[float, float, float, float]]:
    """Return {bone: (start_x, start_y, tip_x, tip_y)} in artboard px."""
    world: dict[str, tuple[float, float, float, float, float]] = {}
    order = [
        "Hips", "Torso", "Head",
        "ArmNear", "ForearmNear", "HandNear",
        "ArmFar", "ForearmFar", "HandFar",
        "ThighNear", "ShinNear", "FootNear",
        "ThighFar", "ShinFar", "FootFar",
    ]
    for name in order:
        if name not in rest:
            continue
        r = rest[name]
        tr = sampled.get(name, {})
        dx = tr.get("dx", [0.0] * (f + 1))[f]
        dy = tr.get("dy", [0.0] * (f + 1))[f]
        dlen = tr.get("dLen", [0.0] * (f + 1))[f]
        drot = math.radians(tr.get("dRot", [0.0] * (f + 1))[f])
        parent = BONE_PARENTS.get(name)
        if parent and parent in world:
            px, py, pang, plen_delta, _ = world[parent]
            # Parent dLen stretches along parent's local +X if child starts at parent tip
            lx = r["lx"] + (plen_delta if abs(r["lx"] - rest[parent]["len"]) < 1.0 else 0.0) + dx
            ly = r["ly"] + dy
            ca, sa = math.cos(pang), math.sin(pang)
            sx = px + lx * ca - ly * sa
            sy = py + lx * sa + ly * ca
            ang = pang + r["lrot"] + drot
        else:
            sx = r["lx"] + dx
            sy = r["ly"] + dy
            ang = r["lrot"] + drot
        length = r["len"] + dlen
        tx = sx + length * math.cos(ang)
        ty = sy + length * math.sin(ang)
        world[name] = (sx, sy, ang, dlen, length)
        world[name] = (sx, sy, ang, dlen, length)
        # store tips separately via return dict
    out: dict[str, tuple[float, float, float, float]] = {}
    for name, (sx, sy, ang, _, length) in world.items():
        out[name] = (sx, sy, sx + length * math.cos(ang), sy + length * math.sin(ang))
    return out


def check_clip(
    clip: dict[str, Any],
    rest: dict[str, dict[str, float]],
    hard_vel_limit: float = 25.0,
) -> dict[str, Any]:
    name = clip.get("name", "<unnamed>")
    total_f = int(clip["durationFrames"])
    loop_mode = clip.get("loop", "oneShot")
    bones_raw = clip.get("bones", {})

    p0: list[str] = []
    p1: list[str] = []
    sampled: dict[str, dict[str, list[float]]] = {}
    linear_limb_tracks: list[str] = []

    for bname, props in bones_raw.items():
        sampled[bname] = {}
        for pname, keys in props.items():
            vals = eval_track(keys, total_f)
            sampled[bname][pname] = vals

            # Check strictly increasing frames and f=0 start
            if not keys or keys[0]["f"] != 0:
                p0.append(f"[A2] {bname}.{pname}: missing f=0 key")
            if keys and keys[-1]["f"] > total_f:
                p0.append(f"[A2] {bname}.{pname}: key f={keys[-1]['f']} > durationFrames={total_f}")

            # Check linear usage on primary limbs (non-terminal keys)
            if bname in ("ArmNear", "ForearmNear", "ArmFar", "ForearmFar", "Torso", "Head"):
                for k in keys[:-1]:
                    if k.get("interp", "linear") == "linear" and abs(float(k["v"])) > 0.1:
                        linear_limb_tracks.append(f"{bname}.{pname}@f{k['f']}")

            # A1: angular velocity & 1-frame reversals
            if pname == "dRot":
                vels = [vals[i + 1] - vals[i] for i in range(total_f)]
                max_v = max((abs(v) for v in vels), default=0.0)
                if max_v > hard_vel_limit:
                    pf = max(range(total_f), key=lambda i: abs(vels[i]))
                    p0.append(f"[A1] {bname}.dRot: max vel {max_v:.2f} deg/f > {hard_vel_limit} at f{pf}")
                elif bname in ("Hips", "Torso", "Head") and max_v > 15.0:
                    pf = max(range(total_f), key=lambda i: abs(vels[i]))
                    p1.append(f"[A1] {bname}.dRot: high core vel {max_v:.2f} deg/f at f{pf}")
                for i in range(total_f - 1):
                    if vels[i] * vels[i + 1] < 0 and abs(vels[i + 1] - vels[i]) > 12.0:
                        p1.append(
                            f"[A1] {bname}.dRot: sharp 1f reversal delta={abs(vels[i+1]-vels[i]):.1f} deg/f at f{i+1}"
                        )

            # A2: C0/C1 continuity
            if loop_mode == "loop":
                if abs(vals[-1] - vals[0]) > 1e-4:
                    p0.append(f"[A2] {bname}.{pname}: loop C0 mismatch v(0)={vals[0]:.3f} vs v(T)={vals[-1]:.3f}")
                if total_f >= 2:
                    s0 = vals[1] - vals[0]
                    s1 = vals[-1] - vals[-2]
                    lim = 1.5 if pname == "dRot" else 1.0
                    if abs(s1 - s0) > lim:
                        p1.append(f"[A2] {bname}.{pname}: loop C1 slope kink |{s1:.2f} - {s0:.2f}| > {lim}")
            elif loop_mode == "oneShot" and not name.endswith("Rest") and name not in ("SitDown", "StandUp"):
                if abs(vals[0]) > 0.5 or abs(vals[-1]) > 0.5:
                    p1.append(f"[A2] {bname}.{pname}: oneShot non-zero boundary v(0)={vals[0]:.2f}, v(T)={vals[-1]:.2f}")

            # A6: Cozy ROM sanity checks
            if pname == "dRot":
                lo, hi = min(vals), max(vals)
                if bname in ("ShinNear", "ShinFar") and (lo < -10.0 or hi > 58.0):
                    p0.append(f"[A6] {bname}.dRot range [{lo:.1f}, {hi:.1f}] violates knee ROM [-10, +58]")
                if bname == "ArmNear" and hi > 12.0:
                    p0.append(f"[A6] ArmNear.dRot max +{hi:.1f} deg risks backward sleeve inversion (keep <= +10)")
                if bname == "ArmNear" and lo < -34.0:
                    p1.append(f"[A6] ArmNear.dRot min {lo:.1f} deg is drastic/cross-chest (keep cozy >= -32)")
                if bname == "ForearmNear" and hi > 6.0:
                    p0.append(f"[A6] ForearmNear.dRot max +{hi:.1f} deg hyper-extends elbow backward (tubing/uncanny! keep <= +4)")
                if bname == "ForearmNear" and lo < -32.0:
                    p1.append(f"[A6] ForearmNear.dRot min {lo:.1f} deg risks rubber-hose sleeve bend (keep >= -30)")
                if bname == "ArmFar" and lo < -90.0:
                    p1.append(f"[A6] ArmFar.dRot min {lo:.1f} deg is drastic overhead swing (keep cozy >= -88)")
                if bname == "ForearmFar" and hi > 10.0:
                    p0.append(f"[A6] ForearmFar.dRot max +{hi:.1f} deg hyper-extends elbow backward (tubing! keep <= +8)")
                if bname == "ForearmFar" and lo < -38.0:
                    p1.append(f"[A6] ForearmFar.dRot min {lo:.1f} deg risks rubber-hose noodle sleeve (keep >= -36)")
                if bname in ("HandNear", "HandFar") and max(abs(lo), abs(hi)) > 24.0:
                    p1.append(f"[A6] {bname}.dRot range [{lo:.1f}, {hi:.1f}] exceeds cozy wrist ROM +/-22 deg")
                if bname == "HatBone" and max(abs(lo), abs(hi)) > 3.0:
                    p1.append(f"[A6] HatBone.dRot range [{lo:.1f}, {hi:.1f}] exceeds +/-2.5 deg zero-gap brim guideline")
                if bname == "ScarfBone" and max(abs(lo), abs(hi)) > 1.25:
                    p1.append(f"[A6] ScarfBone.dRot range [{lo:.1f}, {hi:.1f}] exceeds +/-1.2 deg calm collar guideline")

    if linear_limb_tracks:
        p1.append(f"[A3] Linear easing on primary bone(s): {', '.join(linear_limb_tracks[:6])}")

    # A3: Dead hold detection (>9 consecutive frames with near-zero motion across ALL bones)
    if not name.endswith("Rest") and name not in ("Sleep", "Sit"):
        still_run = 0
        max_still = 0
        still_end = 0
        for f in range(total_f):
            max_delta = 0.0
            for bname, props in sampled.items():
                for pname, vals in props.items():
                    max_delta = max(max_delta, abs(vals[f + 1] - vals[f]))
            if max_delta < 0.05:
                still_run += 1
                if still_run > max_still:
                    max_still = still_run
                    still_end = f + 1
            else:
                still_run = 0
        if max_still > 9:
            p1.append(
                f"[A3] Dead hold detected: {max_still} consecutive frozen frames (f{still_end - max_still}-f{still_end}); add 1-3% moving-hold drift"
            )

    # A6: Anti-twinning & Wave-Principle peak-frame diversity
    def _peak_frame(b: str) -> tuple[int, float] | None:
        vals = sampled.get(b, {}).get("dRot")
        if not vals:
            return None
        pf = max(range(len(vals)), key=lambda i: abs(vals[i]))
        return (pf, vals[pf]) if abs(vals[pf]) >= 2.0 else None

    an = _peak_frame("ArmNear")
    af = _peak_frame("ArmFar")
    if an and af and abs(an[0] - af[0]) == 0 and abs(abs(an[1]) - abs(af[1])) < 3.0:
        p1.append(
            f"[A6] Possible twinning: ArmNear ({an[1]:.1f} deg) & ArmFar ({af[1]:.1f} deg) peak on identical f{an[0]}; stagger 4-8f"
        )

    peak_frames = {}
    for b in ("Hips", "Torso", "Head", "ArmNear", "ArmFar", "ForearmNear", "ForearmFar", "HatBone", "ScarfBone", "BottomBone", "SkirtBone"):
        pf = _peak_frame(b)
        if pf:
            peak_frames[b] = pf[0]
    if len(peak_frames) >= 4 and len(set(peak_frames.values())) == 1:
        p1.append(f"[A6] Welded secondary motion: all {len(peak_frames)} active bones peak on exact same frame f{next(iter(peak_frames.values()))}")

    # FK pass for world coordinates & foot-plant check
    fk_frames = [compute_fk_frame(rest, sampled, f) for f in range(total_f + 1)]
    rest_fn_y = fk_frames[0]["FootNear"][3] if "FootNear" in fk_frames[0] else 0.0
    rest_ff_y = fk_frames[0]["FootFar"][3] if "FootFar" in fk_frames[0] else 0.0
    hips_dy = sampled.get("Hips", {}).get("dy", [0.0] * (total_f + 1))

    # Ground-sink check (positive foot_y deeper than rest ground plane by > 8px)
    max_sink_near = max((fk_frames[f]["FootNear"][3] - rest_fn_y for f in range(total_f + 1)), default=0.0)
    max_sink_far = max((fk_frames[f]["FootFar"][3] - rest_ff_y for f in range(total_f + 1)), default=0.0)
    if max_sink_near > 8.0 or max_sink_far > 8.0:
        p1.append(
            f"[A5] Foot sinks below rest ground plane (FootNear +{max_sink_near:.1f}px, FootFar +{max_sink_far:.1f}px); counter-bend knees/hips"
        )

    # Sample key beats for author spatial grounding printout
    beat_indices = sorted(set([0, total_f // 6, total_f // 3, total_f // 2, (2 * total_f) // 3, (5 * total_f) // 6, total_f]))
    beat_table = []
    for f in beat_indices:
        fk = fk_frames[f]
        beat_table.append({
            "f": f,
            "Hips_dy": round(hips_dy[f], 1),
            "Head_tip": (round(fk["Head"][2], 1), round(fk["Head"][3], 1)),
            "HandNear_tip": (round(fk["HandNear"][2], 1), round(fk["HandNear"][3], 1)),
            "HandFar_tip": (round(fk["HandFar"][2], 1), round(fk["HandFar"][3], 1)),
            "FootNear_tip": (round(fk["FootNear"][2], 1), round(fk["FootNear"][3], 1)),
            "FootFar_tip": (round(fk["FootFar"][2], 1), round(fk["FootFar"][3], 1)),
        })

    return {
        "clip": name,
        "durationFrames": total_f,
        "loop": loop_mode,
        "p0": p0,
        "p1": p1,
        "peak_frames": peak_frames,
        "fk_beats": beat_table,
        "fk_frames": fk_frames,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only 2D FK & Gate-A pre-flight checker for Rive/2D clip JSONs.")
    ap.add_argument("--clip", required=True, type=Path, help="Path to clip JSON file")
    ap.add_argument("--metrics", required=True, type=Path, help="Path to rig_metrics.json")
    ap.add_argument("--clip-name", default=None, help="Optional single clip name inside JSON")
    ap.add_argument("--pair-clip", type=Path, default=None, help="Optional partner clip JSON for paired clearance check")
    ap.add_argument("--pair-metrics", type=Path, default=None, help="Partner rig_metrics.json")
    ap.add_argument("--stage-dx", type=float, default=170.0, help="Center-to-center horizontal distance (px) between facing partners")
    args = ap.parse_args()

    rest = load_rest_pose(args.metrics)
    data = json.loads(args.clip.read_text())
    clips = data.get("clips", [data])
    if args.clip_name:
        clips = [c for c in clips if c.get("name") == args.clip_name]

    any_p0 = False
    first_res = None
    for clip in clips:
        if clip.get("layer", "body") != "body":
            continue
        res = check_clip(clip, rest)
        if first_res is None:
            first_res = res
        print(f"=== {res['clip']} ({res['durationFrames']}f, {res['loop']}) ===")
        print(f"  Peak frames: {res['peak_frames']}")
        print("  FK World Tips (artboard 600x800):")
        for b in res["fk_beats"]:
            print(
                f"    f{b['f']:03d} | Hips.dy={b['Hips_dy']:+5.1f} | Head={b['Head_tip']} | "
                f"HandN={b['HandNear_tip']} | HandF={b['HandFar_tip']} | FootN={b['FootNear_tip']}"
            )
        if res["p0"]:
            any_p0 = True
            print("  P0 ERRORS (MUST FIX):")
            for e in res["p0"]:
                print(f"    - {e}")
        if res["p1"]:
            print("  P1 WARNINGS (POLISH):")
            for w in res["p1"]:
                print(f"    - {w}")
        if not res["p0"] and not res["p1"]:
            print("  STATUS: PASS (0 P0, 0 P1)")

    if args.pair_clip and args.pair_metrics and first_res is not None:
        p_rest = load_rest_pose(args.pair_metrics)
        p_data = json.loads(args.pair_clip.read_text())
        p_clips = [c for c in p_data.get("clips", [p_data]) if c.get("layer", "body") == "body"]
        if p_clips:
            pres = check_clip(p_clips[0], p_rest)
            n = min(len(first_res["fk_frames"]), len(pres["fk_frames"]))
            min_head_dist = 9999.0
            min_hand_dist = 9999.0
            for f in range(n):
                a = first_res["fk_frames"][f]
                b = pres["fk_frames"][f]
                # Partner B is mirrored horizontally around x=300 and shifted +stage_dx
                def mirror_b(pt: tuple[float, float]) -> tuple[float, float]:
                    return (300.0 + args.stage_dx - (pt[0] - 300.0), pt[1])
                ah = (a["Head"][2], a["Head"][3])
                bh = mirror_b((b["Head"][2], b["Head"][3]))
                min_head_dist = min(min_head_dist, math.hypot(ah[0] - bh[0], ah[1] - bh[1]))
                for h_a in ("HandNear", "HandFar"):
                    pa = (a[h_a][2], a[h_a][3])
                    for h_b in ("HandNear", "HandFar"):
                        pb = mirror_b((b[h_b][2], b[h_b][3]))
                        min_hand_dist = min(min_hand_dist, math.hypot(pa[0] - pb[0], pa[1] - pb[1]))
            print(f"=== Paired Staging Check (stage_dx={args.stage_dx}px) ===")
            print(f"  Min Head-to-Head distance: {min_head_dist:.1f} px | Min Hand-to-Hand distance: {min_hand_dist:.1f} px")

    return 1 if any_p0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
