; The computer opponent: it presses the buttons of the second controller, so it
; plays by the same rules as a person. A script is pairs of (input, frames).
; Inputs are relative: CF is towards the opponent, CB away.

CF = $01
CB = $02
CU = $08
CD = $04
CA = $80
CK = $40
HOLDS = $FF          ; press for a weak or a strong attack, picked at random

SC_WAIT   = 0
SC_WALK   = 1
SC_BACK   = 2
SC_JAB    = 3
SC_HPUNCH = 4
SC_KICK   = 5
SC_HKICK  = 6
SC_LPUNCH = 7
SC_LKICK  = 8
SC_SWEEP  = 9
SC_JKICK  = 10
SC_JPUNCH = 11
SC_JBACK  = 12
SC_BLOCK  = 13
SC_LBLOCK = 14
SC_QCF_A  = 15
SC_QCF_B  = 16
SC_QCB_A  = 17
SC_QCB_B  = 18
SC_DP_A   = 19
SC_DP_B   = 20
SC_BF_A   = 21
SC_BF_B   = 22
SC_DU_A   = 23
SC_DU_B   = 24
SC_MASH_A = 25

ROLE_SHOT  = $80     ; resolved per character (tables made by build_assets.py)
ROLE_RISE  = $81
ROLE_RUSH  = $82
ROLE_CLOSE = $83

.pushseg             ; all in a swapped bank: entered through src/far.inc
.segment "LOGO"
s_wait:   .byte 0,8, 0,0
s_walk:   .byte CF,20, 0,0
s_back:   .byte CB,16, 0,0
s_jab:    .byte CA,3, 0,14, 0,0
s_hpunch: .byte CA,12, 0,24, 0,0
s_kick:   .byte CK,3, 0,16, 0,0
s_hkick:  .byte CK,12, 0,30, 0,0
s_lpunch: .byte CD,4, CD|CA,3, CD,14, 0,0
s_lkick:  .byte CD,4, CD|CK,3, CD,16, 0,0
s_sweep:  .byte CD,4, CD|CK,12, CD,28, 0,0
s_jkick:  .byte CU|CF,4, CF,14, CK,3, 0,30, 0,0
s_jpunch: .byte CU|CF,4, 0,14, CA,12, 0,26, 0,0
s_jback:  .byte CU|CB,4, 0,34, 0,0
s_block:  .byte CB,30, 0,0
s_lblock: .byte CD|CB,30, 0,0
s_qcf_a:  .byte 0,18, CD,3, CD|CF,3, CF|CA,HOLDS, 0,20, 0,0
s_qcf_b:  .byte 0,18, CD,3, CD|CF,3, CF|CK,HOLDS, 0,20, 0,0
s_qcb_a:  .byte 0,18, CD,3, CD|CB,3, CB|CA,HOLDS, 0,20, 0,0
s_qcb_b:  .byte 0,18, CD,3, CD|CB,3, CB|CK,HOLDS, 0,20, 0,0
s_dp_a:   .byte 0,18, CF,3, CD,3, CD|CF|CA,HOLDS, 0,20, 0,0
s_dp_b:   .byte 0,18, CF,3, CD,3, CD|CF|CK,HOLDS, 0,20, 0,0
s_bf_a:   .byte CB,45, CF|CA,HOLDS, 0,20, 0,0
s_bf_b:   .byte CB,45, CF|CK,HOLDS, 0,20, 0,0
s_du_a:   .byte CD,45, CU|CA,HOLDS, 0,20, 0,0
s_du_b:   .byte CD,45, CU|CK,HOLDS, 0,20, 0,0
s_mash_a: .byte CA,2, 0,2, CA,2, 0,2, CA,2, 0,2, CA,2, 0,2, CA,2, 0,24, 0,0

.define SCRIPTS s_wait, s_walk, s_back, s_jab, s_hpunch, s_kick, s_hkick, s_lpunch, s_lkick, s_sweep, s_jkick, s_jpunch, s_jback, s_block, s_lblock, s_qcf_a, s_qcf_b, s_qcb_a, s_qcb_b, s_dp_a, s_dp_b, s_bf_a, s_bf_b, s_du_a, s_du_b, s_mash_a
script_lo: .lobytes SCRIPTS
script_hi: .hibytes SCRIPTS

; what to do at each distance: 16 equally likely choices
far_tab:
  .byte SC_WALK,SC_WALK,SC_WALK,SC_WALK,SC_WALK,SC_WALK, ROLE_SHOT,ROLE_SHOT,ROLE_SHOT,ROLE_SHOT
  .byte ROLE_RUSH,ROLE_RUSH, SC_JKICK, ROLE_RISE, SC_WAIT,SC_WAIT
mid_tab:
  .byte SC_WALK,SC_WALK,SC_WALK, SC_JKICK,SC_JKICK, SC_JPUNCH, ROLE_RUSH,ROLE_RUSH
  .byte ROLE_SHOT,ROLE_SHOT, SC_SWEEP, SC_HKICK,SC_HKICK, SC_BACK, SC_BLOCK, ROLE_RISE
close_tab:
  .byte SC_JAB,SC_JAB, SC_HPUNCH,SC_HPUNCH, SC_KICK,SC_KICK, SC_LPUNCH, SC_LKICK
  .byte SC_SWEEP,SC_SWEEP, ROLE_CLOSE,ROLE_CLOSE, SC_BACK, SC_JBACK, SC_BLOCK, ROLE_RUSH
; by level (the number of opponents beaten)
block_chance: .byte 40, 70, 100, 130, 160, 190, 215, 230
air_chance:   .byte 30, 60,  90, 120, 150, 180, 210, 230
rest_frames:  .byte 34, 28,  22,  17,  12,   8,   4,   2

