; Options, scores, name entry, the attract loop, and the text added to the title
; and result screens. It sits in the always-mapped bank, after the reset code.
MODE_OPTIONS = 8
MODE_SCORES  = 9
MODE_NAME    = 10
MODE_BIO     = 11
ENTRY = 10           ; one line of the table: 4 letters, 6 digits
ENTRIES = 5
IDLE = 600           ; frames on the title before the attract loop
BIO_TIME = 420
DEMO_TIME = 1500
NEXT_TITLE   = 0
NEXT_ENDING  = 1
NEXT_OPTIONS = 2

.segment "BSS"
score:      .res 6       ; player 1's, most significant digit first
after:      .res 1       ; where to go when the score screens are done
rank:       .res 1
opt_row:    .res 1
opt_music:  .res 1
opt_sound:  .res 1
name_at:    .res 1
name_ix:    .res 4       ; index into name_chars
row_at:     .res 1       ; which line is redrawn this frame
idle_t:     .res 2
demo:       .res 1       ; the computer plays both sides
demo_t:     .res 2
demo_pair:  .res 1
bio_n:      .res 1       ; 0 first fighter's bio, 1 the second's
bio_t:      .res 2
other_cpu:  .res 9       ; the second computer player's memory
new:        .res 1       ; keys newly pressed
vq_n:       .res 1       ; a piece of one line for the next blank
vq_hi:      .res 1
vq_lo:      .res 1
vq_buf:     .res 16

.segment "CODE2"
.include "build/menu.inc"

; ---- drawing ----
.proc vq_flush       ; in the blank
  ldx vq_n
  beq done
  lda vq_hi
  sta $2006
  lda vq_lo
  sta $2006
  ldx #0
: lda vq_buf,x
  sta $2007
  inx
  cpx vq_n
  bne :-
  lda #0
  sta vq_n
  lda #$20
  sta $2006
  lda #0
  sta $2006
done:
  rts
.endproc

; screen off, black, everything blank and ready for print. Palettes: 0 white, 1 yellow.
.proc text_begin
  jsr screen_off
  lda #0
  sta $5130
  sta vq_n
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  ldx #0
: lda plain_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  ; fall through
.endproc
.proc text_blank
  ldx #0             ; no sprites
  lda #$FF
: sta OAM,x
  inx
  bne :-
  lda #$20
  sta $2006
  lda #0
  sta $2006
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  ldx #0
: lda #0
  sta $2007
  sta $2007
  sta $2007
  sta $2007
  lda #HUD_BANK
  sta $5C00,x
  sta $5D00,x
  sta $5E00,x
  sta $5F00,x
  inx
  bne :-
  rts
.endproc
plain_pal: .byte $0F,$30,$30,$30, $0F,$28,$28,$28, $0F,$30,$30,$30, $0F,$30,$30,$30

.proc text_end       ; A = the new mode
  sta mode
  lda #1
  sta $5104
  jmp screen_on
.endproc

; tmp = row, tmp+1 = column -> tmp+2/tmp+3 = offset in the screen
.proc cell
  lda tmp
  lsr a
  lsr a
  lsr a
  sta tmp+3
  lda tmp
  asl a
  asl a
  asl a
  asl a
  asl a
  ora tmp+1
  sta tmp+2
  rts
.endproc

; point $2006 and cptr (ExRAM) at row tmp, column tmp+1
.proc seek
  jsr cell
  lda tmp+3
  ora #$20
  sta $2006
  lda tmp+2
  sta $2006
  sta cptr
  lda tmp+3
  ora #$5C
  sta cptr+1
  rts
.endproc

; ptr -> lines of: row, column, palette, letters, $FF; a row of $FF ends the screen.
; A = bits added to every line's extended attribute (the font's bank).
.proc print
  sta tmp+5
  ldy #0
