# LutaCampeira-NES

A one-on-one fighting game for the NES (MMC5 mapper), written in 6502 assembly.

Eleven fighters, each with a home stage and music. Weak and strong attacks, motion,
charge and repeated-press specials, throws, blocking, knockdowns, dizziness, timed
rounds, pause, continue, endings and a computer opponent that gets harder as you go.

**This game is a parody. It contains adult themes. Not for minors/underage.**

## Building

Needs `cc65`, `make`, Python 3 with Pillow, NumPy and SciPy, and FCEUX to run.

    make run

The ROM is written to `build/fighter.nes` (MMC5, 512 KB PRG and 1 MB CHR).

The gaucho stage's music is not included in this repository. Without
`art/music/milonga-para-as-missoes.mid` that stage plays `nes_07-jazz`, which no other stage uses.

## Controls

A punches and B kicks: tap for weak, hold for strong. Hold away from the
opponent to block. Press A and B together, close to the opponent, to throw them
(hold back to throw them behind you); blocking does not stop a throw. A lot of
damage within two seconds leaves a fighter dizzy: pressing buttons shakes it off.
Start pauses. A round lasts 60 seconds. In a one-player game the computer controls the opponent; a
second person takes part by choosing their own fighter with controller 2.

Choose with A for a fighter's usual colours, or B for the alternative ones. Two
identical fighters never meet. A blocked special still takes a little health
(never the last point). The three bosses are unlocked by beating every opponent,
or on the title screen with up, up, down, down, left, right, left, right, B, A.
The unlock is saved in the cartridge's battery RAM; without it, it lasts until
the power is off.

Select on the title screen opens the options: difficulty, round time (30, 60 or
99 seconds), music and sound tests, and the best scores. A one-player run scores
damage dealt, plus bonuses for winning a round with health and time to spare; a
score that makes the table gets a name of up to four characters. Left alone, the
title screen shows two fighters' stories and then lets them fight. The stories
and the winners' taunts are in `tools/menu.py`.

Specials, written facing right. `qcf` is down, down-forward, forward; `qcb` is
down, down-back, back; `dp` is forward, down, down-forward; `charge >` is hold
back, then forward; `charge ^` is hold down, then up; `tap` is press repeatedly.

| Fighter   | Projectile     | Rising       | Travelling or close |
|-----------|----------------|--------------|---------------------|
| Taekwon   | qcf + A        | dp + A       | qcb + B             |
| Rodrigo   | charge > + A   | charge ^ + B |                     |
| Hina      | qcf + A        | dp + A       | qcb + B             |
| Xangô     | qcf + A        | dp + B       | qcb + B             |
| Potira    | qcf + A        | dp + A       | qcb + B             |
| Buddy     | charge > + A (tyre roll) | charge ^ + B | tap A     |
| Huang     | charge > + A   | charge ^ + B | tap A               |
| Mané      | qcf + A        | dp + A       | qcb + B             |

The three bosses use charge moves only:

| Boss     | charge > + A  | charge ^ + B | charge > + B  |
|----------|---------------|--------------|---------------|
| Sleepy-D | dash punch    | headbutt     | turning punch |
| Mosca    | rolling ball  | diving stab  | backflip kick |
| Puton    | flying ram    | head stomp   | scissor kick  |

## Layout

- `src/` engine
- `data/fighters/` moves, frames and timings
- `tools/` converters from art and music to NES data
- `art/` source images and music

## Credits

- Tunes named `nes_*`: by Phillip Miller ("redactionary"), free to use; see
  `art/music/Free_NES_Music_Pack/read_me.txt`.
- "Lone Fighter", "Intruder Alert", "Car Chase", "Encounter" and "Downhill in a
  Dumpster" (`art/music/other/`): 8-bit chiptunes by
  [Shiru](https://opengameart.org/users/shiru8bit), from OpenGameArt, licensed under
  [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Changed for this game:
  recorded as sound-register data, and the sampled drums replaced by noise hits.
- Ending music: "After the Rain", "Spring Thing", "Through Sewers" and "You Can't
  Stop the Disco" (`art/music/ending/`), also by Shiru, under the same licence and
  with the same changes.

## License

Copyright (C) 2026 Iuri Fiedoruk

This program is free software; you can redistribute it and/or modify it under
the terms of version 2 of the GNU General Public License as published by the
Free Software Foundation. It is distributed without any warranty. See
`LICENSE`. The music listed under Credits keeps its own terms.
