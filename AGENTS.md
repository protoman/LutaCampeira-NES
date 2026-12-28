# Notes for agents working on LutaCampeira-NES

A one-on-one fighting game for the NES (MMC5), in 6502 assembly. `make` builds
`build/fighter.nes`, `make run` starts it in FCEUX. See `README.md` for the rest.

## Adding a picture to a character's ending

An ending is shown when a fighter beats the last opponent in a one-player game.
Each has its screens listed in `data/endings.json`, converted by
`tools/endings.py`.

### 1. Make the picture file

- One PNG holding **all screens of that ending, one above the other**, on a true
  black background, with a clear black gap (64 pixels or more) between them.
  Black margins around the pictures are found and removed.
- Each picture is shrunk to fit **256x168**, keeping its shape and without
  cropping. About 3:2 fills the screen; a very wide picture ends up as a narrow
  strip.
- No text in the picture: the game adds it below.
- Flat colours and thick outlines convert best. Each 8x8 square on screen can
  hold black and three colours of one of four sets.

Save it as `art/prompts/endings/<name>.png`. The request texts and reference
pictures used to generate the existing ones are in the same folder.

### 2. Add or edit the entry in `data/endings.json`

The key is the character's internal name, which differs from the name on screen:

| Key | On screen |
|---|---|
| `kwon` | Taekwon |
| `gaucho` | Rodrigo |
| `cosplayer` | Hina |
| `capoeira` | Xangô |
| `indigena` | Potira |
| `trucker` | Buddy |
| `spy` | Huang |
| `fighter` | Mané |
| `president` | Sleepy-D |
| `billionaire` | Mosca |
| `puton` | Puton |

```json
"fighter": {
  "art": "art/prompts/endings/fighter_002.png",
  "text": [
   ["FIRST SCREEN, FIRST LINE",
    "FIRST SCREEN, SECOND LINE"],
   ["SECOND SCREEN"]
  ]
}
```

- `text` has one list of lines per screen, and must have as many screens as the
  picture file has pictures. The lines of a screen are joined and rewrapped to fit: up to
  3 lines of 28 characters.
- Available characters: `A`-`Z`, space, `. , : ! ? ' - /`, `É` and `Ô`. There
  are no lower case letters or digits.
- Without an `art` line the screens are text only.
- Keep each `"art": "..."` on its own line: the `Makefile` reads those lines to
  know which pictures to watch.

### 3. Build and check

```
make
```

Then look at `art/endings_preview.png`, which shows every screen in the order of
the entries, followed by the warning screen. If a new picture has an older date
than the last build, `make` may skip it: run `touch data/endings.json` first.

To see it in the game, `END_HACK = 1` near the top of `src/main.s` makes one won
round show the ending. **It is temporary: set it to 0 for a release.**

### If a colour comes out wrong

Two optional lines in an entry change only that ending:

```json
  "extra": [24],
  "favour": [24, 40],
```

The numbers are NES colour codes in decimal. `favour` makes the listed colours
count more when the four colour sets are chosen, so small details keep them.
`extra` allows a colour that is otherwise left out; only olive (24) is defined
this way. Skin is always favoured. Check the whole preview afterwards, because
favouring one colour can change others on the same screen.

### Space

There is room for **24 screens** in total, including the warning screen. 23 are
used. Replacing art costs nothing; more screens than that need the ROM layout
(`src/mmc5.cfg`) to be rearranged.