line:
  lda (ptr),y
  cmp #$FF
  beq done
  sta tmp
  iny
  lda (ptr),y
  sta tmp+1
  iny
  lda (ptr),y        ; palette
  iny
  lsr a
  ror a
  ror a
  and #$C0
  ora tmp+5
  sta tmp+4
  sty tmp+6
  jsr seek
  ldy tmp+6
letter:
  lda (ptr),y
  iny
  cmp #$FF
  beq line
  sta $2007
  sty tmp+6
  ldy #0
  lda tmp+4
  sta (cptr),y
  inc cptr
  bne :+
  inc cptr+1
: ldy tmp+6
  jmp letter
done:
  rts
.endproc

.macro PRINT label
  lda #<label
  sta ptr
  lda #>label
  sta ptr+1
  lda #HUD_BANK
  jsr print
.endmacro

; Y = first of 6 digits in the score table (or $FF for the live score): write them
.proc put_digits
  cpy #$FF
  beq live
  ldx #6
: lda save_table,y
  clc
  adc #DIGIT0
  sta $2007
  iny
  dex
  bne :-
  rts
live:
  ldy #0
: lda score,y
  clc
  adc #DIGIT0
  sta $2007
  iny
  cpy #6
  bne :-
  rts
.endproc

.proc newkeys        ; -> A, new, Z
  jsr read_pads
  lda prev
  eor #$FF
  and pad
  sta new
  rts
.endproc

; ---- hooks into the title, the result screen and the fight ----
.proc title_extra    ; the screen is off
  lda #2
  sta $5104
  lda #$22           ; row 23, column 8
  sta $2006
  lda #$E8
  sta $2006
  ldx #0
: lda txt_title_opt,x
  sta $2007
  lda #HUD_BANK      ; palette 0 of the title: white enough
  sta $5EE8,x
  inx
  cpx #15
  bne :-
  lda #0
  sta idle_t
  sta idle_t+1
  rts
.endproc

; A = keys newly pressed on the title. Carry set if dealt with here.
.proc title_hook
  sta new
  lda pad
  beq quiet
  lda #0
  sta idle_t
  sta idle_t+1
  beq awake
quiet:
  inc idle_t
  bne :+
  inc idle_t+1
: lda idle_t
  cmp #<IDLE
  lda idle_t+1
  sbc #>IDLE
  bcc awake
  lda #0
  sta bio_n
  jsr load_bio
  sec
  rts
awake:
  lda new
  and #BTN_SELECT
  beq no
  lda #0
  sta opt_row
  jsr load_options
  sec
  rts
no:
  clc
  rts
.endproc

.proc think          ; player 2's buttons; in the demo, player 1's too
  lda demo
  bne both
  lda versus
  bne done
  jmp cpu_think
done:
  rts
both:
  jsr cpu_think
  jsr swap_players
  jsr cpu_think
  ; fall through
.endproc
.proc swap_players
.macro SWAP field
  ldx field
  ldy field+1
  stx field+1
  sty field
.endmacro
  SWAP down
  SWAP dizzy
  SWAP stun
  SWAP guard
  SWAP move
  SWAP yh
  SWAP yl
  SWAP pad
  SWAP pon
  SWAP xh
  SWAP face
  SWAP f_char
  ldx #8
: lda cpu_ptr,x
  ldy other_cpu,x
  sta other_cpu,x
  tya
  sta cpu_ptr,x
  dex
  bpl :-
  rts
.endproc

; Y = level from the opponents beaten -> with the difficulty applied
.proc level_adjust
  lda demo
  beq :+
  ldy #4
  rts
: lda opt_level
  cmp #1
  beq done
  bcs harder
  dey
  dey
  bpl done
  ldy #0
done:
  rts
harder:
  iny
  iny
  iny
  cpy #8
  bcc done
  ldy #7
  rts
.endproc

; during the demo: any key or the time limit goes back to the title. Carry set if gone.
.proc demo_gate
  lda demo
  beq no
  lda pad            ; real keys: the computer's are filled in later
  ora pad+1
  bne demo_quit
  inc demo_t
  bne :+
  inc demo_t+1