.proc cpu_reset_far
  lda #0
  sta cpu_t
  sta cpu_pm
  sta cpu_pp
  sta cpu_pa
  sta cpu_rested
  lda ticks
  ora #1
  sta seed
  ldy #0             ; level = how many are beaten
  ldx #NUM_CHARS-1
count:
  lda beaten,x
  beq :+
  iny
: dex
  bpl count
  cpy #7
  bcc :+
  ldy #7
: jsr level_adjust
  sty cpu_level
  ldy #SC_WAIT
  jmp cpu_start
.endproc

; Y = script
.proc cpu_start
  lda script_lo,y
  sta cpu_ptr
  lda script_hi,y
  sta cpu_ptr+1
  lda #0
  sta cpu_t
  sta cpu_in
  sta cpu_rested
  rts
.endproc

; Y = action from a table; returns the script in Y
.proc resolve
  cpy #$80
  bcc done
  tya
  pha
  ldy f_char+1
  pla
  cmp #ROLE_SHOT
  bne :+
  lda cpu_shot,y
  ldx #SC_WALK
  jmp check
: cmp #ROLE_RISE
  bne :+
  lda cpu_rise,y
  ldx #SC_HKICK
  jmp check
: cmp #ROLE_RUSH
  bne :+
  lda cpu_rush,y
  ldx #SC_WALK
  jmp check
: lda cpu_close,y
  ldx #SC_HPUNCH
check:
  tay                ; 0 = this character has no such move
  bne done
  txa
  tay
done:
  rts
.endproc

.proc distance
  lda xh
  sec
  sbc xh+1
  bcs :+
  eor #$FF
  adc #1
: rts
.endproc

; answer what the opponent has just started doing
.proc react
  lda move           ; an attack
  beq no_attack
  ldy cpu_pm
  bne no_attack
  sta cpu_pm
  jsr distance
  cmp #72
  bcs done
  jsr random
  ldy cpu_level
  cmp block_chance,y
  bcs done
  ldy #SC_BLOCK
  lda pad
  and #BTN_DOWN
  beq :+
  ldy #SC_LBLOCK
: jmp cpu_start
no_attack:
  sta cpu_pm
  lda pon            ; a projectile
  cmp cpu_pp
  beq no_shot
  sta cpu_pp
  cmp #0
  beq no_shot
  jsr random
  ldy cpu_level
  cmp block_chance,y
  bcs done
  ldy #SC_BLOCK
  jsr random
  cmp #85            ; one time in three: jump over it
  bcs :+
  ldy #SC_JKICK
: jmp cpu_start
no_shot:
  lda yh             ; a jump towards us
  beq grounded
  ldy cpu_pa
  bne done
  sta cpu_pa
  jsr distance
  cmp #72
  bcs done
  jsr random
  ldy cpu_level
  cmp air_chance,y
  bcs done
  ldy f_char+1
  lda cpu_rise,y
  cmp #SC_DP_A       ; only the quick rising moves are in time
  beq quick
  cmp #SC_DP_B
  beq quick
  ldy #SC_HPUNCH
  jmp cpu_start
quick:
  tay
  jsr cpu_start
  lda cpu_ptr        ; skip the pause before the motion
  clc
  adc #2
  sta cpu_ptr
  bcc done
  inc cpu_ptr+1
done:
  rts
grounded:
  sta cpu_pa
  rts
.endproc

.proc cpu_think_far
  lda #0
  sta pad+1
  lda down+1
  ora dizzy+1
  bne interrupted
  lda stun+1
  beq able
  lda guard+1        ; keep holding back while blocking
  bne able
interrupted:
  ldy #SC_WAIT
  jmp cpu_start
able:
  lda move+1
  ora yh+1
  ora yl+1
  bne play           ; busy: no new ideas
  jsr react
play:
  lda cpu_t
  bne holding
  ldy #0             ; next pair of the script
  lda (cpu_ptr),y
  sta cpu_in
  iny
  lda (cpu_ptr),y
  beq finished
  cmp #HOLDS
  bne :++
  jsr random
  and #1
  beq :+
  lda #12
  bne :++
: lda #3
: sta cpu_t
  lda cpu_ptr
  clc
  adc #2
  sta cpu_ptr
  bcc holding
  inc cpu_ptr+1
holding:
  dec cpu_t
  lda cpu_in
  ldy face+1
  beq output         ; facing right: towards = right
  and #CF|CB
  beq same
  cmp #CF|CB
  beq same
  lda cpu_in
  eor #CF|CB
  jmp output
same:
  lda cpu_in
output:
  sta pad+1
  jsr distance       ; close in, grab: more often against someone who only blocks
  cmp #THROW_REACH+1
  bcs :++
  jsr random
  ldy guard
  bne :+
  cmp #3
  bcs :++
: cmp #24
  bcs :+
  lda #(BTN_A|BTN_B)
  sta pad+1
:
  rts

finished:
  lda #0
  sta cpu_in
  lda move+1
  ora yh+1
  ora yl+1
  bne idle
  lda cpu_rested
  bne choose
  jsr random         ; a breather, shorter at higher levels
  and #7
  ldy cpu_level
  clc
  adc rest_frames,y
  sta cpu_t
  inc cpu_rested
idle:
  rts
choose:
  jsr random
  and #15
  tay
  jsr distance
  cmp #40
  bcs :+
  lda close_tab,y
  jmp picked
: cmp #96
  bcs :+
  lda mid_tab,y
  jmp picked
: lda far_tab,y
picked:
  tay
  jsr resolve
  jmp cpu_start
.endproc
.popseg

.proc random
  lda seed
  asl a
  bcc :+
  eor #$1D
: sta seed
  eor ticks
  rts
.endproc
