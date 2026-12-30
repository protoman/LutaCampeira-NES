; The GAME MODE menu and, under it, the list of bonus stages. The last line of each goes back,
; as B does.

MODE_LIST = 12       ; above MODE_OPTIONS: the NMI draws what is queued

.segment "CODE"
.proc load_list      ; list_id: 0 the game modes, 1 the bonus stages
  jsr text_begin
  jsr map_load     ; the two screens' words are there
  lda list_id
  bne bonuses
  PRINT scr_modes
  jmp shown
bonuses:
  PRINT scr_bonus
shown:
  jsr map_play
  lda #TITLE_SONG
  jsr play_song
  lda #MODE_LIST
  jmp text_end
.endproc

.segment "RODATA"
.proc list_tick
  inc ticks
  jsr newkeys
  ldx #3             ; the last line: RETURN
  lda list_id
  beq :+
  ldx #1
: stx tmp
  lda new
  and #BTN_UP
  beq :+
  lda list_row
  beq :+
  dec list_row
: lda new
  and #BTN_DOWN
  beq :+
  lda list_row
  cmp tmp
  bcs :+
  inc list_row
: lda new
  and #BTN_B
  bne back
  lda new
  and #(BTN_A|BTN_START)
  bne chosen
  ldx arrow_n        ; one line a frame: the arrow, or nothing
  dex
  bpl :+
  ldx tmp
: stx arrow_n
  lda #MENU_SPACE
  cpx list_row
  bne :+
  lda #MENU_POINT
: sta vq_buf
  lda list_lo,x
  sta vq_lo
  lda list_hi,x
  sta vq_hi
  lda #1
  sta vq_n
  rts
chosen:
  lda list_row
  cmp tmp
  beq back
  ldy list_id
  bne bonus_picked
  cmp #2
  beq bonuses
  sta vs_mode        ; 0 arcade, 1 versus
  lda #0
  sta free_bonus
  jmp load_select
bonuses:
  lda #1
  jmp show_list
bonus_picked:        ; there is one so far; choose who plays it
  lda #1
  sta free_bonus
  lda #0
  sta vs_mode
  jmp load_select
back:
  lda list_id
  beq :+
  lda #0
  jmp show_list
: jmp load_title
list_lo: .byte $4A, $8A, $CA, $0A    ; column 10 of rows 10, 12, 14 and 16
list_hi: .byte $21, $21, $21, $22
.endproc

.proc show_list      ; A = which
  sta list_id
  lda #0
  sta list_row
  jmp load_list
.endproc

.proc bonus_over     ; on to the next opponent, or back to the list it was picked from
  lda #0
  sta bonus
  lda free_bonus
  bne :+
  jmp ladder
: lda #0
  sta free_bonus
  lda #1
  jmp show_list
.endproc
.segment "CODE"