: lda demo_t
  cmp #<DEMO_TIME
  lda demo_t+1
  sbc #>DEMO_TIME
  bcs demo_quit
no:
  clc
  rts
.endproc
.proc demo_over      ; the demo's round has ended
  lda demo
  bne demo_quit
  clc
  rts
.endproc
.proc demo_quit
  lda #0
  sta demo
  sta cursor
  sta cursor+1
  jsr music_stop
  jsr load_title
  sec
  rts
.endproc

; ---- the attract loop: two bios, then those two fight ----
.proc bio_who        ; -> A = the character shown now
  lda demo_pair
  clc
  adc bio_n
  cmp #NUM_CHARS
  bcc :+
  sbc #NUM_CHARS
: rts
.endproc

.proc load_bio
  jsr screen_off
  lda #0
  sta $5130
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  ldx #0
: lda select_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr text_blank
  jsr bio_who
  tax
  ldy char_card,x    ; copy this card out of the selection screen
  lda #BANK_LOAD
  sta $5115
  lda card_row_lo,y
  sta ptr
  lda card_row_hi,y
  sta ptr+1
  lda card_rows,y
  sta tmp+6
  lda #5             ; row on this screen
  sta tmp
  lda #12
  sta tmp+1
row:
  jsr seek
  ldy #0
: lda ptr            ; select_nt + offset
  clc
  adc #<select_nt
  sta fptr
  lda ptr+1
  adc #>select_nt
  sta fptr+1
  lda (fptr),y
  sta $2007
  lda ptr
  clc
  adc #<select_ex
  sta fptr
  lda ptr+1
  adc #>select_ex
  sta fptr+1
  lda (fptr),y
  sta (cptr),y
  iny
  cpy #8
  bne :-
  lda ptr
  clc
  adc #32
  sta ptr
  bcc :+
  inc ptr+1
: inc tmp
  dec tmp+6
  bne row
  lda #BANK_PLAY
  sta $5115
  jsr bio_who
  tax
  lda bio_lo,x
  sta ptr
  lda bio_hi,x
  sta ptr+1
  lda #HUD_BANK
  jsr print
  lda #0
  sta bio_t
  sta bio_t+1
  lda #MODE_BIO
  jmp text_end
.endproc
; where each card's block of 8 columns starts on the selection screen, and its rows
.define CARD_AT 6*32+0, 6*32+8, 6*32+16, 6*32+24, 12*32+0, 12*32+8, 12*32+16, 12*32+24, 19*32+2, 19*32+12, 19*32+22
card_row_lo: .lobytes CARD_AT
card_row_hi: .hibytes CARD_AT
card_rows:   .byte 6,6,6,6, 7,7,7,7, 6,6,6

.proc bio_tick
  inc ticks
  jsr newkeys
  beq :+
  jmp load_title
: inc bio_t
  bne :+
  inc bio_t+1
: lda bio_t
  cmp #<BIO_TIME
  lda bio_t+1
  sbc #>BIO_TIME
  bcc done
  lda bio_n
  bne fight
  inc bio_n
  jmp load_bio
done:
  rts
fight:
  lda #1
  sta demo
  lda #0
  sta versus
  sta demo_t
  sta demo_t+1
  sta wins
  sta wins+1
  sta altc
  sta altc+1
  sta bio_n
  ldx #NUM_CHARS-1
: sta beaten,x
  dex
  bpl :-
  ldx #8
: sta other_cpu,x
  dex
  bpl :-
  lda #<s_wait       ; the second computer player starts by waiting
  sta other_cpu
  lda #>s_wait
  sta other_cpu+1
  jsr bio_who        ; bio_n is 0 again: the first of the pair
  tax
  lda char_card,x
  sta cursor
  inc bio_n
  jsr bio_who
  tax
  lda char_card,x
  sta cursor+1
  ldx demo_pair      ; next time, the next two
  inx
  inx
  cpx #NUM_CHARS
  bcc :+
  txa
  sbc #NUM_CHARS
  tax
