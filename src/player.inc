; Music player: four voices (lead on pulse 2, harmony on pulse 1, bass on triangle,
; drums on noise). Sound effects borrow pulse 1 and noise while they play.
; A song is either note lists (converted from MIDI) or a register stream (see tools/songs.py).

.proc music_stop
  lda #$0F           ; a voice may have left the channels off
  sta $4015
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

; m_kind: a song number for the register streams, $FF for the note lists
.proc music_start
  lda m_kind
  bmi :+
  jmp stream_start
: jmp notes_start
.endproc
.proc music_update
  lda m_kind
  bmi :+
  jmp stream_update
: jmp notes_update
.endproc

; m_regs holds what the four channels should be playing: $4000 $4002 $4003, $4004 $4006 $4007,
; $4008 $400A $400B, $400C $400E. Each channel runs through its own list of blocks. The songs
; are spread over several banks: the caller puts its own back afterwards.
.zeropage
m_table: .res 2
.segment "CODE"
silence:   .byte $30, 0, 0, $30, 0, 0, $80, 0, 0, $30, 0
chan_reg:  .byte 0, 3, 6, 9          ; each channel's first register in m_regs
chan_len:  .byte 3, 3, 3, 2

.proc stream_start
  ldx #10
: lda silence,x
  sta m_regs,x
  dex
  bpl :-
  ldx #3
channel:
  lda #0
  sta m_chseg,x
  sta m_left,x
  jsr open_block
  dex
  bpl channel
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

; X = channel: point it at the block m_chseg of its list (3 bytes each: bank, address).
.proc open_block
  ldy m_kind
  lda song_table,y
  sta $5115
  lda m_kind
  asl a
  asl a
  stx tmp
  ora tmp            ; song * 4 + channel
  asl a
  tay
  lda m_chseg,x      ; block * 3
  asl a
  sta tmp+1
  lda #0
  rol a
  sta tmp+2
  lda tmp+1
  clc
  adc m_chseg,x
  sta tmp+1
  bcc :+
  inc tmp+2
: clc
  lda song_order,y
  adc tmp+1
  sta m_table
  lda song_order+1,y
  adc tmp+2
  sta m_table+1
  ldy #0
  lda (m_table),y
  sta m_chbank,x
  txa
  asl a
  stx tmp
  tax
  iny
  lda (m_table),y
  sta m_ptr,x
  iny
  lda (m_table),y
  sta m_ptr+1,x
  ldx tmp
  rts
.endproc

; X = channel. Its next record: ticks * 8 + mask, then the registers in the mask.
.proc next_record
again:
  lda m_chbank,x
  sta $5115
  txa
  asl a
  tay
  lda m_ptr,y
  sta ptr
  lda m_ptr+1,y
  sta ptr+1
  ldy #0
  lda (ptr),y
  bne record
  inc m_chseg,x      ; end of the block
  ldy m_kind
  lda m_chseg,x
  cmp song_blocks,y
  bcc :+
  lda song_loop,y
  sta m_chseg,x
: jsr open_block
  jmp again
record:
  pha
  lsr a
  lsr a
  lsr a
  sta m_left,x
  pla
  and #7
  sta tmp            ; mask
  lda chan_len,x
  sta tmp+1
  stx tmp+2
  lda chan_reg,x
  tax
  iny
value:
  lsr tmp
  bcc :+
  lda (ptr),y
  sta m_regs,x
  iny
: inx
  dec tmp+1
  bne value
  ldx tmp+2
  tya
  pha
  txa
  asl a
  tay
  pla
  clc
  adc ptr
  sta m_ptr,y
  lda ptr+1
  adc #0
  sta m_ptr+1,y
  rts
.endproc

.proc stream_update
  lda m_on
  bne playing
  rts
playing:
  ldx #3
channel:
  lda m_left,x
  bne :+
  jsr next_record
: dec m_left,x
  dex
  bpl channel

  lda sfx_pulse      ; a hit is sounding on the first pulse
  bne second
  lda m_regs
  jsr quieter
  sta $4000
  lda m_regs+1
  sta $4002
  lda m_regs+2
  cmp m_hi1
  beq second
  sta m_hi1
  sta $4003
second:
  lda m_regs+3
  jsr quieter
  sta $4004
  lda m_regs+4
  sta $4006
  lda m_regs+5
  cmp m_hi2
  beq :+
  sta m_hi2
  sta $4007
: lda m_regs+6
  jsr triangle
  sta $4008
  lda m_regs+7
  sta $400A
  lda m_regs+8
  cmp m_hi3
  beq :+
  sta m_hi3
  sta $400B
: lda sfx_busy       ; a sound effect owns the noise channel
  bne done
  lda m_regs+9
  jsr quieter
  sta $400C
  lda m_regs+10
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
  jsr quieter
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
  jsr quieter
  sta $4000

bass:
  ldy m_note+2
  cpy #1
  bne :+
  lda #$80
  sta $4008
  bne drums
: lda #$FF
  jsr triangle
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
  jsr quieter
  sta $400C
done:
  rts
.endproc
.else
notes_start = stream_start
notes_update = stream_update
.endif
