# Stage editor

Paint the game's backgrounds while seeing the NES limits.

    make                          # once, in the game folder
    python3 stage_editor/editor.py

Needs Python 3 with PyQt5, Pillow and numpy.

## The rules it shows

- The picture is cut into 8x8 squares.
- A square shows black and the three colours of one of the stage's four sets.
- Set 3 is shared with the health bars (red for lost health, yellow for health), so scenery gets
  only two of its colours. Tick "own colours below the bars" to give it three of its own: the game
  then switches them under the bars.
- A stage holds 1024 different squares.

## Saving

"Save" writes `art/redraw/<stage>.png` (the picture) and `art/redraw/<stage>.json` (the sets), which
the build uses. Earlier versions are kept in `art/redraw/old/`.