: stx demo_pair
  jmp load_fight
.endproc

; ---- options ----
.proc load_options
  jsr music_stop
  jsr text_begin
  PRINT scr_options
  lda #0
  sta row_at
  lda #MODE_OPTIONS
  jmp text_end
.endproc

.proc options_tick
  inc ticks
  jsr newkeys
  and #BTN_UP
  beq :+
  dec opt_row
  bpl :+
  lda #5
  sta opt_row
: lda new
  and #(BTN_DOWN|BTN_SELECT)
  beq :+
  inc opt_row
  lda opt_row
  cmp #6
  bcc :+
  lda #0
  sta opt_row
: lda new
  and #BTN_B
  beq :+
  jmp leave
: ldy #0             ; Y = -1, 0 or 1
  lda new
  and #BTN_LEFT
  beq :+
  dey
: lda new
  and #(BTN_RIGHT)
  beq :+
  iny
: sty tmp
  ldx opt_row
  cpx #2
  bcs tests
  lda new            ; difficulty and time: A steps forward too
  and #BTN_A
  beq :+
  inc tmp
: lda opt_level,x
  clc
  adc tmp
  bpl :+
  lda #2
: cmp #3
  bcc :+
  lda #0
: sta opt_level,x
  jmp draw
tests:
  cpx #2
  bne sounds
  lda opt_music
  clc
  adc tmp
  bpl :+
  lda #NUM_SONGS-1
: cmp #NUM_SONGS
  bcc :+
  lda #0
: sta opt_music
  lda new
  and #BTN_A
  beq draw
  lda opt_music
  sta m_kind
  lda #BANK_MUSIC
  sta $5115
  jsr music_start
  lda #BANK_PLAY
  sta $5115
  jmp draw
sounds:
  cpx #3
  bne others
  lda opt_sound
  clc
  adc tmp
  bpl :+
  lda #2
: cmp #3
  bcc :+
  lda #0
: sta opt_sound
  lda new
  and #BTN_A
  beq draw
  lda #0
  sta sfx_busy
  lda opt_sound
  clc
  adc #1
  jsr sfx_play
  jmp draw
others:
  lda new
  and #BTN_A
  beq draw
  cpx #4
  bne leave
  jsr save_store
  lda #NEXT_OPTIONS
  sta after
  jmp load_scores
leave:
  jsr save_store
  jsr music_stop
  jmp load_title
draw:                ; one line a frame: its pointer, then its value
  ldx row_at         ; a line lasts two frames: the pointer, then the value
  lda ticks
  and #1
  bne :+
  inx
  cpx #6
  bcc :+
  ldx #0
: stx row_at
  txa                ; rows 9, 11 ... 19
  asl a
  clc
  adc #9
  sta tmp
  lda #4
  sta tmp+1
  jsr cell
  lda tmp+3
  ora #$20
  sta vq_hi
  lda tmp+2
  sta vq_lo
  ldy #15            ; clear: column 4 the pointer, 19.. the value
  lda #MENU_SPACE
: sta vq_buf,y
  dey
  bpl :-
  cpx opt_row
  bne :+
  lda #MENU_POINT
  sta vq_buf
: lda vq_lo          ; keep the names: write only the pointer...
  sta tmp+4
  lda #1
  sta vq_n
  lda row_at         ; ...unless this is the value's turn
  lda ticks
  and #1
  beq done
  lda tmp+4
  clc
  adc #15            ; column 19
  sta vq_lo
  lda #MENU_SPACE
  sta vq_buf
  cpx #0
  bne not_level
  lda opt_level
  asl a
  sta tmp
  asl a
  clc
  adc tmp            ; * 6
  tay
  ldx #0
: lda txt_levels,y
  sta vq_buf,x
  iny
  inx
  cpx #6
  bne :-
  stx vq_n
done:
  rts
