; Entries to the routines that live in the logo's bank, to keep the fixed banks free. That code
; is mapped over RODATA, so it reads only its own tables and calls only the fixed banks; these
; entries are used only while BANK_PLAY is mapped, and put it back.

.macro FAR name, far
.proc name
  jsr map_logo
  jsr far
  jmp map_play
.endproc
.endmacro

.segment "CODE"
FAR read_motion, read_motion_far
FAR camera, camera_far
FAR push_apart, push_apart_far
FAR clash, clash_far
FAR swap_players, swap_players_far
FAR cpu_think, cpu_think_far
FAR cpu_reset, cpu_reset_far

.proc next_opponent  ; A in; A and carry out
  pha
  jsr map_logo
  pla
  jsr next_opponent_far
  php
  pha
  jsr map_play
  pla
  plp
  rts
.endproc
