; Round messages, timer, pause, continue and game over, dizziness and throws.
HUD_BANK = 52              ; the 4 KB tile bank of the game's own lettering
HUD_TILE = $80 | HUD_BANK  ; extended attribute: set 3 (the bars'), that bank
INTRO = 100                ; frames of "ROUND n" and "FIGHT!"
INTRO_GO = 40              ; control is given when this many are left
ROUND_TENS = 6             ; seconds in a round: 60
MSG_FIGHT = 5
MSG_KO = 6
MSG_TIME = 7
MSG_DRAW = 8
MSG_PAUSE = 9
DIZZY_AT = 25              ; damage taken in quick succession that stuns
DIZZY_TIME = 120
HEAT_TIME = 120            ; damage counts together for this long
THROW_REACH = 30
THROW_DAMAGE = 10

.segment "CODE"

; A = message
.proc say
  sta hud_msg
  lda #1
  sta hud_dirty
  rts
.endproc

; The rest lives in PRG bank 0, which is at $8000 whenever the game logic runs (the fixed
; bank is full). Only what the NMI calls has to stay in CODE.
.segment "RODATA"

; Called by load_fight with the screen off, ExRAM open for writing.
.proc round_start
  ldx #15
  lda #HUD_TILE
: sta $5C28,x        ; row 1, the middle 16 columns
  dex
  bpl :-
  sta $5C4F          ; the timer, between the round marks
  sta $5C50
  ldx #1
  lda #0
: sta heat,x
  sta heat_t,x
  sta dizzy,x
  dex
  bpl :-
  sta paused
  sta timeup
  sta secs+1
  ldx opt_time       ; chosen in the options
  lda time_units,x
  sta secs+1
  lda time_tens,x
  sta secs
  lda #60
  sta sec_t
  lda #INTRO
  sta intro_t
  lda wins           ; the round's number; the third can only be the last
  clc
  adc wins+1
  cmp #3
  bcc :+
  lda #3
: clc
  adc #1
  jsr say
  rts
.endproc

; In the blank, only when something changed.
.segment "CODE"
.proc hud_write
  lda hud_dirty
  beq done
  lda #0
  sta hud_dirty
  lda #$20
  sta $2006
  lda #$28
  sta $2006
  lda hud_msg
  asl a
  asl a
  asl a
  asl a
  tax
  ldy #16
: lda msg_tiles,x
  sta $2007
  inx
  dey
  bne :-
  lda #$20
  sta $2006
  lda #$4F
  sta $2006
  lda secs
  clc
  adc #DIGIT0
  sta $2007
  lda secs+1
  clc
  adc #DIGIT0
  sta $2007
done:
  rts
.endproc

.segment "RODATA"

; C set while the game is paused. Start toggles it in a fight.
.proc pause_check
  lda over_t
  ora intro_t
  bne running
  lda prev
  eor #$FF
  and pad
  and #BTN_START
  bne toggle
  lda versus
  beq state
  lda prev+1
  eor #$FF
  and pad+1
  and #BTN_START
  beq state
toggle:
  lda paused
  eor #1
  sta paused
  beq resume
  lda #0             ; silence while paused
  sta $4015
  lda #MSG_PAUSE
  jsr say
  jmp state
resume:
  lda #$0F
  sta $4015
  lda #$08
  sta $400F          ; the noise needs its length counter again
  lda #$FF           ; make the music write its notes again
  sta m_hi1
  sta m_hi2
  sta m_hi3
  lda #0
  jsr say
state:
  lda paused
  beq running
  sec
  rts
running:
  clc
  rts
.endproc

; The start of a round: nobody moves until "FIGHT!". C set while they must not.
.proc intro_step
  lda intro_t
  beq free
  dec intro_t
  lda intro_t
  bne :+
  jsr say            ; A = 0: clear
  jmp free
: cmp #INTRO_GO
  bne :+
  lda #MSG_FIGHT
  jsr say
: lda intro_t
  cmp #INTRO_GO
  bcc free
  lda #0
  sta pad
  sta pad+1
  sta prev
  sta prev+1
  sec
  rts
free:
  clc
  rts
.endproc

.proc clock
  lda intro_t
  bne done
  dec sec_t
  bne done
  lda #60
  sta sec_t
  lda #1
  sta hud_dirty
  dec secs+1
  bpl check
  lda #9
  sta secs+1
  dec secs
check:
  lda secs
  ora secs+1
  bne done
  lda #1
  sta timeup
done:
  rts
.endproc

; The first frame of a finished round: who took it, and say why.
.proc judge
  lda timeup
  bne by_time
  lda #MSG_KO
  jsr say
  lda health
  beq first_out
  lda #0
  beq decided
first_out:
  lda health+1
  beq nobody
  lda #1
  bne decided
by_time:
  lda #MSG_TIME
  jsr say
  lda health
  cmp health+1
  beq nobody
  bcc second
  lda #0
  beq decided
second:
  lda #1
decided:
  sta rwin
  tax
  inc wins,x
  jmp calm
nobody:
  lda #2
  sta rwin
calm:
  lda #0
  sta dizzy
  sta dizzy+1
  sta pon
  sta pon+1
  rts
.endproc

; Y = the fighter being hit, tmp = damage. Quick damage adds up to dizziness.
.proc heat_up
  lda dizzy,y
  beq adds
  lda #0             ; a hit wakes a dizzy fighter
  sta dizzy,y
  sta heat,y
  rts
adds:
  lda heat,y
  bne :+
  lda #HEAT_TIME     ; two seconds from the first hit
  sta heat_t,y
  lda #0
: clc
  adc tmp
  sta heat,y
  cmp #DIZZY_AT
  bcc wait
  lda #DIZZY_TIME
  sta dizzy,y
  lda #0
  sta heat,y
wait:
  rts
.endproc

.proc cool_down      ; X = fighter
  lda heat_t,x
  beq done
  dec heat_t,x
  bne done
  lda #0
  sta heat,x
done:
  rts
.endproc

; X = attacker, standing. A and B together, close to a standing opponent: a throw, which
; blocking does not stop. Holding back throws to the other side. C set if it happened.
.proc try_throw
  lda pad,x
  and #(BTN_A|BTN_B)
  cmp #(BTN_A|BTN_B)
  bne no
  lda prev,x
  eor #$FF
  and pad,x
  and #(BTN_A|BTN_B)
  beq no
  lda yh,x
  ora yl,x
  bne no
  txa
  eor #1
  tay
  lda down,y
  ora yh,y
  ora yl,y
  bne no
  lda xh,x
  sec
  sbc xh,y
  bcs :+
  eor #$FF
  adc #1
: cmp #THROW_REACH+1
  bcc yes
no:
  clc
  rts
yes:
  lda #BTN_A         ; the attacker swings a strong punch that cannot hit again
  sta button,x
  lda #0
  sta motion,x
  sta hold,x
  sta late,x
  sta stepi,x
  jsr has_move
  iny
  lda (sptr),y
  sta move,x
  jsr load_step
  lda #1
  sta landed,x
  txa
  eor #1
  tay
  lda face,x
  sta tmp+1          ; forward
  lda dir,x
  cmp #4
  bne forward
  lda face,x         ; back: put the opponent behind first
  bne behind_right
  lda xh,x
  sec
  sbc #20
  jmp moved
behind_right:
  lda xh,x
  clc
  adc #20
moved:
  sta xh,y
  lda tmp+1
  eor #1
  sta tmp+1
forward:
  lda #THROW_DAMAGE
  sta tmp
  lda #1
  sta knock
  sta throwing       ; guarding does not help
  jsr damage
  lda #0
  sta throwing
  sec
  rts
.endproc

; X = fighter. Three stars turning over a dizzy head.
.proc draw_stars
  lda dizzy,x
  beq done
  lda down,x
  bne done
  lda #FLOOR-66
  sec
  sbc yh,x
  sta tmp
  lda ticks
  lsr a
  lsr a
  sta tmp+1
  lda xh,x
  sta tmp+2
  stx tmp+3          ; also the palette: the fighter's own
  lda #3
  sta tmp+4
  ldy oam_i
star:
  lda tmp+1
  and #7
  tax
  lda tmp
  clc
  adc star_dy,x
  sta OAM,y
  lda #STAR_TILE
  sta OAM+1,y
  lda tmp+3
  sta OAM+2,y
  lda tmp+2
  clc
  adc star_dx,x
  sta OAM+3,y
  iny
  iny
  iny
  iny
  inc tmp+1
  inc tmp+1
  inc tmp+1
  dec tmp+4
  bne star
  sty oam_i
  ldx tmp+3
done:
  rts
star_dx:  .byte <-16, <-12, <-4, 4, 8, 4, <-4, <-12
star_dy:  .byte 0, <-3, <-4, <-3, 0, 3, 4, 3
.endproc

; A black screen with a line of lettering: X = its length, ptr = its tiles.
.proc text_screen
  stx tmp
  jsr screen_off
  jsr music_stop
  lda #0
  sta $5130
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  ldx #4
: lda #$0F
  sta $2007
  lda #$30
  sta $2007
  sta $2007
  sta $2007
  dex
  bne :-
  ldx #0             ; no sprites
  lda #$FF
: sta OAM,x
  inx
  bne :-
  lda #$20
  sta $2006
  lda #0
  sta $2006
  lda #2
  sta $5104
  ldx #0
: lda #0             ; tile 0 of the lettering is blank
  sta $2007
  sta $2007
  sta $2007
  sta $2007
  lda #HUD_TILE
  sta $5C00,x
  sta $5D00,x
  sta $5E00,x
  sta $5F00,x
  inx
  bne :-
  lda #$21           ; row 13, centred
  sta $2006
  lda #32
  sec
  sbc tmp
  lsr a
  clc
  adc #$A0
  sta $2006
  ldy #0
: lda (ptr),y
  sta $2007
  iny
  cpy tmp
  bne :-
  lda #1
  sta $5104
  rts
.endproc

; Player 1 lost: nine counts to take the same opponent again.
.proc load_continue
  lda #<txt_continue
  sta ptr
  lda #>txt_continue
  sta ptr+1
  ldx #TXT_CONTINUE
  jsr text_screen
  lda #9
  sta cont_n
  lda #60
  sta sec_t
  lda #$22           ; the count, two rows down
  sta $2006
  lda #$10
  sta $2006
  lda #DIGIT0+9
  sta $2007
  lda #6
  sta mode
  jmp screen_on
.endproc

; In the blank: no sprites are spent on an aura, the fighter's own colours turn purple.
.segment "CODE"
.proc glow_write
  ldx #1
each:
  ldy move,x
  beq plain
  lda move_glow-1,y
  beq plain
  jsr at_palette
  lda ticks
  and #4
  beq :+
  lda #$14
  sta $2007
  lda #$27
  sta $2007
  lda #$03
  sta $2007
  bne next
: lda #$24
  sta $2007
  lda #$36
  sta $2007
  lda #$13
  sta $2007
  bne next
plain:
  lda f_char,x
  cmp #PUTON         ; only this one's colours are ever changed
  bne next
  jsr at_palette
  asl a              ; A = character: (character * 2 + player) * 3
  sta glow_at
  lda altc,x
  clc
  adc glow_at
  sta glow_at
  asl a
  clc
  adc glow_at
  tay
  lda body_pal,y
  sta $2007
  lda body_pal+1,y
  sta $2007
  lda body_pal+2,y
  sta $2007
next:
  dex
  bpl each
  rts
at_palette:          ; point at this fighter's body colours; returns A = its character
  lda #$3F
  sta $2006
  lda body_at,x
  sta $2006
  lda f_char,x
  rts
.endproc

.segment "CODE"
.proc continue_digit ; in the blank
  lda #$22
  sta $2006
  lda #$10
  sta $2006
  lda cont_n
  clc
  adc #DIGIT0
  sta $2007
  lda #$20
  sta $2006
  lda #0
  sta $2006
  rts
.endproc

.segment "RODATA"
.proc continue_tick
  inc ticks
  jsr read_pads
  lda prev
  eor #$FF
  and pad
  tax
  and #(BTN_A|BTN_START)
  beq :+
  lda #0
  sta wins
  sta wins+1
  jmp load_fight
: txa
  and #BTN_B
  bne load_gameover
  dec sec_t
  bne done
  lda #60
  sta sec_t
  lda cont_n
  beq load_gameover
  dec cont_n
done:
  rts
.endproc

.proc load_gameover
  lda #<txt_gameover
  sta ptr
  lda #>txt_gameover
  sta ptr+1
  ldx #TXT_GAMEOVER
  jsr text_screen
  lda #180
  sta post_t
  lda #7
  sta mode
  jmp screen_on
.endproc

.proc gameover_tick
  inc ticks
  jsr read_pads
  dec post_t
  beq over
  lda prev
  eor #$FF
  and pad
  and #(BTN_A|BTN_START)
  bne over
  rts
over:
  jmp game_over_done
.endproc

.segment "CODE"