not_level:
  cpx #1
  bne not_time
  ldy opt_time
  lda time_tens,y
  clc
  adc #DIGIT0
  sta vq_buf
  lda time_units,y
  clc
  adc #DIGIT0
  sta vq_buf+1
  lda #2
  sta vq_n
  rts
not_time:
  cpx #2
  bne not_music
  lda opt_music
  jmp number
not_music:
  cpx #3
  bne nothing
  lda opt_sound
number:              ; A + 1 as two digits
  clc
  adc #1
  ldy #DIGIT0
: cmp #10
  bcc :+
  sbc #10
  iny
  bne :-
: clc
  adc #DIGIT0
  sty vq_buf
  sta vq_buf+1
  lda #2
  sta vq_n
  rts
nothing:
  lda #0
  sta vq_n
  rts
.endproc

; ---- scores ----
; a round has been judged: add what player 1 did in it
.proc judge_and_score
  jsr judge
  lda versus
  ora demo
  bne done
  lda #100           ; 10 points for each point of damage dealt
  sec
  sbc health+1
  jsr add_tens
  lda rwin
  bne done
  lda health         ; winning: 20 for each point of health left...
  jsr add_tens
  lda health
  jsr add_tens
  ldx secs           ; ...10 for each second...
  beq units
: lda #10
  jsr add_tens
  dex
  bne :-
units:
  lda secs+1
  jsr add_tens
  lda health
  cmp #100
  bne done
  lda #100           ; ...and 1000 for not being touched
  jsr add_tens
done:
  rts
.endproc
.proc add_tens       ; A = tens of points. Keeps X.
  tay
  beq done
one:
  stx tmp
  ldx #4
: inc score,x
  lda score,x
  cmp #10
  bcc :+
  lda #0
  sta score,x
  dex
  bpl :-
: ldx tmp
  dey
  bne one
done:
  rts
.endproc
.proc score_reset
  lda #0
  ldx #5
: sta score,x
  dex
  bpl :-
  rts
.endproc

; A = where to go afterwards. Ask for a name if the score makes the table.
.proc score_done
  sta after
  ldx #0             ; entry
  ldy #0             ; its offset
entry:
  sty tmp
  ldx #0
: lda score,x
  cmp save_table+4,y
  bcc lower
  bne higher
  iny
  inx
  cpx #6
  bne :-
lower:
  lda tmp
  clc
  adc #ENTRY
  tay
  cmp #ENTRY*ENTRIES
  bcc entry
  jsr score_reset
  jmp go_after
higher:
  lda tmp
  sta rank           ; offset of the new line
  ldx #ENTRY*(ENTRIES-1)-1
: cpx rank           ; move the lower lines down
  bcc place
  lda save_table,x
  sta save_table+ENTRY,x
  dex
  bpl :-
place:
  ldx rank
  ldy #0
: lda score,y
  sta save_table+4,x
  inx
  iny
  cpy #6
  bne :-
  lda #0
  sta name_at
  sta name_ix
  lda #36            ; spaces
  sta name_ix+1
  sta name_ix+2
  sta name_ix+3
  jsr name_keep
  jmp load_name
.endproc

.proc name_keep      ; the letters into the table
  ldx rank
  ldy #0
: sty tmp
  lda name_ix,y
  tay
  lda name_chars,y
  sta save_table,x
  ldy tmp
  inx
  iny
  cpy #4
  bne :-
  rts
.endproc

.proc load_name
  jsr music_stop
  jsr text_begin
  PRINT scr_name
  lda #10
  sta tmp
  lda #16
  sta tmp+1
  jsr seek
  ldy #$FF
  jsr put_digits
  ldx #5             ; the digits in the white of palette 0
  lda #HUD_BANK
: sta $5C00+10*32+16,x
  dex
  bpl :-
  lda #MODE_NAME
  jmp text_end
.endproc

.proc name_tick
  inc ticks
  jsr newkeys
  ldx name_at
  and #BTN_UP
  beq :+
  inc name_ix,x
  lda name_ix,x
  cmp #37
  bcc :+
  lda #0
  sta name_ix,x
