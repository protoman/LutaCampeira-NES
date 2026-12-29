; What the game remembers: kept in RAM, and copied to the cartridge's battery RAM
; at $6000. On a cartridge without it the reads fail the check and the writes are
; lost, so progress simply lasts until the power is cut.
SAVE_LEN = 59        ; "L", "C", version, unlocked, difficulty, time, volumes, table, checksum
SRAM = $6000

.segment "BSS"
save_data:  .res SAVE_LEN
unlocked = save_data+3     ; the three bosses can be chosen
cheat_at:   .res 1         ; keys of the title screen's code entered so far
opt_level = save_data+4    ; 0 easy, 1 normal, 2 hard
opt_time = save_data+5     ; 0 30 s, 1 60 s, 2 99 s
opt_volume = save_data+6   ; music: 0 high, 1 medium, 2 low, 3 off
opt_voice = save_data+7    ; 0 on, 1 off
save_table = save_data+8   ; 5 lines of 4 letters and 6 digits

.segment "RODATA"
.proc save_load
  lda #2             ; open the battery RAM for writing
  sta $5102
  lda #1
  sta $5103
  lda #0
  sta $5113
  sta cheat_at
  ldx #SAVE_LEN-1
: lda SRAM,x
  sta save_data,x
  dex
  bpl :-
  lda save_data
  cmp #'L'
  bne fresh
  lda save_data+1
  cmp #'C'
  bne fresh
  jsr save_sum
  cmp save_data+SAVE_LEN-1
  bne fresh
  lda save_data+2
  cmp #3
  beq kept
  cmp #2             ; a save from when voices were loud, soft or off
  bne fresh
  lda opt_voice
  lsr a              ; 2 (off) -> 1; loud and soft -> on
  sta opt_voice
  lda #3
  sta save_data+2
kept:
  rts
fresh:
  lda #0
  ldx #SAVE_LEN-1
: sta save_data,x
  dex
  bpl :-
  lda #'L'
  sta save_data
  lda #'C'
  sta save_data+1
  lda #3
  sta save_data+2
  lda #1
  sta opt_level
  sta opt_time
  ldx #ENTRY*5-1
: lda default_table,x
  sta save_table,x
  dex
  bpl :-             ; falls through into save_store
.endproc

.proc save_store
  jsr save_sum
  sta save_data+SAVE_LEN-1
  ldx #SAVE_LEN-1
: lda save_data,x
  sta SRAM,x
  dex
  bpl :-
  rts
.endproc

.proc save_sum
  lda #$5A
  ldx #SAVE_LEN-2
: clc
  adc save_data,x
  dex
  bpl :-
  rts
.endproc

; A = keys newly pressed on the title screen. Carry set if the code took them.
.proc cheat_key
  ldy cheat_at
  cmp code,y
  beq good
  cmp #BTN_UP        ; one "up" too many does not start over
  bne :+
  cpy #2
  beq taken
: ldy #0
  cmp code
  beq good
  sty cheat_at
  clc
  rts
good:
  iny
  sty cheat_at
  cpy #10
  bcc taken
  lda #0
  sta cheat_at
  sta title_row      ; back to game start
  lda #1
  sta unlocked
  jsr save_store
  lda #SFX_HIT
  jsr sfx_play
taken:
  sec
  rts
code: .byte BTN_UP, BTN_UP, BTN_DOWN, BTN_DOWN, BTN_LEFT, BTN_RIGHT, BTN_LEFT, BTN_RIGHT, BTN_B, BTN_A
.endproc
