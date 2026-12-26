# Repainting a stage

1. Open `art/redraw/export/<stage>.png` (400x240, what the game shows now).
2. Paint over it and save it as `art/redraw/<stage>.png` (one folder up). You may save it
   at 2x or 4x if you painted it enlarged with hard pixels. No smoothing or gradients.
3. Run `make run`. Open `art/redraw/<stage>_problems.png`: pink squares mark the tiles the
   NES could not show as painted.

Stages: korea, gaucho, cosplayer, capoeira, indigena, trucker, spy, fighter.

## NES rules
- Turn on an 8x8 grid. Each square holds black plus 3 colours.
- A stage has only 4 such sets of 3 colours. `export/<stage>_colours.png` shows the current
  ones. You may use others from `export/all_colours.png`; the build picks the 4 sets that fit
  best, so keep to few combinations.
- One set draws the health bars too: it needs the red #D82800, and the yellow #E8B828 cannot
  appear in the scenery through it.
- The top 32 pixels are the health bar area: leave them black.
- At most 1024 different 8x8 squares per stage. Repeated detail is free.
