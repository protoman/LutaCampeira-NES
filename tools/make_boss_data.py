#!/usr/bin/env python3
"""Writes data/fighters/<boss>.json: the trucker's normal attacks and each boss's own specials.
Run once after cut_boss.py; the JSON files are then edited by hand like the other fighters'."""
import copy, json
from pathlib import Path

base = json.loads(Path("data/fighters/trucker.json").read_text())
normals = {n: m for n, m in base["moves"].items() if not m["input"].get("motion")}
NAMES = dict(walk_f1="wf1", walk_f2="wf2", walk_f3="wf3", walk_f4="wf4", walk_b1="wb1", walk_b2="wb2",
             walk_b3="wb3", walk_b4="wb4", breathe_a="breathe_b")     # engine name -> pose name
PLAIN = ("idle breathe_b block cblock crouch jump windup punch knee kick kick_high cpunch ckick sweep "
         "jpunch jpunch2 jkick jkick2 hit_air down getup win_a win_b").split()
FRONT = [0, 8, 26, 30]          # hit box of a lunging blow: x, y above the floor, width, height

def move(button, strength, motion, damage, steps, **more):
    return dict(input=dict(button=button, strength=strength, motion=motion), damage=damage, steps=steps, **more)

def both(name, button, motion, damage, steps, weak, strong, **more):
    return {f"{name}_{s}": move(button, s, motion, d, copy.deepcopy(steps), flight=f, **more)
            for s, d, f in (("weak", damage[0], weak), ("strong", damage[1], strong))}

def glide(vx, until, start=1, height=1):
    return {"from": start, "vx": vx, "height": height, "until": until}

LEAP = [["coil", 4], ["leap", 5], ["rise", 14], ["fall", 255], ["crouch", 14]]

BOSSES = {
 "president": dict(name="President", walk=1.0, jump=4.25, box=dict(leap=("b2", [-2, 28, 18, 26]), rise=("b4", [-6, 26, 20, 28]), fall=("b4", None)),
    frames=dict(set_a=("a1", None), dash=("a2", None), smash=("a3", [4, 8, 28, 24]), dash_end=("a4", None), coil=("b1", None),
                turn=("c1", None), spin=("c2", [-22, 14, 44, 24]), blow=("c3", [2, 16, 28, 22]), settle=("c4", None)),
    moves={**both("dash", "A", "charge_b_f", (13, 17), [["set_a", 6], ["dash", 8], ["smash", 14], ["dash_end", 12]],
                  glide(3.5, 3), glide(4.5, 3)),
           **both("butt", "B", "charge_d_u", (13, 18), LEAP, {"from": 1, "vx": .5, "vy": 3.25}, {"from": 1, "vx": .75, "vy": 4.25}),
           **both("turn", "B", "charge_b_f", (15, 20), [["turn", 10], ["spin", 8], ["blow", 12], ["settle", 12]],
                  glide(1.5, 3), glide(2.0, 3))}),
 "billionaire": dict(name="Billionaire", walk=1.5, jump=5.0, box=dict(leap=("b2", None), rise=("b3", None), fall=("b5", [-2, 4, 28, 24])),
    frames=dict(tuck=("a1", None), roll_a=("a2", [-12, 2, 26, 26]), roll_b=("a3", [-12, 2, 26, 26]), roll_end=("a4", [6, 16, 24, 14]),
                coil=("b1", None), lean=("c1", None), flip_a=("c2", [-4, 18, 28, 30]), flip_b=("c3", [-12, 10, 28, 36]), land=("c4", None)),
    moves={**both("roll", "A", "charge_b_f", (12, 16), [["tuck", 6]] + [["roll_a", 5], ["roll_b", 5]] * 4 + [["roll_end", 12]],
                  glide(4.0, 9), glide(5.0, 9)),
           **both("dive", "B", "charge_d_u", (14, 19), LEAP, {"from": 1, "vx": 1.5, "vy": 4.25}, {"from": 1, "vx": 2.25, "vy": 5.0}),
           **both("flip", "B", "charge_b_f", (13, 17), [["lean", 6], ["flip_a", 8], ["flip_b", 14], ["land", 12]],
                  {"from": 1, "vx": .75, "vy": 2.5}, {"from": 1, "vx": 1.0, "vy": 3.25})}),
 "puton": dict(name="Puton", walk=1.25, jump=4.5, box=dict(leap=("b2", None), rise=("b4", None), fall=("jkick2", [-6, -2, 26, 24])),
    frames=dict(load=("a1", None), lunge=("a2", None), ram=("a3", [-4, 4, 30, 18]), brake=("a4", None), coil=("b1", None),
                step=("c1", None), flip=("c2", [-14, 16, 30, 30]), heel=("jkick", [4, 4, 28, 22]), recover=("c4", None)),
    moves={**both("ram", "A", "charge_b_f", (13, 18), [["load", 8], ["lunge", 5], ["ram", 8], ["ram", 8], ["ram", 8], ["brake", 12]],
                  glide(3.5, 5, 2, 8), glide(4.5, 5, 2, 8)),
           **both("stomp", "B", "charge_d_u", (14, 19), LEAP, {"from": 1, "vx": 1.25, "vy": 4.0}, {"from": 1, "vx": 2.0, "vy": 4.75}),
           **both("flip", "B", "charge_b_f", (13, 17), [["step", 6], ["flip", 10], ["heel", 14], ["recover", 12]],
                  {"from": 1, "vx": 1.5, "vy": 2.5}, {"from": 1, "vx": 2.0, "vy": 3.0})}),
}

for who, B in BOSSES.items():
    ids = json.loads(Path(f"art/poses/{who}.json").read_text())["ids"]
    F = {k: v for k, v in base.items() if k not in ("id", "name", "frames", "moves", "walk_speed", "jump_velocity")}
    F.update(id=who, name=B["name"], walk_speed=B["walk"], jump_velocity=B["jump"], frames={}, moves={})
    for n in list(NAMES) + PLAIN:
        fr = copy.deepcopy(base["frames"][n])
        fr["pose"] = ids[NAMES.get(n, n)]
        fr.pop("reach", None)
        F["frames"][n] = fr
    for n, (pose, hit) in {**B["frames"], **B["box"]}.items():
        low = n in ("coil", "tuck", "roll_a", "roll_b", "load", "land")
        fr = dict(pose=ids[pose], hurt="crouch" if low else "jump" if n in ("leap", "rise", "fall") else "stand")
        if hit:
            fr["hit"] = hit
        F["frames"][n] = fr
    F["moves"] = {**copy.deepcopy(normals), **B["moves"]}
    Path(f"data/fighters/{who}.json").write_text(json.dumps(F, indent=1) + "\n")
    print(who, len(F["frames"]), "frames", len(F["moves"]), "moves")
