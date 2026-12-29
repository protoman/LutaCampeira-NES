; The VS screen shown before a match (mode 7): the two fighters face to face.

VS_TIME = 180        ; frames before it leaves by itself
VS_SKIP = 20         ; and before A or Start may skip it
VS_NAME1 = 2         ; when each fighter's name is said
VS_NAME2 = 92
WIDE_VS = 14         ; a portrait's width in tiles

.segment "CODE2"
.proc load_vs
  jsr screen_off
  lda #1             ; its tiles are past the first 256 KB
  sta $5130
  ldx #0             ; no sprites
  lda #$FF
: sta OAM,x
  inx
  bne :-
  ldy cursor         ; the two characters, while their table is mapped
  lda card_char,y
  sta tmp+5
  sta vs_who
  ldy cursor+1
  lda card_char,y
  sta tmp+6
  sta vs_who+1
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  lda #BANK_LOGO     ; the screen's data and builder share the logo's bank
  sta $5115
  jsr vs_fill
  lda #BANK_PLAY
  sta $5115
  lda #1
  sta $5104
  lda #MODE_VS
  sta mode
  lda #0
  sta post_t
  lda #SELECT_SONG
  jsr play_song
  jmp screen_on
.endproc

.proc vs_tick
  jsr read_pads
  inc post_t
  lda post_t
  cmp #VS_NAME1      ; the narrator: one name, then the other
  bne :+
  lda vs_who
  jmp announce
: cmp #VS_NAME2
  bne :+
  lda vs_who+1
announce:
  clc
  adc #VOICE_NAMES
  jsr shout
  lda post_t
: cmp #VS_TIME
  bcs go
  cmp #VS_SKIP
  bcc stay
  lda prev           ; a new press on either pad
  eor #$FF
  and pad
  sta tmp
  lda prev+1
  eor #$FF
  and pad+1
  ora tmp
  and #(BTN_A|BTN_START)
  bne go
stay:
  rts
go:
  jsr music_stop     ; the fight starts its own tune
  jmp load_fight
.endproc

.segment "LOGO"
; tmp+5, tmp+6 = the characters on the left and on the right
.proc vs_fill
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  lda tmp+5
  jsr palettes
  lda tmp+6
  jsr palettes

  lda #$20           ; blank, with tile 0 of the lettering
  sta $2006
  lda #0
  sta $2006
  ldy #4
  ldx #0
: lda #0
  sta $2007
  inx
  bne :-
  dey
  bne :-
  lda #VS_BANK
: sta $5C00,x
  sta $5D00,x
  sta $5E00,x
  sta $5F00,x
  inx
  bne :-

  ldy tmp+5          ; left portrait: columns 1-14, rows 9-17
  lda vs_l_lo,y
  sta ptr
  lda vs_l_hi,y
  sta ptr+1
  lda #$21
  ldx #$21
  ldy #0             ; its tiles are the bank's first
  jsr portrait
  ldy tmp+6          ; right portrait: columns 17-30
  lda vs_r_lo,y
  sta ptr
  lda vs_r_hi,y
  sta ptr+1
  lda #$21
  ldx #$31
  ldy #WIDE_VS*9
  jsr portrait

  ldx #0             ; the big VS: 8x4 at column 12, row 3
  lda #$6C
  sta tmp
big:
  lda #$20
  sta $2006
  lda tmp
  sta $2006
  ldy #8
: lda vs_big,x
  sta $2007
  inx
  dey
  bne :-
  lda tmp
  clc
  adc #32
  sta tmp
  cpx #32
  bne big

  lda tmp+5          ; the names: row 19, under each portrait
  ldx #$61
  jsr name
  lda tmp+6
  ldx #$71
  jsr name
  ldx #WIDE_VS-1     ; the right name takes the right side's palette
  lda #$80|VS_BANK
: sta $5C00+19*32+17,x
  dex
  bpl :-
  rts

; A = character: its two palettes
palettes:
  sta tmp
  asl a
  clc
  adc tmp
  asl a              ; six colours a fighter
  tax
  ldy #2
: lda #$0F
  sta $2007
  lda vs_pal,x
  sta $2007
  lda vs_pal+1,x
  sta $2007
  lda vs_pal+2,x
  sta $2007
  inx
  inx
  inx
  dey
  bne :-
  rts

; A, X = PPU address (high, low), Y = first tile number, ptr = its attributes
portrait:
  sta tmp+1
  stx tmp
  sty tmp+2
  ldx #9
row:
  lda tmp+1
  sta $2006
  lda tmp
  sta $2006
  clc                ; the same place in ExRAM
  sta fptr
  lda tmp+1
  adc #$3C
  sta fptr+1
  ldy #0
: lda (ptr),y
  sta (fptr),y
  lda tmp+2
  sta $2007
  inc tmp+2
  iny
  cpy #WIDE_VS
  bne :-
  lda tmp
  clc
  adc #32
  sta tmp
  bcc :+
  inc tmp+1
: lda ptr
  clc
  adc #WIDE_VS
  sta ptr
  bcc :+
  inc ptr+1
: dex
  bne row
  rts

; A = character, X = PPU address low byte in row 19
name:
  sta tmp
  lda #$22
  sta $2006
  stx $2006
  lda tmp            ; times 14
  asl a
  sta tmp+1
  asl a
  asl a
  asl a
  sec
  sbc tmp+1
  tax
  ldy #WIDE_VS
: lda vs_names,x
  sta $2007
  inx
  dey
  bne :-
  rts
.endproc

.include "build/vs.inc"
