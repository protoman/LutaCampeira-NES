; Sound effects on the APU: noise for swishes, noise plus pulse 1 for a landed hit,
; pulse 1 for the select screen.
; One row per frame, $FF ends an effect.
SFX_HIT = 3
SFX_MOVE = 4         ; the cursor changes fighter
SFX_PICK = 5         ; a fighter is chosen
sfx_start:    .byte 0,21,50,83,96
sfx_priority: .byte 1,1,2,1,2       ; a hit or a pick is not cut off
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
  .byte $30,$00,$B8,$7E
  .byte $30,$00,$B5,$7E
  .byte $30,$00,$B2,$7E
  .byte $FF
  .byte $30,$00,$B9,$A9
  .byte $30,$00,$B8,$A9
  .byte $30,$00,$B7,$A9
  .byte $30,$00,$B9,$70
  .byte $30,$00,$B8,$70
  .byte $30,$00,$B7,$70
  .byte $30,$00,$B9,$54
  .byte $30,$00,$B9,$54
  .byte $30,$00,$B7,$54
  .byte $30,$00,$B6,$54
  .byte $30,$00,$B4,$54
  .byte $30,$00,$B3,$54
  .byte $30,$00,$B2,$54
  .byte $30,$00,$B1,$54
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

; A = effect 1..5. Keeps X and Y.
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
  bcc :+             ; swishes use the noise only
  lda #$02           ; pulse period high byte: low for a hit
  cpy #SFX_HIT
  beq high
  lda #0             ; high for the menu blips
high:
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

; The DMC plays the voices on its own. Each sits in a copy of this bank (tools/voice.py),
; so mapping its bank in leaves the running code where it was.
.pushseg
.segment "CODE2"
.include "build/voice.inc"

.proc call_voice     ; A = voice: the round calls, with the music silent. Keeps X.
  ldy opt_voice
  cpy #2             ; voices off: the music goes on
  beq none
  pha
  lda #0
  sta $4015
  pla
  jsr cue_voice
  lda #$10
  sta $4015
none:
  rts
.endproc
.proc shout          ; A = voice: a special's name, over the music. Keeps X.
  ldy opt_voice
  cpy #2
  beq none
  pha
  lda #$0F           ; DMC off, the rest untouched
  sta $4015
  pla
  jsr cue_voice
  lda #$1F
  sta $4015
none:
  rts
.endproc
.proc cue_voice
  ldy opt_voice      ; soft: the quieter copies follow the loud ones
  beq :+
  clc
  adc #VOICE_COUNT
: tay
  lda voice_bank-1,y
  sta $5117
  lda #VOICE_AT
  sta $4012
  lda voice_len-1,y
  sta $4013
  lda voice_rate-1,y ; no loop, no IRQ
  sta $4010
  lda #0
  sta $4011
  rts
.endproc
.proc voice_over     ; give the music its channels back
  lda #$0F
  sta $4015
  lda #$08
  sta $400F          ; the noise needs its length counter again
  lda #$FF           ; make the music write its notes again
  sta m_hi1
  sta m_hi2
  sta m_hi3
  rts
.endproc
.popseg

; The music's volume setting. A = a value for $4000, $4004 or $400C: -> the same, quieter.
; Keeps X and Y.
.pushseg
.segment "CODE2"
.proc quieter
  sta q_val
  lda opt_volume
  beq same           ; high: as written
  cmp #3
  beq mute
  lda q_val
  and #$10           ; a hardware envelope has no level to turn down
  beq same
  sty q_y
  lda q_val
  and #$0F
  ldy opt_volume
  cpy #2
  bne :+
  ora #$10           ; low: the second half of the table
: tay
  lda q_val
  and #$F0
  ora q_table,y
  ldy q_y
  rts
same:
  lda q_val
  rts
mute:
  lda #$30
  rts
q_table:             ; two thirds, then one third
  .byte 0,1,1,2,3,3,4,5,5,6,7,7,8,9,9,10
  .byte 0,1,1,1,1,2,2,2,3,3,3,4,4,4,5,5
.endproc
.proc triangle       ; it has no volume: only off
  sta q_val
  lda opt_volume
  cmp #3
  beq :+
  lda q_val
  rts
: lda #$80
  rts
.endproc
.popseg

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
