; Music player: four voices (lead on pulse 2, harmony on pulse 1, bass on triangle,
; drums on noise). Sound effects borrow pulse 1 and noise while they play.
; A song is either note lists (converted from MIDI) or a register stream (from FamiTracker).

.proc music_stop
  lda #0
  sta m_on
  lda #$30
  sta $4004
  sta $4000
  sta $400C
  lda #$80
  sta $4008
  rts
.endproc

; m_kind: 0 register stream, 1 note lists
.proc music_start
  lda m_kind
  bne :+
  jmp stream_start
: jmp notes_start
.endproc
.proc music_update
  lda m_kind
  bne :+
  jmp stream_update
: jmp notes_update
.endproc

; m_st mirrors $4004 $4006 $4007 $4008 $400A $400B $400C $400E
silence:   .byte $30, 0, 0, $80, 0, 0, $30, 0

.proc stream_start
  ldx #7
: lda silence,x
  sta m_st,x
  dex
  bpl :-
  lda #0
  sta m_seg
  sta m_left
  lda order_lo
  sta m_ptr
  lda order_hi
  sta m_ptr+1
  lda #$FF
  sta m_hi2
  sta m_hi3
  lda #$08
  sta $400F          ; load the noise length counter
  lda #1
  sta m_on
  rts
.endproc

.proc stream_update
  lda m_on
  bne playing
  rts
playing:
  lda m_left
  bne hold
  ldy #0
  lda (m_ptr),y
  bne record
  inc m_seg          ; end of a pattern frame: go to the next, looping
  ldx m_seg
  cpx #SONG_LENGTH
  bcc :+
  ldx #0
  stx m_seg
: lda order_lo,x
  sta m_ptr
  lda order_hi,x
  sta m_ptr+1
  lda (m_ptr),y
record:              ; ticks, mask of changed registers, their values
  sta m_left
  iny
  lda (m_ptr),y
  sta tmp
  iny
  ldx #0
: lsr tmp
  bcc :+
  lda (m_ptr),y
  sta m_st,x
  iny
: inx
  cpx #8
  bne :--
  tya
  clc
  adc m_ptr
  sta m_ptr
  bcc hold
  inc m_ptr+1
hold:
  dec m_left
  lda m_st
  sta $4004
  lda m_st+1
  sta $4006
  lda m_st+2
  cmp m_hi2
  beq :+
  sta m_hi2
  sta $4007
: lda m_st+3
  sta $4008
  lda m_st+4
  sta $400A
  lda m_st+5
  cmp m_hi3
  beq :+
  sta m_hi3
  sta $400B
: lda sfx_busy       ; a sound effect owns the noise channel
  bne done
  lda m_st+6
  sta $400C
  lda m_st+7
  sta $400E
done:
  rts
.endproc
.if HAS_NOTES
song_lo:   .byte <song_lead, <song_harmony, <song_bass, <song_drums
song_hi:   .byte >song_lead, >song_harmony, >song_bass, >song_drums
drum_vol:  .byte 10, 9, 4            ; kick, snare, hat
drum_per:  .byte $0D, $07, $02

.proc notes_start
  ldx #3
: lda song_lo,x
  pha
  txa
  asl a
  tay
  pla
  sta m_ptr,y
  lda song_hi,x
  sta m_ptr+1,y
  lda #0
  sta m_left,x
  dex
  bpl :-
  lda #$FF
  sta m_hi1
  sta m_hi2
  sta m_hi3
  lda #$08
  sta $400F          ; load the noise length counter
  lda #1
  sta m_on
  rts
.endproc

; X = voice. Take its next note.
.proc next_note
  txa
  asl a
  tay
  lda m_ptr,y
  sta ptr
  lda m_ptr+1,y
  sta ptr+1
  ldy #0
  lda (ptr),y
  bne got
  lda song_lo,x      ; end of the song: loop
  sta ptr
  lda song_hi,x
  sta ptr+1
  lda (ptr),y
got:
  iny
  pha
  and #$80
  beq :+
  lda (ptr),y
  sta m_len,x
  iny
: pla
  and #$7F
  sta m_note,x
  lda m_len,x
  sta m_left,x
  lda #0
  sta m_age,x
  sty tmp
  txa
  asl a
  tay
  lda ptr
  clc
  adc tmp
  sta m_ptr,y
  lda ptr+1
  adc #0
  sta m_ptr+1,y
  rts
.endproc

.proc notes_update
  lda m_on
  bne playing
  rts
playing:
  ldx #3
voice:
  lda m_left,x
  bne :+
  jsr next_note
: dec m_left,x
  inc m_age,x
  bne :+
  dec m_age,x        ; stays at 255
: dex
  bpl voice

  ; lead: pulse 2
  lda #$30
  ldy m_note
  cpy #1
  beq lead_volume
  lda #$78           ; 25% duty, loud attack then settling
  ldx m_age
  cpx #6
  bcc lead_pitch
  lda #$76
  cpx #30
  bcc lead_pitch
  lda #$75
lead_pitch:
  pha
  lda pulse_lo-25,y
  sta $4006
  lda pulse_hi-25,y
  cmp m_hi2
  beq :+
  sta m_hi2
  sta $4007
: pla
lead_volume:
  sta $4004

  ; harmony: pulse 1, unless a hit is sounding there
  lda sfx_pulse
  bne bass
  lda #$B0
  ldy m_note+1
  cpy #1
  beq harmony_volume
  lda #$B4
  ldx m_age+1
  cpx #8
  bcc harmony_pitch
  lda #$B3
harmony_pitch:
  pha
  lda pulse_lo-25,y
  sta $4002
  lda pulse_hi-25,y
  cmp m_hi1
  beq :+
  sta m_hi1
  sta $4003
: pla
harmony_volume:
  sta $4000

bass:
  ldy m_note+2
  cpy #1
  bne :+
  lda #$80
  sta $4008
  bne drums
: lda #$FF
  sta $4008
  lda tri_lo-25,y
  sta $400A
  lda tri_hi-25,y
  cmp m_hi3
  beq drums
  sta m_hi3
  sta $400B

drums:
  lda sfx_busy       ; a sound effect owns the noise channel
  bne done
  ldy m_note+3
  cpy #1
  beq quiet
  lda drum_per-2,y
  sta $400E
  lda drum_vol-2,y
  sec
  sbc m_age+3
  bcc quiet
  ora #$30
  bne write
quiet:
  lda #$30
write:
  sta $400C
done:
  rts
.endproc
.else
notes_start = stream_start
notes_update = stream_update
.endif
