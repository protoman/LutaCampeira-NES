# 1-on-1 fighting engine for NES (MMC5)

Rule: the engine knows nothing about any particular fighter. Everything a
character does comes from data/fighters/<id>.json.

## Controls
A = punch, B = kick. Two strengths only: weak and strong.
- Release before `hold_ticks` (default 8, about 133 ms): weak, starts on release.
- Still held at `hold_ticks`: strong, starts at that moment.
- Motions (qcf etc.) are read when the button is pressed, not when the attack starts,
  so holding for strong does not lose the motion.
- Applies to standing, crouching, jumping and special moves.

## Motions (numpad notation, facing right)
qcf = 236, qcb = 214, dp = 623, charge_b_f = hold 4 then 6, charge_d_u = hold 2 then 8.

## Data model
- frames: a pose. size [w,h] in pixels, hurt/hit boxes [x,y,w,h] relative to
  the point between the feet (x forward, y up).
- moves: input + list of steps [frame_id, ticks]; optional damage, velocity, projectile.
- Time is in ticks (1/60 s).

## Limits
8 sprites per scanline; two fighters share them. Frames wider than 32 px are flagged.