: lda new
  and #BTN_DOWN
  beq :+
  dec name_ix,x
  bpl :+
  lda #36
  sta name_ix,x
: lda new
  and #(BTN_B|BTN_LEFT)
  beq :+
  cpx #0
  beq :+
  dec name_at
: lda new
  and #(BTN_A|BTN_RIGHT)
  beq :+
  inc name_at
  lda name_at
  cmp #4
  bcc :+
  lda new
  and #BTN_A
  bne finish
  dec name_at
: lda new
  and #BTN_START
  bne finish
  lda #$22           ; rows 16 and 17, column 14, in turn
  sta vq_hi
  lda ticks
  and #1
  bne marks
  lda #$0E
  sta vq_lo
  ldx #3
: ldy name_ix,x
  lda name_chars,y
  sta vq_buf,x
  dex
  bpl :-
  bmi queued
marks:
  lda #$2E
  sta vq_lo
  ldx #3
  lda #MENU_SPACE
: sta vq_buf,x
  dex
  bpl :-
  ldx name_at
  lda #MENU_DASH
  sta vq_buf,x
queued:
  lda #4
  sta vq_n
  rts
finish:
  jsr name_keep
  jsr save_store
  jsr score_reset
  jmp load_scores
.endproc

.proc load_scores
  jsr text_begin
  PRINT scr_scores
  lda #10
  sta tmp
  lda #0
  sta tmp+6          ; offset in the table
line:
  lda #9
  sta tmp+1
  jsr seek
  ldy tmp+6
  ldx #4
: lda save_table,y
  sta $2007
  iny
  dex
  bne :-
  lda #MENU_SPACE
  sta $2007
  sta $2007
  sta $2007
  sta $2007
  jsr put_digits
  inc tmp
  inc tmp
  lda tmp+6
  clc
  adc #ENTRY
  sta tmp+6
  cmp #ENTRY*ENTRIES
  bcc line
  lda #MODE_SCORES
  jmp text_end
.endproc

.proc scores_tick
  inc ticks
  jsr newkeys
  and #(BTN_A|BTN_B|BTN_START)
  bne go_after
  rts
.endproc

.proc go_after
  lda after
  beq title
  cmp #NEXT_OPTIONS
  beq options
  ldy f_char         ; the champion's ending, if there is one
  lda end_first,y
  bmi select
  sta end_at
  lda end_count,y
  sta end_left
  jmp load_ending
select:
  jmp load_select
options:
  jmp load_options
title:
  jmp load_title
.endproc

.proc champion       ; every opponent beaten: the bosses are unlocked for good
  lda #1
  sta unlocked
  jsr save_store
  lda #NEXT_ENDING
  jmp score_done
.endproc
.proc game_over_done
  lda #NEXT_TITLE
  jmp score_done
.endproc

; ---- the result screen: the winner's words, and player 1's score ----
.proc post_text      ; the screen is off, ExRAM is plain RAM, BANK_LOAD is mapped
  ldx winner
  ldy f_char,x
  lda taunt_lo,y
  sta ptr
  lda taunt_hi,y
  sta ptr+1
  lda #31            ; its own copy of the lettering
  jsr print
  lda versus
  bne done
  lda #1
  sta tmp
  lda #10
  sta tmp+1
  jsr seek
  ldx #0
: lda txt_score,x
  sta $2007
  inx
  cpx #6
  bne :-
  ldy #$FF
  jsr put_digits
  ldx #11
  lda #$C0|31
: sta $5C00+32+10,x
  dex
  bpl :-
done:
  rts
.endproc

.proc menu_tick
  lda mode
  cmp #MODE_OPTIONS
  bne :+
  jmp options_tick
: cmp #MODE_SCORES
  bne :+
  jmp scores_tick
: cmp #MODE_NAME
  bne :+
  jmp name_tick
: jmp bio_tick
.endproc
