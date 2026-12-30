; The bonus stage: break the fusca before the time runs out. It is stage 11 (tools/bonus.py).
; The car is fighter 2, never drawn or moved, with a hurt box as wide as itself: hits,
; projectiles, the health bar and the clock are the fight's own.

BONUS_STAGE = 11
CAR_X = 128          ; its middle, on the screen (the camera stays put)
CAR_LEFT = 50        ; how near a fighter on the ground can come, from each side
CAR_RIGHT = 206
VAULT = 2            ; extra pixels a frame while going over it

.segment "RODATA"
car_box:             ; a frame record: hurt box only
  .byte <-72, 0, 144, 52,  0,0,0,0,  0,0,0

.segment "CODE"
.proc load_bonus
  lda #1
  sta bonus
  lda #BONUS_STAGE
  sta arena
  lda #0
  sta wins
  sta wins+1
  jmp load_fight
.endproc

.proc bonus_step     ; every frame of the fight, after the hits
  jsr map_logo
  jsr bonus_frame
  jsr map_play
  rts
.endproc

.segment "LOGO"
.proc screen_extra   ; load_fight, screen off: the stage select's or the bonus's touches
  lda bonus
  bne :+
  jmp arena_show
: lda #<car_box
  sta f_infl+1
  lda #>car_box
  sta f_infh+1
  lda #40
  sta xh
  lda #CAR_X
  sta xh+1
  lda #HEALTH
  sta car_hp
  lda #0
  sta car_state
  sta frame+1
  sta intro_len      ; no "round one" from the narrator
  sta secs+1
  lda #3             ; thirty seconds
  sta secs
  lda #MSG_BONUS
  sta hud_msg
  lda #1
  sta hud_dirty
  rts
.endproc

.proc bonus_frame
  lda car_hp         ; a hit takes half from a car
  sec
  sbc health+1
  beq whole
  clc
  adc #1
  lsr a
  sta tmp
  lda car_hp
  sec
  sbc tmp
  sta car_hp
  sta health+1
whole:
  lda #CAR_X         ; it does not move, fall, block or get dizzy
  sta xh+1
  lda #0
  sta yh+1
  sta yl+1
  sta vyh+1
  sta vyl+1
  sta frame+1
  sta down+1
  sta stun+1
  sta move+1
  sta hold+1
  sta fly+1
  sta jvx+1
  sta guard+1
  sta heat+1
  sta dizzy+1

  lda xh             ; it is solid up to its outline
  sec
  sbc #CAR_LEFT
  cmp #CAR_RIGHT-CAR_LEFT
  bcs clear
  lsr a
  lsr a
  lsr a
  tax
  lda yh
  beq block          ; nobody walks through it
  cmp car_roof,x
  bcs clear
  lda jvx            ; a jump going sideways rides the outline to the other side
  beq block
  cmp #1
  bne :+
  lda xh
  clc
  adc #VAULT
  jmp over
: lda xh
  sec
  sbc #VAULT
over:
  sta xh
  sec
  sbc #CAR_LEFT
  cmp #CAR_RIGHT-CAR_LEFT
  bcs clear          ; past the end: fall from here
  lsr a
  lsr a
  lsr a
  tax
  lda car_roof,x
  sta yh
  lda #0
  sta yl
  sta vyl
  sta vyh
  jmp clear
block:
  lda xh
  cmp #CAR_LEFT+1
  bcc clear
  ldx #CAR_LEFT
  cmp #CAR_X
  bcc :+
  ldx #CAR_RIGHT
: stx xh
clear:
  ldx #0             ; its state: one for every quarter of its health
  lda car_hp
  cmp #76
  bcs found
  inx
  cmp #51
  bcs found
  inx
  cmp #26
  bcs found
  inx
found:
  cpx car_state
  beq done
  stx car_state
  lda car_lo,x
  sta ptr
  lda car_hi,x
  sta ptr+1
  lda #<($5C00+18*32+16)   ; columns 16-31 of its rows
  sta cptr
  lda #>($5C00+18*32+16)
  sta cptr+1
  lda #<($5C00+18*32-16)   ; and 0-3, reached with the same index
  sta fptr
  lda #>($5C00+18*32-16)
  sta fptr+1
  ldx #8
row:
: bit $5204          ; ExRAM only takes writes while the picture is being drawn
  bvc :-
  ldy #0
: lda (ptr),y
  sta (cptr),y
  iny
  cpy #16
  bne :-
: lda (ptr),y
  sta (fptr),y
  iny
  cpy #20
  bne :-
  lda ptr
  clc
  adc #20
  sta ptr
  bcc :+
  inc ptr+1
: lda cptr
  clc
  adc #32
  sta cptr
  bcc :+
  inc cptr+1
: lda fptr
  clc
  adc #32
  sta fptr
  bcc :+
  inc fptr+1
: dex
  bne row
done:
  rts
; its height every 8 pixels from CAR_LEFT: bumper, bonnet, windscreen, roof, tail
car_roof: .byte 18,22,31,35,38,40,44,52,56,56,56,55,53,50,43,36,28,20,18,18
car_lo: .lobytes car_ex, car_ex+160, car_ex+320, car_ex+480
car_hi: .hibytes car_ex, car_ex+160, car_ex+320, car_ex+480
car_ex: .incbin "build/bonus_car.bin"
.endproc
.segment "CODE"
