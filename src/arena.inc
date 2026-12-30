; The Versus stage select: the real arena with its tune and its name, no fighters.
; Left and Right browse, A or Start takes it, B or Select goes back to the fighters.

.segment "CODE2"
.proc to_match       ; from the selection screen; A = versus
  cmp #0
  bne :+
  jmp load_vs        ; one player fights at the opponent's home
: ldy cursor+1
  lda card_char,y    ; offer player 2's home first
  sta arena
  inc picking
  jsr music_stop
  jmp load_fight
.endproc

.proc pick_tick      ; instead of the fight's tick while picking
  jsr map_logo
  jsr arena_input    ; -> 0 nothing, 1 another arena, 2 taken, 3 back
  ldx #BANK_PLAY
  stx $5115
  cmp #1
  bcc stay
  pha
  jsr music_stop
  pla
  cmp #1
  bne :+
  jmp load_fight
: ldx #0
  stx picking
  cmp #2
  bne :+
  jmp load_vs
: jmp load_select
stay:
  rts
.endproc

.segment "LOGO"      ; mapped only while one of these two runs
.proc arena_input
  jsr new_both           ; a new press on either pad
  sta tmp
  and #(BTN_A|BTN_START)
  beq :+
  lda #2
  rts
: lda tmp
  and #(BTN_B|BTN_SELECT)
  beq :+
  lda #3
  rts
: lda #8             ; the bosses' arenas come with the bosses
  ldx unlocked
  beq :+
  lda #11
: sta tmp+1
  lda tmp
  and #BTN_LEFT
  beq right
  dec arena
  bpl changed
  ldx tmp+1
  dex
  stx arena
  bpl changed        ; always
right:
  lda tmp
  and #BTN_RIGHT
  beq none
  inc arena
  lda arena
  cmp tmp+1
  bcc changed
  lda #0
  sta arena
changed:
  lda #1
  rts
none:
  lda #0
  rts
.endproc

.proc arena_show     ; the screen is off: no fighters, and the name between the bars
  jsr oam_hide
  stx hud_dirty      ; no round message over it
  lda stage
  asl a
  asl a
  asl a
  asl a
  tax
  lda #$20           ; row 1, the middle 16 columns
  sta $2006
  lda #$28
  sta $2006
  ldy #16
: lda arena_names,x
  sta $2007
  inx
  dey
  bne :-
  sty $2006
  sty $2006
  rts
.endproc
.include "build/arena.inc"
.segment "CODE"
