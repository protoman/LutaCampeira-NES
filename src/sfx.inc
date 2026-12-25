; Sound effects on the APU: noise for swishes, noise plus pulse 1 for a landed hit.
; One row per frame, $FF ends an effect.
SFX_HIT = 3
sfx_start:    .byte 0,21,50
sfx_priority: .byte 1,1,2           ; a hit is not cut off by a swish
sfx_data:
  .byte $34,$05,$B0,$00
  .byte $37,$04,$B0,$00
  .byte $36,$03,$B0,$00
  .byte $33,$03,$B0,$00
  .byte $31,$02,$B0,$00
  .byte $FF
  .byte $33,$0A,$B0,$00
  .byte $35,$09,$B0,$00
  .byte $38,$08,$B0,$00
  .byte $39,$07,$B0,$00
  .byte $36,$07,$B0,$00
  .byte $34,$06,$B0,$00
  .byte $32,$06,$B0,$00
  .byte $FF
  .byte $3F,$08,$BD,$10
  .byte $3F,$0B,$BC,$40
  .byte $3C,$0C,$BB,$70
  .byte $39,$0C,$B9,$A0
  .byte $37,$0D,$B7,$C0
  .byte $35,$0D,$B5,$E0
  .byte $33,$0E,$B3,$F8
  .byte $31,$0E,$B1,$FF
  .byte $FF

.proc sfx_init
  lda #$0F           ; both pulses, triangle and noise
  sta $4015
  lda #$08           ; sweep off
  sta $4001
  sta $4005
  lda #$30
  sta $4000
  sta $400C
  sta $4004
  lda #$80
  sta $4008
  rts
.endproc

; A = effect 1..3. Keeps X and Y.
.proc sfx_play
  sty sfx_y
  tay
  lda sfx_priority-1,y
  cmp sfx_busy
  bcc done
  sta sfx_busy
  lda sfx_start-1,y
  sta sfx_pos
  cpy #SFX_HIT
  bne :+
  lda #$02           ; pulse period high byte
  sta $4003
  lda #$FF
  sta m_hi1          ; the music rewrites it afterwards
:
  lda #$08
  sta $400F
done:
  ldy sfx_y
  rts
.endproc

; once per frame
.proc sfx_update
  lda sfx_busy
  beq done
  ldy sfx_pos
  lda sfx_data,y
  cmp #$FF
  beq stop
  sta $400C
  lda sfx_data+1,y
  sta $400E
  lda sfx_data+2,y
  cmp #$B0           ; no pulse part in this row
  beq :+
  sta $4000
  sta sfx_pulse
  lda sfx_data+3,y
  sta $4002
:
  tya
  clc
  adc #4
  sta sfx_pos
  rts
stop:
  lda #$30
  sta $400C
  ldy sfx_pulse
  beq :+
  sta $4000
: lda #0
  sta sfx_pulse
  sta sfx_busy
done:
  rts
.endproc
