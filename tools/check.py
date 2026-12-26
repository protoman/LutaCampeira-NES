#!/usr/bin/env python3
"""Validate fighter data. Errors fail the build."""
import json, sys
from pathlib import Path

MOTIONS = {None, "qcf", "qcb", "dp", "charge_b_f", "charge_d_u", "mash"}

def check(f):
    errors = []
    for key in ("health", "walk_speed", "hurt_boxes", "frames", "moves"):
        if key not in f:
            errors.append(f"missing key: {key}")
    if errors:
        return errors
    for required in ("idle", "jump", "crouch", "block", "cblock"):
        if required not in f["frames"]:
            errors.append(f"missing frame: {required}")
    for fid, fr in f["frames"].items():
        if not Path(f"art/poses/{fr['pose']:02d}.png").exists():
            errors.append(f"frame {fid}: no pose image {fr['pose']}")
        if fr["hurt"] not in f["hurt_boxes"]:
            errors.append(f"frame {fid}: unknown hurt box {fr['hurt']}")
    cycle = f.get("idle_cycle", ["idle"] * 8)
    if len(cycle) != 8 or any(n not in f["frames"] for n in cycle):
        errors.append("idle_cycle needs 8 known frames")
    for key in ("walk_forward", "walk_back"):
        cycle = f.get(key, [])
        if len(cycle) != 4 or any(n not in f["frames"] for n in cycle):
            errors.append(f"{key} needs 4 known frames")
    for mid, mv in f["moves"].items():
        for frame, ticks in mv["steps"]:
            if frame not in f["frames"]:
                errors.append(f"move {mid}: unknown frame {frame}")
            if not 1 <= ticks <= 255:
                errors.append(f"move {mid}: ticks out of range")
        inp = mv["input"]
        if inp.get("button") not in ("A", "B"):
            errors.append(f"move {mid}: button must be A or B")
        if inp.get("strength") not in ("weak", "strong"):
            errors.append(f"move {mid}: strength must be weak or strong")
        if inp.get("motion") not in MOTIONS:
            errors.append(f"move {mid}: unknown motion")
        if inp.get("stance") not in (None, "stand", "crouch", "jump"):
            errors.append(f"move {mid}: unknown stance")
        fl = mv.get("flight")
        if fl and not (0 < fl.get("from", 0) < len(mv["steps"]) and "vx" in fl
                       and ("vy" in fl or ("height" in fl and "until" in fl))):
            errors.append(f"move {mid}: bad flight")
        pr = mv.get("projectile")
        if pr and (not all(k in pr for k in ("speed", "spawn", "box")) or len(mv["steps"]) < 2):
            errors.append(f"move {mid}: bad projectile")
    return errors

failed = False
for p in sorted(Path("data/fighters").glob("*.json")):
    errors = check(json.loads(p.read_text()))
    for m in errors:
        print(f"{p}: ERROR {m}")
    print(f"{p}: {'FAILED' if errors else 'ok'}")
    failed |= bool(errors)
sys.exit(failed)
