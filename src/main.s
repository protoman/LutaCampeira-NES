; 1-on-1 fighting engine, milestone 1. MMC5, NTSC.
OAM   = $0200
FLOOR = 208          ; screen y of the fighters' feet
XMIN  = 24
XMAX  = 231
BODY  = 20           ; minimum distance between fighters on the ground
STUN  = 16
WINS_NEEDED = 2
SPY = 6              ; her fan needs her own sprite palette
MASH_WINDOW = 20     ; frames allowed between repeated presses
CAPOEIRA = 3         ; the character with two garment colours
BANK_PLAY = $80      ; $5115: 16 KB of PRG ROM at $8000
BANK_LOAD = $82
BANK_LOGO = $98        ; PRG12
BANK_MUSIC = $84
BANK_META = $86      ; sprite lists
BANK_META2 = $8E     ; the bosses' sprite lists
PRESIDENT = 8        ; the first boss: the three have their own colours
CARD_CHR = 2         ; $5130: the result cards sit 512 KB further on
FIGHTER = 7          ; his can is drawn in the body colours
PUTON = 10           ; glows purple in the flying ram

MODE_VS = 7
BTN_A = $80
BTN_START = $10
BTN_SELECT = $20
BTN_LEFT = $02
BTN_RIGHT = $01
BTN_UP = $08
BTN_DOWN = $04
BTN_B = $40

.segment "HEADER"
  .byte "NES", $1A, 64, 128, $52, $08, 0, 0, $70, 0, 0, 0, 0, 0
.segment "CHR"
  .incbin "build/stage_korea_chr.bin"
  .incbin "build/stage_gaucho_chr.bin"
  .incbin "build/stage_cosplayer_chr.bin"
  .incbin "build/stage_capoeira_chr.bin"
  .incbin "build/stage_indigena_chr.bin"
  .incbin "build/stage_trucker_chr.bin"
  .incbin "build/stage_spy_chr.bin"
  .incbin "build/stage_fighter_chr.bin"
  .incbin "build/stage_president_chr.bin"
  .incbin "build/stage_billionaire_chr.bin"
  .incbin "build/stage_puton_chr.bin"
  .incbin "build/select_chr.bin"
  .incbin "build/title_chr.bin", 0, 4096
  .incbin "build/tiles_title.bin"  ; banks 49, 50: the title fills only bank 48
  .incbin "build/logo_chr.bin"       ; 4 KB bank 51
  .incbin "build/hud_chr.bin"        ; 4 KB bank 52
  .incbin "build/bonus_chr.bin"      ; banks 53..60: the parking lot and the four cars
  .incbin "build/tiles_chr.bin"      ; banks 61..63: the temple yard and one tile stack
.segment "LOGO"
logo_data:  .incbin "build/logo_data.bin"   ; 1 KB of names, 1 KB of attributes
.segment "SPRCHR"
  .incbin "build/sprites.bin", 0, 40*4096
  .incbin "build/bag_chr.bin"       ; banks 40, 41: the sandbag
  .incbin "build/sprites.bin", 42*4096, 10*4096
.incbin "build/vs_chr.bin"      ; the VS screen, banks 52..63 of this half
.segment "CARDCHR"
  .incbin "build/post_chr.bin", 0, 31*4096   ; the cards, and in bank 30 big digits
  .incbin "build/hud_chr.bin"      ; the lettering again, within reach of that screen
  .incbin "build/end_chr.bin"       ; 128 KB into CHR2
.segment "ENDS0"
  .incbin "build/end_prg0.bin"
.segment "ENDS1"
  .incbin "build/end_prg1.bin"
.segment "ENDS2"
  .incbin "build/end_prg2.bin"
.segment "ENDS3"
  .incbin "build/end_prg3.bin"

.zeropage
frame_done: .res 1
ticks:      .res 1
ptr:        .res 2
tmp:        .res 6
oam_i:      .res 1
cam:        .res 1       ; 0..CAM_MAX
shown_x:    .res 1       ; scroll of the frame being drawn
col_f:      .res 1       ; ExRAM holds stage columns col_f+1 .. col_f+32
cptr:       .res 2
stage:      .res 1
stage_bank: .res 1
col_lop:    .res 2       ; this stage's column address tables
col_hip:    .res 2
bar_full:   .res 1       ; HUD tile of the health bar's yellow
split_on:   .res 1       ; this stage recolours set 3 below the bars
art_col:    .res 3       ; set 3 below the bars
hud_col:    .res 3       ; set 3 for the bars
m_kind:     .res 1
cpu_ptr:    .res 2       ; computer opponent: place in its input script
cpu_t:      .res 1
cpu_in:     .res 1
cpu_pm:     .res 1       ; what the player was doing last frame
cpu_pp:     .res 1
cpu_pa:     .res 1
cpu_rested: .res 1
cpu_level:  .res 1
seed:       .res 1
sptr:       .res 2       ; this character's special-move table
shot_pal:   .res 2       ; sprite palette of each fighter's projectile
banks:      .res 2       ; sprite CHR bank of each fighter
jvx:        .res 2       ; jump drift: 0 none, 1 right, 2 left
mode:       .res 1       ; 0 selection screen, 1 fight, 2 result, 3 title, 4 ending, 5 logo
end_at:     .res 1       ; ending screen being shown
end_left:   .res 1       ; screens of this ending still to see
cursor:     .res 2       ; card 0..10 of each player
ready_p:    .res 2       ; player confirmed
countdown:  .res 1
wins:       .res 2       ; rounds won in this match
over_t:     .res 1       ; frames since the round ended
versus:     .res 1       ; a second person is playing
winner:     .res 1
post_t:     .res 1
picked:     .res 1       ; the computer's opponent has been drawn
vs_mode:    .res 1       ; two players, chosen on the title
keep_run:   .res 1       ; back from a lost fight: the run goes on
sfx_pos:    .res 1
sfx_busy:   .res 1       ; priority of the effect playing, 0 if none
sfx_y:      .res 1
sfx_pulse:  .res 1       ; the effect is using pulse 1
q_val:      .res 1       ; scratch for the music volume
q_y:        .res 1
m_on:       .res 1
m_ptr:      .res 8       ; four voices
m_left:     .res 4       ; frames left of the note
m_len:      .res 4
m_note:     .res 4
m_age:      .res 4
m_hi1:      .res 1       ; last period high bytes written
m_hi2:      .res 1
m_hi3:      .res 1
; per fighter, filled from its character when the fight loads
f_char:     .res 2
f_idle:     .res 2
f_jump:     .res 2
f_crouch:   .res 2
f_block:    .res 2
f_cblock:   .res 2
f_specl:    .res 2
f_spech:    .res 2
f_cyc:      .res 2
f_icyc:     .res 2
f_walkl:    .res 2
f_walkh:    .res 2
f_jvl:      .res 2
f_jvh:      .res 2
f_air: .res 2
f_down: .res 2
f_getup: .res 2
f_wina: .res 2
f_winb: .res 2
f_infl: .res 2
f_infh: .res 2
f_cup:      .res 2

; per-fighter arrays, index X = 0 or 1
xl:     .res 2
xh:     .res 2
yl:     .res 2       ; height above floor, 8.8
yh:     .res 2
vyl:    .res 2
vyh:    .res 2
face:   .res 2       ; 0 right, 1 left
move:   .res 2       ; 0 free, 1 weak, 2 strong
stepi:  .res 2
timer:  .res 2
frame:  .res 2
hold:   .res 2
pad:    .res 2
prev:   .res 2
health: .res 2
stun:   .res 2
landed: .res 2       ; current attack already connected
hitnow: .res 2
walking:.res 2
guard:  .res 2       ; blockstun: 1 standing, 2 crouching
fly:    .res 2       ; a special move is carrying the fighter
down:   .res 2       ; knocked down: 1 in the air, 2 lying, 3 getting up
downt:  .res 2
knock:  .res 1       ; this hit knocks down
fptr:   .res 2       ; record of the current frame
late:   .res 2       ; the charge kick was pressed just after leaving the ground
lastd:  .res 2       ; direction on the previous frame
dir:    .res 2       ; numpad direction relative to facing
button: .res 2       ; button being held ($80 A, $40 B)
motion: .res 2       ; motion latched when that button was pressed
seqp:   .res 6       ; progress of qcf, qcb, dp (index fighter + 2*motion)
seqt:   .res 6
ready:  .res 12      ; motion completed recently (fighter + 2*(id-1))
chgb:   .res 2
keepb:  .res 2
mashn:  .res 2       ; presses of A in quick succession
masht:  .res 2
chgd:   .res 2
keepd:  .res 2
pon:    .res 2       ; projectile of each fighter
pxl:    .res 2
pxh:    .res 2
py:     .res 2
pmv:    .res 2       ; move that fired it
pface:  .res 2

.segment "RODATA"
.include "build/data.inc"
.segment "BSS"
beaten:     .res NUM_CHARS   ; who player 1 has beaten
altc:       .res 2       ; colours: 0 original, 1 the alternative (chosen with B)
chip:       .res 1       ; damage the attack being dealt does through a block
logo_t:     .res 1       ; frames the logo has been up
hud_msg:    .res 1       ; message on the fight's top line
hud_dirty:  .res 1
intro_t:    .res 1       ; frames left of the start of a round
intro_len:  .res 1       ; what it started at
paused:     .res 1
timeup:     .res 1
secs:       .res 2       ; tens and units left
sec_t:      .res 1
rwin:       .res 1       ; who took the round: 0, 1, or 2 for nobody
cont_n:     .res 1
cont_won:   .res 1       ; continue screen: Start was pressed
vs_who:     .res 2       ; VS screen: the two characters
arena:      .res 1       ; Versus: the stage picked
bonus:      .res 1       ; the bonus stage is on
car_hp:     .res 1
car_state:  .res 1       ; 0 whole .. 3 wrecked
lift:       .res 1       ; the floor under the player on the car: its height,
car_px:     .res 1       ; and where the player was before this frame's step
tile_phase: .res 1       ; tile breaking: 0 mashing, 1 the blow, 2 over
tile_t:     .res 1
tile_raw:   .res 1       ; the buttons really held last frame
bag_t:      .res 1       ; where the sandbag is in its swing,
bag_bulge:  .res 1       ; and how long it still shows the last hit
list_id:    .res 1       ; which list the menu shows, its chosen line,
list_row:   .res 1
free_bonus: .res 1       ; and whether a bonus stage was picked from it
picking:    .res 1       ; and whether it is being picked
heat:       .res 2       ; damage taken in quick succession
heat_t:     .res 2
dizzy:      .res 2       ; frames of dizziness left
throwing:   .res 1       ; the damage being dealt cannot be blocked
glow_at:    .res 1
m_regs:     .res 11      ; register stream: what the channels play
m_chseg:    .res 4       ; and each channel's block
m_chbank:   .res 4       ; which is in this bank
flash:      .res 1       ; frames left of the logo shining white

.segment "RODATA"
.segment "META"
.include "build/meta.inc"
.segment "RODATA"
.include "build/stages.inc"
.include "build/select.inc"
.include "build/title.inc"
.include "build/logo.inc"
.include "build/hud.inc"
.include "src/vs.inc"
.include "src/arena.inc"
.include "src/bonus.inc"
.segment "RODATA"
.include "src/sfx.inc"
.segment "MUSIC"
.include "build/music.inc"
.segment "CODE"
.include "src/player.inc"
.include "src/cpu.inc"
.include "src/far.inc"
.include "src/fight.inc"
.include "src/save.inc"
.include "src/menu.inc"
.include "src/modes.inc"
.segment "RODATA"
.segment "CODE"
.include "build/post.inc"
.include "build/end.inc"
card_left:  .byte 1, 17              ; result card columns (read with the load bank mapped)

sequences: .byte 2,3,6, 2,1,4, 6,2,3      ; qcf, qcb, dp
priority:  .byte 6,3,1,2,4,5              ; repeated presses first, then dp beats qcf
is_back:    .byte 0, 1,0,0, 1,0,0, 1,0,0  ; indexed by numpad direction
is_forward: .byte 0, 0,0,1, 0,0,1, 0,0,1

.proc game_init
  ldx #1
loop:
  lda #0
  sta xl,x
  sta yl,x
  sta yh,x
  sta vyl,x
  sta vyh,x
  sta move,x
  sta hold,x
  sta stun,x
  sta hitnow,x
  sta jvx,x
  sta guard,x
  sta fly,x
  sta late,x
  sta down,x
  txa
  sta face,x
  lda #HEALTH
  sta health,x
  lda f_idle,x
  sta frame,x
  dex
  bpl loop
  ldx #(pface+2-dir-1)
  lda #0
clear:
  sta dir,x
  dex
  bpl clear
  lda #80
  sta xh
  lda #176
  sta xh+1
  jmp cpu_reset
.endproc

.proc read_pads
  lda pad
  sta prev
  lda pad+1
  sta prev+1
; A sample playing on the DMC can spoil a read, so read until two agree.
  jsr strobe
again:
  lda pad
  pha
  lda pad+1
  pha
  jsr strobe
  pla
  tay
  pla
  cmp pad
  bne again
  cpy pad+1
  bne again
  ldy #0
  rts
strobe:
  lda #1
  sta $4016
  lda #0
  sta $4016
  ldy #8
loop:
  lda $4016
  and #3
  cmp #1
  rol pad
  lda $4017
  and #3
  cmp #1
  rol pad+1
  dey
  bne loop
  rts
.endproc

; X = fighter. Turn the pad into a direction and advance the motion matchers.
.pushseg
.segment "LOGO"
.proc read_motion_far
  lda dir,x
  sta lastd,x
  lda #5
  sta tmp
  lda pad,x
  and #BTN_RIGHT
  beq :+
  lda #1
  sta tmp+1
  jmp horizontal
: lda pad,x
  and #BTN_LEFT
  beq vertical
  lda #$FF
  sta tmp+1
horizontal:
  lda face,x
  beq :+
  lda #0
  sec
  sbc tmp+1
  sta tmp+1
: lda tmp
  clc
  adc tmp+1
  sta tmp
vertical:
  lda pad,x
  and #BTN_UP
  beq :+
  lda tmp
  clc
  adc #3
  sta tmp
: lda pad,x
  and #BTN_DOWN
  beq :+
  lda tmp
  sec
  sbc #3
  sta tmp
: lda tmp
  sta dir,x

  lda masht,x
  beq :+
  dec masht,x
  bne :+
  lda #0
  sta mashn,x
: lda prev,x
  eor #$FF
  and pad,x
  and #BTN_A
  beq aged
  lda #MASH_WINDOW
  sta masht,x
  lda mashn,x
  cmp #3
  bcs tapped
  inc mashn,x
  bne aged
tapped:              ; the fourth press and after
  lda #BUTTON_WINDOW
  sta ready+10,x
aged:
  txa                ; age completed motions
  tay
age:
  lda ready,y
  beq :+
  sec
  sbc #1
  sta ready,y
: iny
  iny
  cpy #12
  bcc age

  lda #0             ; tmp+1 = start of this motion in the sequence table
  sta tmp+1
  txa
  tay                ; Y = fighter + 2*motion
sequence:
  lda seqt,y
  beq expired
  sec
  sbc #1
  sta seqt,y
  bne advance
expired:
  lda #0
  sta seqp,y
advance:
  lda tmp+1          ; dragon punch: forward, anything downward, forward again
  cmp #6
  bne exact
  lda seqp,y
  beq exact
  cmp #2
  beq last_step
  lda dir,x
  cmp #2
  beq loose_match
  cmp #3
  beq loose_match
  bne exact
last_step:           ; down-forward or forward, newly pressed or released into
  lda dir,x
  cmp lastd,x
  beq exact
  cmp #3
  beq loose_match
  cmp #6
  bne exact
loose_match:
  jmp matched
exact:
  lda seqp,y
  clc
  adc tmp+1
  sty tmp+2
  tay
  lda sequences,y
  ldy tmp+2
  cmp dir,x
  bne differs
  cpy #4             ; matcher 2 (either fighter) finishes only through last_step
  bcc matched
  cpy #6
  bcs matched
  lda seqp,y
  cmp #2
  bne matched
differs:
  lda tmp+1          ; quarter circles (the first two) may skip the diagonal
  cmp #6
  bcs restart
  lda seqp,y
  cmp #1
  bne restart
  sty tmp+2
  ldy tmp+1
  iny
  iny
  lda sequences,y
  ldy tmp+2
  cmp dir,x
  bne restart
  lda #2
  sta seqp,y
  jmp matched
restart:
  sty tmp+2          ; not the next step: a new first step restarts
  ldy tmp+1
  lda sequences,y
  ldy tmp+2
  cmp dir,x
  bne next
  lda #0
  sta seqp,y
matched:
  lda seqp,y
  clc
  adc #1
  sta seqp,y
  cmp #3
  lda #WINDOW
  sta seqt,y
  bcc next
  lda #BUTTON_WINDOW
  sta ready,y        ; ids 1..3 share the index of their matcher
  lda #0
  sta seqp,y
next:
  iny
  iny
  lda tmp+1
  clc
  adc #3
  sta tmp+1
  cmp #9
  bcs sequences_done
  jmp sequence
sequences_done:

  ; charge back, then forward
  ldy dir,x
  lda is_back,y
  beq not_back
  lda chgb,x
  cmp #CHARGE
  bcs full_b
  inc chgb,x
  bne charge_down
full_b:
  lda #CHARGE_WINDOW
  sta keepb,x
  bne charge_down
not_back:
  lda #0
  sta chgb,x
  lda keepb,x
  beq charge_down
  dec keepb,x
  lda is_forward,y
  beq charge_down
  lda #BUTTON_WINDOW
  sta ready+6,x
  lda #0
  sta keepb,x
charge_down:
  lda dir,x
  cmp #4
  bcs not_down
  lda chgd,x
  cmp #CHARGE
  bcs full_d
  inc chgd,x
  rts
full_d:
  lda #CHARGE_WINDOW
  sta keepd,x
  rts
not_down:
  lda #0
  sta chgd,x
  lda keepd,x
  beq done
  dec keepd,x
  lda dir,x
  cmp #7
  bcc done
  lda #BUTTON_WINDOW
  sta ready+8,x
  lda #0
  sta keepd,x
done:
  rts
.endproc
.popseg

; returns A = 0 standing, 1 crouching, 2 airborne
.proc get_stance
  lda late,x
  beq :+
  lda #0
  rts
: lda yh,x
  ora yl,x
  beq grounded
  lda #2
  rts
grounded:
  lda dir,x
  cmp #4
  lda #0
  bcs :+
  lda #1
: rts
.endproc

; A = motion id, button,x set. Y = slot in "special"; Z clear if a move uses it.
.proc has_move
  sta tmp+3
  jsr get_stance
  asl a
  ldy button,x
  cpy #BTN_B
  bne :+
  clc
  adc #1
: sta tmp+2          ; stance*2 + button
  asl a
  asl a
  asl a
  sec
  sbc tmp+2          ; times 7 motions
  clc
  adc tmp+3
  asl a
  tay
  lda f_specl,x
  sta sptr
  lda f_spech,x
  sta sptr+1
  lda (sptr),y
  iny
  ora (sptr),y
  php
  dey
  plp
  rts
.endproc

; On a fresh press: latch the best completed motion for this button.
.proc latch_motion
  lda #0
  sta motion,x
  ldy #0
try:
  sty tmp+4
  lda priority,y
  sta tmp+5          ; motion id
  sec
  sbc #1
  asl a
  sta tmp+2
  txa
  ora tmp+2
  tay
  lda ready,y
  beq next
  lda tmp+5
  jsr has_move
  beq next
  lda tmp+5
  sta motion,x
  txa                ; consume every completed motion
  tay
  lda #0
: sta ready,y
  iny
  iny
  cpy #12
  bcc :-
  rts
next:
  ldy tmp+4
  iny
  cpy #6
  bcc try
  rts
.endproc

; X = fighter
.proc update
  cpx #1             ; the bonus stage's car is not a fighter
  bne :+
  lda bonus
  beq :+
  rts
:
  jsr cool_down
  jsr read_motion
  lda #0
  sta walking,x
  lda down,x
  beq :+
  jmp downed
: lda stun,x
  beq not_stunned
  dec stun,x
  jmp pose
not_stunned:
  lda #0
  sta guard,x
  lda dizzy,x
  beq clear_headed
  jmp reeling
clear_headed:
  lda move,x
  beq free
  jmp attacking
free:
  txa                ; face the opponent while on the ground
  eor #1
  tay
  lda yh,x
  bne buttons
  lda hold,x
  bne buttons
  lda xh,x
  cmp xh,y
  lda #0
  rol a
  sta face,x
buttons:
  jsr try_throw
  bcc :+
  jmp gravity
: lda hold,x
  bne counting
  lda prev,x
  eor #$FF
  and pad,x          ; newly pressed
  and #(BTN_A|BTN_B)
  beq movement
  bpl :+
  lda #BTN_A
: sta button,x
  lda #0
  sta late,x
  lda button,x
  cmp #BTN_B
  bne :+
  lda f_cup,x
  beq :+
  lda ready+8,x
  beq :+
  lda yh,x
  beq :+
  inc late,x
: jsr latch_motion
  lda motion,x
  bne counting
  jsr has_move       ; A = 0: is there a plain move for this button?
  beq movement
counting:
  lda pad,x
  and button,x
  beq released
  lda motion,x       ; the direction may still be on its way
  bne :+
  jsr latch_motion
: inc hold,x
  lda hold,x
  cmp #HOLD_TICKS
  bcc pending
  lda #1             ; strong
  bne choose
released:
  lda #0             ; weak
choose:
  sta tmp+4
  lda motion,x
  jsr has_move
  tya
  clc
  adc tmp+4
  tay
  lda (sptr),y
  bne start
  sta hold,x
  sta late,x
  jmp movement
start:
  jmp start_move
pending:
  lda motion,x
  beq movement
  jmp pose           ; stand still while a special is pending
movement:
  lda yh,x
  ora yl,x
  bne pose           ; no steering in the air
  sta vyl,x
  sta jvx,x
  lda pad,x
  and #BTN_UP
  beq grounded
  lda f_cup,x        ; give the button a moment after a down-up charge
  beq jump_now
  lda ready+8,x
  cmp #BUTTON_WINDOW-8
  bcs pose
jump_now:
  lda f_jvl,x
  sta vyl,x
  lda f_jvh,x
  sta vyh,x
  lda pad,x
  and #(BTN_LEFT|BTN_RIGHT)  ; right = 1, left = 2
  sta jvx,x
  jmp pose
grounded:
  lda dir,x
  cmp #4
  bne :+
  jsr threat
  bne pose           ; stand and guard
: lda pad,x
  and #BTN_DOWN
  bne pose           ; crouching
  lda pad,x
  and #BTN_RIGHT
  beq not_right
  jsr step_right
  inc walking,x
not_right:
  lda pad,x
  and #BTN_LEFT
  beq pose
  jsr step_left
  inc walking,x
pose:
  jsr stance_frame
  jmp gravity

start_move:
  sta move,x
  tay
  lda move_sfx-1,y
  jsr sfx_play
  lda move_voice-1,y ; some specials are shouted
  beq quiet_move
  jsr shout
quiet_move:
  lda #0
  sta hold,x
  sta landed,x
  sta stepi,x
  sta late,x
  jsr load_step
  jmp gravity

attacking:
  lda ready+10,x     ; tapping A turns the punch in progress into the special
  beq first_step
  lda #BTN_A
  sta button,x
  lda #6
  jsr has_move
  beq first_step
  lda (sptr),y
  cmp move,x
  beq first_step
  sta tmp
  iny
  lda (sptr),y
  cmp move,x
  beq first_step
  lda #0
  sta ready+10,x
  lda tmp
  jmp start_move
first_step:
  lda stepi,x        ; the first step of an attack can still become a special
  bne running
  jsr latch_motion
  lda motion,x
  beq running
  jsr has_move
  lda (sptr),y
  beq running
  cmp move,x
  beq running
  jmp start_move
running:
  dec timer,x
  bne gravity
  inc stepi,x
  inc stepi,x
  jsr load_step
  lda move,x
  beq pose
gravity:
  lda yh,x
  ora yl,x
  ora vyl,x
  ora vyh,x
  beq done
  lda fly,x
  beq drift
  jsr fly_forward
  ldy move,x
  lda stepi,x
  cmp fly_until-1,y
  bcs fall
  rts                ; hovering: height stays put
drift:
  lda jvx,x
  cmp #1
  bne :+
  jsr step_right
: lda jvx,x
  cmp #2
  bne :+
  jsr step_left
:
fall:
  clc
  lda yl,x
  adc vyl,x
  sta yl,x
  lda yh,x
  adc vyh,x
  sta yh,x
  sec
  lda vyl,x
  sbc #<GRAV
  sta vyl,x
  lda vyh,x
  sbc #>GRAV
  sta vyh,x
  lda yh,x
  cmp #200           ; wrapped below the floor
  bcc done
  lda #0
  sta yl,x
  sta yh,x
  sta vyl,x
  sta vyh,x
  sta jvx,x
  ldy move,x
  beq done
  lda fly,x
  beq :+
  lda #0             ; landing moves a flight on to its recovery step
  sta fly,x
  inc stepi,x
  inc stepi,x
  jmp load_step
: lda move_air-1,y
  beq done
  lda #0             ; landing ends a jump attack
  sta move,x
  lda f_idle,x
  sta frame,x
done:
  rts

reeling:             ; dizzy: sway where you stand; pressing things shakes it off
  dec dizzy,x
  lda prev,x
  eor #$FF
  and pad,x
  beq sway
  lda dizzy,x
  sec
  sbc #8
  bcs :+
  lda #0
: sta dizzy,x
sway:
  lda #0
  sta move,x
  sta hold,x
  lda ticks
  and #8
  beq :+
  lda f_getup,x
  bne set_sway
: lda f_idle,x
set_sway:
  sta frame,x
  jmp gravity

downed:
  lda #0
  sta guard,x
  lda down,x
  cmp #2
  beq lying
  cmp #3
  beq rising
  lda yh,x
  ora yl,x
  ora vyl,x
  ora vyh,x
  beq landed_back
  lda face,x         ; fly away from the way it faces
  beq backwards
  inc xh,x
  inc xh,x
  jmp gravity
backwards:
  dec xh,x
  dec xh,x
  jmp gravity
landed_back:
  lda #2
  sta down,x
  lda #40
  sta downt,x
lying:
  lda f_down,x
  sta frame,x
  dec downt,x
  bne stay
  lda health,x
  bne get_up
  inc downt,x        ; knocked out: stays there
stay:
  rts
get_up:
  lda #3
  sta down,x
  lda #18
  sta downt,x
rising:
  lda f_getup,x
  sta frame,x
  dec downt,x
  bne stay
  lda #0
  sta down,x
  lda f_idle,x
  sta frame,x
  rts
.endproc

.proc step_right
  clc
  lda xl,x
  adc f_walkl,x
  sta xl,x
  lda xh,x
  adc f_walkh,x
  sta xh,x
  rts
.endproc

.proc step_left
  sec
  lda xl,x
  sbc f_walkl,x
  sta xl,x
  lda xh,x
  sbc f_walkh,x
  sta xh,x
  rts
.endproc

; X = fighter. Z clear if the opponent is attacking or has a projectile out.
.proc threat
  txa
  eor #1
  tay
  lda move,y
  ora pon,y
  rts
.endproc

; the pose of a fighter that is not attacking
.proc stance_frame
  lda stun,x
  beq awake
  lda guard,x
  beq idle
  cmp #2
  beq low_guard
  bne high_guard
awake:
  jsr get_stance
  cmp #2
  bne :+
  lda f_jump,x
  jmp set
: cmp #1
  bne standing
  lda dir,x
  cmp #1             ; down and away
  bne :+
  jsr threat
  bne low_guard
: lda f_crouch,x
  jmp set
standing:
  lda dir,x
  cmp #4             ; away
  bne :+
  jsr threat
  bne high_guard
: lda walking,x
  beq breathe
  lda ticks
  lsr a
  lsr a
  lsr a
  and #3
  clc
  adc f_cyc,x
  tay
  lda dir,x
  cmp #4
  beq backward
  lda walk_forward,y
  jmp set
backward:
  lda walk_back,y
  jmp set
high_guard:
  lda f_block,x
  jmp set
low_guard:
  lda f_cblock,x
  jmp set
breathe:             ; 8 steps of 8 ticks; fighter 2 is half a cycle behind
  txa
  asl a
  asl a
  asl a
  asl a
  asl a
  adc ticks
  lsr a
  lsr a
  lsr a
  and #7
  clc
  adc f_icyc,x
  tay
  lda idle_cycle,y
  jmp set
idle:
  lda f_idle,x
set:
  sta frame,x
  rts
.endproc

.proc load_step
  ldy move,x
  lda move_lo-1,y
  sta ptr
  lda move_hi-1,y
  sta ptr+1
  ldy stepi,x
  lda (ptr),y
  cmp #$FF
  beq finished
  sta frame,x
  iny
  lda (ptr),y
  sta timer,x
  ldy move,x
  lda stepi,x
  cmp rehit0-1,y
  beq rearm
  cmp rehit1-1,y
  bne :+
rearm:
  lda #0
  sta landed,x
: lda stepi,x
  cmp fly_from-1,y
  bne :+
  jsr take_off
: lda stepi,x
  cmp #2             ; projectiles appear as the second step starts
  bne :+
  ldy move,x
  lda proj_has-1,y
  beq :+
  lda pon,x
  bne :+             ; one on screen per fighter
  jsr spawn
: rts
finished:
  lda #0
  sta move,x
  lda f_idle,x
  sta frame,x
  rts
.endproc

; X = fighter, Y = its move
.proc take_off
  lda #1
  sta fly,x
  lda fly_height-1,y
  beq :+
  sta yh,x
  lda #0
  sta yl,x
:
  lda fly_vyl-1,y
  sta vyl,x
  lda fly_vyh-1,y
  sta vyh,x
  rts
.endproc

; X = fighter, carried the way it faces
.proc fly_forward
  ldy move,x
  lda face,x
  bne left
  clc
  lda xl,x
  adc fly_vxl-1,y
  sta xl,x
  lda xh,x
  adc fly_vxh-1,y
  sta xh,x
  rts
left:
  sec
  lda xl,x
  sbc fly_vxl-1,y
  sta xl,x
  lda xh,x
  sbc fly_vxh-1,y
  sta xh,x
  rts
.endproc

.proc clamp_x
  lda xh,x
  cmp #XMIN
  bcs low_ok
  lda #XMIN
  sta xh,x
low_ok:
  cmp #XMAX+1
  lda xh,x
  cmp #XMAX+1
  bcc done
  lda #XMAX
  sta xh,x
done:
  rts
.endproc

; X = owner, Y = its move
.proc spawn
  sty pmv,x
  lda xh,x
  sta tmp
  lda face,x
  sta pface,x
  bne left
  lda proj_at_x-1,y
  jmp place
left:
  lda #0
  sec
  sbc proj_at_x-1,y
place:
  jsr add_clamped
  sta pxh,x
  lda yh,x
  clc
  adc proj_at_y-1,y
  sta py,x
  lda #0
  sta pxl,x
  lda #1
  sta pon,x
  rts
.endproc

; X = owner
.proc move_projectile
  lda pon,x
  beq done
  ldy pmv,x
  lda pface,x
  bne left
  clc
  lda pxl,x
  adc proj_spd_lo-1,y
  sta pxl,x
  lda pxh,x
  adc proj_spd_hi-1,y
  sta pxh,x
  bcs gone
  cmp #248
  bcs gone
  rts
left:
  sec
  lda pxl,x
  sbc proj_spd_lo-1,y
  sta pxl,x
  lda pxh,x
  sbc proj_spd_hi-1,y
  sta pxh,x
  bcc gone
  cmp #8
  bcc gone
done:
  rts
gone:
  lda #0
  sta pon,x
  rts
.endproc

; opposing projectiles cancel each other
.pushseg
.segment "LOGO"
.proc clash_far
  lda pon
  and pon+1
  beq done
  lda pxh
  sec
  sbc pxh+1
  bcs :+
  eor #$FF
  adc #1
: cmp #12
  bcs done
  lda py
  sec
  sbc py+1
  bcs :+
  eor #$FF
  adc #1
: cmp #8
  bcs done
  lda #0
  sta pon
  sta pon+1
done:
  rts
.endproc
.popseg

; X = owner. Test its projectile against the other fighter.
.proc projectile_hit
  lda pon,x
  beq done
  ldy pmv,x
  lda py,x
  clc
  adc proj_by-1,y    ; signed, projectiles fly above the floor
  sta tmp+1
  clc
  adc proj_bh-1,y
  sta tmp+2
  lda pxh,x
  sta tmp
  lda proj_bw-1,y
  sta tmp+4
  lda pface,x
  bne left
  lda proj_bx-1,y
  jmp span
left:
  lda #0
  sec
  sbc proj_bx-1,y
  sec
  sbc proj_bw-1,y
span:
  sta tmp+5
  txa
  pha
  eor #1
  tax
  jsr overlaps_hurt
  pla
  tax
  bcc done
  lda #0
  sta pon,x
  ldy pmv,x
  lda move_knock-1,y
  sta knock
  lda move_damage-1,y
  sta tmp
  lda move_chip-1,y
  sta chip
  lda pface,x
  sta tmp+1
  txa
  eor #1
  tay
  jsr damage
done:
  rts
.endproc

; keep grounded fighters from overlapping
.pushseg
.segment "LOGO"
.proc push_apart_far
  lda yh
  ora yh+1
  ora down
  ora down+1
  bne done
  ldx #0             ; X = left fighter, Y = right fighter
  ldy #1
  lda xh
  cmp xh+1
  bcc ordered
  ldx #1
  ldy #0
ordered:
  lda xh,y
  sec
  sbc xh,x
  cmp #BODY
  bcs done
  lda xh,x
  cmp #XMIN+1
  bcc right
  dec xh,x
right:
  lda xh,y
  cmp #XMAX
  bcs done
  clc
  adc #1             ; A still holds xh,y
  sta xh,y
done:
  rts
.endproc
.popseg

; tmp = fighter x + signed offset A, limited to 0..255
.proc add_clamped
  bmi negative
  clc
  adc tmp
  bcc done
  lda #255
  rts
negative:
  clc
  adc tmp
  bcs done
  lda #0
done:
  rts
.endproc

; X = defender. tmp = origin x, tmp+5 = signed left edge, tmp+4 = width,
; tmp+1..tmp+2 = vertical span. Carry set if it touches the hurt box.
; fptr = record of fighter X's frame (11 bytes each)
.proc frame_ptr
  lda #0
  sta fptr+1
  lda frame,x
  asl a
  rol fptr+1
  asl a
  rol fptr+1         ; frame * 4
  clc
  adc frame,x
  bcc :+
  inc fptr+1
: asl a
  rol fptr+1         ; * 10
  clc
  adc frame,x
  bcc :+
  inc fptr+1         ; * 11
: clc
  adc f_infl,x
  sta fptr
  lda fptr+1
  adc f_infh,x
  sta fptr+1
  rts
.endproc

.proc overlaps_hurt
  lda down,x         ; nobody can hit a fighter on the way down
  beq :+
  clc
  rts
:
  lda tmp+5
  clc
  adc tmp+4
  php
  lda tmp+5
  jsr add_clamped
  sta tmp+3          ; left edge
  plp
  lda tmp+5
  clc
  adc tmp+4
  jsr add_clamped
  sta tmp+4          ; right edge
  jsr frame_ptr
  ldy #1
  lda (fptr),y
  clc
  adc yh,x
  cmp tmp+2
  bcs miss
  ldy #3
  adc (fptr),y
  cmp tmp+1
  bcc miss
  lda xh,x
  sta tmp
  ldy #0
  lda (fptr),y       ; hurt boxes are mirrored around the fighter
  jsr add_clamped
  cmp tmp+4
  bcs miss
  ldy #0
  lda (fptr),y
  clc
  ldy #2
  adc (fptr),y
  jsr add_clamped
  cmp tmp+3
  bcc miss
  sec
  rts
miss:
  clc
  rts
.endproc

; X = attacker. Sets hitnow,x if its hit box touches the other hurt box.
.proc check_hit
  lda #0
  sta hitnow,x
  lda move,x
  beq no
  lda landed,x
  bne no
  jsr frame_ptr
  ldy #6
  lda (fptr),y
  beq no
  sta tmp+4
  ldy #5
  lda (fptr),y
  clc
  adc yh,x
  sta tmp+1
  ldy #7
  adc (fptr),y
  sta tmp+2
  lda xh,x
  sta tmp
  lda face,x
  bne left
  ldy #4
  lda (fptr),y
  jmp span
left:
  lda #0
  sec
  ldy #4
  sbc (fptr),y
  sec
  ldy #6
  sbc (fptr),y
span:
  sta tmp+5
  txa
  pha
  eor #1
  tax
  jsr overlaps_hurt
  pla
  tax
  bcc no
  inc hitnow,x
no:
  rts
.endproc

; Y = defender, tmp = damage, tmp+1 = 0 to push right, else left
.proc damage
  lda throwing
  bne hurt
  lda move,y
  ora yh,y
  ora yl,y
  bne hurt
  lda dizzy,y
  beq aware
  jmp hurt
aware:
  lda stun,y         ; a fighter already hit cannot start blocking
  beq :+
  lda guard,y
  beq hurt
: lda #1
  sta tmp+2
  lda dir,y
  cmp #4
  beq blocked
  inc tmp+2
  cmp #1
  bne hurt
blocked:
  jsr chip_damage
  lda tmp+2
  sta guard,y
  lda #10
  sta stun,y
  lda #0
  sta hold,y
  lda tmp+2
  cmp #2
  beq low
  lda f_block,y
  jmp :+
low:
  lda f_cblock,y
: sta frame,y
  jmp push
hurt:
  lda #SFX_HIT
  jsr sfx_play
  jsr heat_up
  lda #0
  sta guard,y
  lda health,y
  sec
  sbc tmp
  bcs store
  lda #0
store:
  sta health,y
  cmp #0             ; the last hit always knocks down
  beq fall
  lda knock
  beq standing
fall:
  lda #1
  sta down,y
  lda #0
  sta stun,y
  sta move,y
  sta hold,y
  sta jvx,y
  sta fly,y
  sta vyl,y
  lda #3
  sta vyh,y
  lda tmp+1          ; turn to the attacker
  eor #1
  sta face,y
  lda f_air,y
  sta frame,y
  rts
standing:
  lda #STUN
  sta stun,y
  lda #0
  sta move,y
  sta hold,y
  sta jvx,y
  cmp fly,y          ; A = 0
  beq :+
  sta fly,y          ; knocked out of a flight: drop from here
  sta vyl,y
  sta vyh,y
: lda f_idle,y
  sta frame,y
push:
  lda tmp+1
  bne push_left
  lda xh,y
  clc
  adc #6
  sta xh,y
  rts
push_left:
  lda xh,y
  sec
  sbc #6
  sta xh,y
  rts
.endproc

; X = attacker
.proc apply_hit
  lda hitnow,x
  beq done
  inc landed,x
  ldy move,x
  beq done           ; a trade: the other hit already stopped this move
  lda #0
  sta knock
  lda move_knock-1,y
  beq plain
  lda rehit1-1,y     ; a move that hits several times knocks down with the last
  cmp #$FF
  beq last
  lda stepi,x
  cmp rehit1-1,y
  bcc plain
last:
  inc knock
plain:
  lda move_damage-1,y
  sta tmp
  lda move_chip-1,y
  sta chip
  lda face,x
  sta tmp+1
  txa
  eor #1
  tay
  jsr damage
done:
  rts
.endproc

; X = owner. Two sprites, flipped when flying left.
.proc draw_projectile
  lda pon,x
  beq done
  lda #FLOOR-9
  sec
  sbc py,x
  sta tmp            ; y
  lda pxh,x
  sec
  sbc #8
  sta tmp+1          ; left x
  lda ticks          ; table index: fighter*4 + animation*2
  and #4
  lsr a
  sta tmp+2
  lda f_char,x
  asl a
  asl a
  clc
  adc tmp+2
  sta tmp+2
  lda shot_pal,x
  sta tmp+3
  lda pface,x
  beq :+
  lda tmp+3
  ora #$40
  sta tmp+3
: ldy oam_i
  lda tmp
  sta OAM,y
  sta OAM+4,y
  lda tmp+3
  sta OAM+2,y
  sta OAM+6,y
  lda tmp+1
  sta OAM+3,y
  clc
  adc #8
  sta OAM+7,y
  lda pface,x
  clc
  adc tmp+2
  tax                ; facing left: tiles swap places
  lda proj_tiles,x
  sta OAM+1,y
  txa
  eor #1
  tax
  lda proj_tiles,x
  sta OAM+5,y
  tya
  clc
  adc #8
  sta oam_i
done:
  rts
.endproc

; Fighters and projectiles live in screen coordinates: scrolling shifts them all.
.pushseg
.segment "LOGO"
.proc camera_far
  lda bonus          ; the bonus stage does not scroll
  beq :+
  rts
: lda xh
  ldy xh+1
  cmp xh+1
  bcc :+
  tay
  lda xh+1
: sta tmp            ; leftmost fighter
  sty tmp+1          ; rightmost
  lda xh
  clc
  adc xh+1
  ror a
  cmp #137
  bcc check_left
  sec
  sbc #136
  cmp #4
  bcc :+
  lda #3
: sta tmp+2          ; wanted pixels
  lda #CAM_MAX
  sec
  sbc cam
  jsr limit
  lda tmp
  sec
  sbc #XMIN
  bcs :+
  lda #0
: jsr limit
  lda tmp+2
  beq done
  clc
  adc cam
  sta cam
  lda #0
  sec
  sbc tmp+2
  jmp shift
check_left:
  cmp #120
  bcs done
  sta tmp+2
  lda #120
  sec
  sbc tmp+2
  cmp #4
  bcc :+
  lda #3
: sta tmp+2
  lda cam
  jsr limit
  lda #XMAX
  sec
  sbc tmp+1
  bcs :+
  lda #0
: jsr limit
  lda tmp+2
  beq done
  lda cam
  sec
  sbc tmp+2
  sta cam
  lda tmp+2
shift:               ; A = signed pixels to move everything by
  sta tmp+3
  ldx #1
each:
  lda xh,x
  clc
  adc tmp+3
  sta xh,x
  lda tmp+3
  bmi leftward
  clc
  adc pxh,x
  bcc keep
  bcs drop
leftward:
  clc
  adc pxh,x
  bcs keep
drop:
  ldy #0
  sty pon,x
keep:
  sta pxh,x
  dex
  bpl each
done:
  rts
limit:               ; tmp+2 = min(tmp+2, A)
  cmp tmp+2
  bcs :+
  sta tmp+2
: rts
.endproc
.popseg

; A = stage column. ExRAM must be writable.
.proc write_column
  cmp #STAGE_COLS
  bcc :+
  rts
: tay
  and #31
  tax
  lda stage_bank
  sta $5115
  lda (col_lop),y
  sta cptr
  lda (col_hip),y
  sta cptr+1
  ldy #0
.repeat 26, row
  lda (cptr),y
  sta $5C80+row*32,x
  iny
.endrepeat
  jsr map_play
  rts
.endproc

; at most one new column per frame, the camera moves 3 px at most
.proc scroll_columns
  lda cam
  lsr a
  lsr a
  lsr a
  cmp col_f
  beq done
  ldy #2
  sty $5104
  bcc leftward
  inc col_f
  lda col_f
  clc
  adc #32
  jsr write_column
  jmp restore
leftward:
  lda col_f
  dec col_f
  jsr write_column
restore:
  lda #1
  sta $5104
done:
  rts
.endproc

; X = fighter. Append its metasprite to OAM.
.proc draw
  cpx #1             ; the bonus stage's car is not a fighter
  bne :+
  lda bonus
  beq :+
  rts
:
  jsr frame_ptr
  ldy #8
  lda (fptr),y
  sta banks,x
  iny
  lda (fptr),y
  sta ptr
  iny
  lda (fptr),y
  sta ptr+1
  ldy f_char,x
  lda #BANK_META
  cpy #PRESIDENT
  bcc :+
  lda #BANK_META2
: sta $5115
  txa
  asl a
  asl a
  asl a
  asl a
  asl a
  asl a
  asl a              ; fighter 1 uses the second 2 KB slot: tile + 128
  sta tmp+5
  stx tmp+1          ; body palette
  txa
  clc
  adc #2
  sta tmp+4          ; bandana palette: 2 white, 3 yellow
  lda guard,x
  bne :+
  lda stun,x
  and #2
  beq :+
  lda #2
  sta tmp+1
: lda #FLOOR-1
  sec
  sbc yh,x
  sta tmp+2          ; base y
  lda xh,x
  sta tmp+3          ; base x
  lda face,x
  pha
  ldy #0
  lda (ptr),y
  sta tmp            ; sprite count
  iny
  pla
  sta cptr           ; scratch: facing
  ldx oam_i
loop:
  lda (ptr),y        ; dx
  iny
  pha
  lda cptr
  beq straight
  pla
  eor #$FF
  sec
  sbc #7             ; -dx - 8
  jmp place
straight:
  pla
place:
  cmp #$80
  bcs negative
  adc tmp+3
  bcs skip
  bcc visible
negative:
  clc
  adc tmp+3
  bcc skip
visible:
  sta OAM+3,x
  lda (ptr),y        ; dy
  iny
  clc
  adc tmp+2
  sta OAM,x
  lda (ptr),y        ; tile
  iny
  clc
  adc tmp+5
  sta OAM+1,x
  lda (ptr),y        ; layer
  iny
  cmp #0
  beq :+
  lda tmp+4
  bne attr
: lda tmp+1
attr:
  pha
  lda cptr
  beq :+
  pla
  ora #$40
  bne store
: pla
store:
  sta OAM+2,x
  inx
  inx
  inx
  inx
  jmp next
skip:
  iny
  iny
  iny
next:
  dec tmp
  bne loop
  stx oam_i
  jsr map_play
  rts
.endproc

.proc build_oam
  lda #0
  sta oam_i
  tax
  jsr draw_stars
  ldx #1
  jsr draw_stars
  ldx #0
  jsr draw_projectile
  ldx #1
  jsr draw_projectile
  lda ticks          ; alternate priority so overflow flickers, not vanishes
  and #1
  tax
  pha
  jsr draw
  pla
  eor #1
  tax
  jsr draw
  jsr bag_oam
  ldx oam_i
  lda #$FF
hide:
  sta OAM,x
  inx
  bne hide
  rts
.endproc

.proc tick
  inc ticks
  jsr read_pads
  lda picking
  beq :+
  jmp pick_tick
: jsr demo_gate
  bcc :+
  rts
: jsr pause_check
  bcc :+
  rts
: lda bonus
  cmp #2
  bne :+
  jmp tiles_tick
: jsr think          ; the computer's buttons
  jsr intro_step
  lda health
  beq over
  lda health+1
  beq over
  jsr clock
  lda timeup
  bne over
  jsr car_before
  ldx #0
  jsr update
  jsr clamp_x
  jsr car_after
  ldx #1
  jsr update
  jsr clamp_x
  jsr push_apart
  ldx #0
  jsr check_hit
  ldx #1
  jsr check_hit
  ldx #0
  jsr apply_hit
  jsr clamp_x
  ldx #1
  jsr apply_hit
  jsr clamp_x
  ldx #0
  jsr move_projectile
  ldx #1
  jsr move_projectile
  jsr clash
  ldx #0
  jsr projectile_hit
  jsr clamp_x
  ldx #1
  jsr projectile_hit
  jsr clamp_x
  ldx #0             ; projectile_hit moved the other fighter
  jsr clamp_x
  lda bonus
  beq :+
  jsr bonus_step
: jsr camera
  jmp build_oam
over:
  jmp round_over
.endproc

; a fighter is out: count the round, let both settle, then carry on
.proc round_over
  lda over_t
  bne waiting
  jsr judge_and_score
waiting:
  inc over_t
  lda over_t
  cmp #100
  bne :+
  lda rwin
  cmp #2
  bne :+
  lda bonus
  bne :+
  lda #MSG_DRAW
  jsr say
  lda #VOICE_DRAW
  jsr shout
:
  lda over_t
  cmp #200
  bcs finished
  lda #0             ; no more control
  sta pad
  sta pad+1
  sta prev
  sta prev+1
  jsr car_before
  ldx #0
  jsr update
  jsr clamp_x
  jsr car_after
  ldx #1
  jsr update
  jsr clamp_x
  lda over_t
  cmp #40
  bcc shown
  ldx rwin           ; the winner celebrates
  cpx #2
  beq shown
  lda move,x
  ora down,x
  ora yh,x
  ora yl,x
  bne :+
  lda f_wina,x
  sta frame,x
  lda over_t
  and #16
  beq :+
  lda f_winb,x
  sta frame,x
:
shown:
  jmp build_oam
finished:
  jsr demo_over
  bcc :+
  rts
:
  lda bonus
  beq :+
  jmp bonus_over
:
  lda wins
  cmp #WINS_NEEDED
  bcs match
  lda wins+1
  cmp #WINS_NEEDED
  bcs match
  jmp load_fight     ; next round
match:
  jmp load_post
.endproc

; A = card, X = player. 14x24 tiles whose numbers run on from the card's first.
.proc draw_card
  tay
  lda post_lo,y
  sta ptr
  lda post_hi,y
  sta ptr+1
  lda post_tile,y
  sta tmp            ; next tile number (low byte)
  lda card_left,x
  clc
  adc #$40           ; row 2
  sta tmp+1          ; low byte of the address in both memories
  lda #0
  sta tmp+2          ; high byte offset
  lda #24
  sta tmp+3
row:
  lda tmp+2
  clc
  adc #$20
  sta $2006
  lda tmp+1
  sta $2006
  sta cptr
  lda tmp+2
  clc
  adc #$5C
  sta cptr+1
  ldy #0
: lda (ptr),y
  sta (cptr),y
  lda tmp
  sta $2007
  inc tmp
  iny
  cpy #14
  bne :-
  lda ptr
  clc
  adc #14
  sta ptr
  bcc :+
  inc ptr+1
: lda tmp+1
  clc
  adc #32
  sta tmp+1
  bcc :+
  inc tmp+2
: dec tmp+3
  bne row
  rts
.endproc

.proc load_post
  jsr screen_off
  lda #CARD_CHR
  sta $5130
  jsr music_stop
  lda #0
  sta winner
  sta post_t
  lda wins
  cmp #WINS_NEEDED
  bcs :+
  inc winner
: lda #$3F
  sta $2006
  ldx #0
  stx $2006
: lda post_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr ppu_top
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  lda #31
  jsr blank_screen
  jsr map_load
  ldx #1
each:
  txa
  pha
  lda f_char,x
  asl a
  cpx winner
  beq :+
  ora #1             ; the losing card
: jsr draw_card
  pla
  tax
  dex
  bpl each
  jsr post_text
  jsr map_play
  lda #1
  sta $5104
  jsr oam_hide           ; no sprites
  lda #2
  sta mode
  lda versus         ; "you win" only means something against the computer
  ora winner
  bne :+
  lda #VOICE_WIN
  jsr shout
: jmp screen_on
.endproc

; wait a moment, then player 1 moves on
.proc post_tick
  inc ticks
  jsr read_pads
  lda post_t
  cmp #60
  bcs ready
  inc post_t
  rts
ready:
  jsr new_press
  and #(BTN_A|BTN_START)
  bne go
  rts
go:
  lda versus
  beq :+
  jmp load_select
: lda winner
  beq :+
  jmp load_continue  ; player 1 lost
:
  ldy f_char+1
  lda #1
  sta beaten,y
  ldx #10            ; a bonus stage after the third and the sixth
  ldy #0
: lda beaten,x
  beq :+
  iny
: dex
  bpl :--
  lda #1             ; the car after the third win, the tiles after the sixth
  cpy #3
  beq :+
  lda #2
  cpy #6
  beq :+
  lda #3             ; the sandbag after the ninth
  cpy #9
  bne ladder
: jmp load_bonus
.endproc

.proc ladder
  lda f_char         ; the next one, drawn from those not yet beaten
  jsr next_opponent
  bcc found
  jmp champion       ; the score table, then this fighter's ending
found:
  tay
  lda char_card,y
  sta cursor+1
  lda #0
  sta wins
  sta wins+1
  jmp load_vs
.endproc

; A = health, Y = PPU address low byte. Ten tiles of 10 points each.
.proc draw_bar
  sta tmp
  lda #$20
  sta $2006
  sty $2006
  ldy #10
loop:
  lda tmp
  beq empty
  sec
  sbc #10
  bcs keep
  lda #0
keep:
  sta tmp
  lda bar_full       ; yellow (solid tile of that colour)
  bne put
empty:
  lda #2             ; red
put:
  sta $2007
  dey
  bne loop
  rts
.endproc

.segment "RESET"
.proc reset
  sei
  cld
  ldx #$FF
  txs
  inx
  stx $2000
  stx $2001
  stx $4010
  lda #$40
  sta $4017
  lda #2
  sta $5100          ; PRG: 16 KB at $8000, then two of 8 KB
  lda #BANK_PLAY      ; written out: the shared routines are at $C000, not mapped yet
  sta $5115
  lda #$FE           ; the code at $C000 stays; $5117 is swapped for voices
  sta $5116
  lda #$FF
  sta $5117
  lda #2
  sta $5101          ; CHR: 2 KB banks
  stx $5130
  stx $5200          ; no split screen
  stx $5204
  lda #$44
  sta $5105          ; vertical mirroring
  bit $2002
: bit $2002
  bpl :-
  txa
: sta $00,x
  sta $0300,x
  inx
  bne :-
: bit $2002
  bpl :-
  jmp setup
.endproc

; ---- short sequences that were written out all over ----
.segment "CODE"
.proc ppu_top        ; the PPU address at the first name table. A = 0.
  lda #$20
  sta $2006
  lda #0
  sta $2006
  rts
.endproc
.proc ppu_pal        ; the PPU address at the palettes. A = X = 0.
  lda #$3F
  sta $2006
  lda #0
  sta $2006
  tax
  rts
.endproc
.proc oam_hide       ; no sprites. A = $FF, X = 0.
  lda #$FF
  ldx #0
: sta OAM,x
  inx
  bne :-
  rts
.endproc
.proc new_press      ; A = pad 1's new presses
  lda prev
  eor #$FF
  and pad
  rts
.endproc
.proc new_both       ; A = either pad's. Uses tmp.
  lda prev+1
  eor #$FF
  and pad+1
  sta tmp
  jsr new_press
  ora tmp
  rts
.endproc
.proc blank_screen   ; screen off, ExRAM open: blank names, every attribute = A. Uses X, Y.
  tay
  ldx #0
: lda #0
  sta $2007
  sta $2007
  sta $2007
  sta $2007
  tya
  sta $5C00,x
  sta $5D00,x
  sta $5E00,x
  sta $5F00,x
  inx
  bne :-
  rts
.endproc
.proc draw_picture   ; A, Y = a screen's 1 KB of names and then 1 KB of attributes,
  sta ptr            ; mapped. The screen is off, ExRAM open. Leaves ptr past both, Y = 0.
  sty ptr+1
.endproc             ; falls into draw_at
.proc draw_at        ; the same, ptr already set
  ldx #4
  ldy #0
names:
  lda (ptr),y
  sta $2007
  iny
  bne names
  inc ptr+1
  dex
  bne names
  lda #0
  sta tmp
  lda #$5C
  sta tmp+1
  ldx #4
attributes:
  lda (ptr),y
  sta (tmp),y
  iny
  bne attributes
  inc ptr+1
  inc tmp+1
  dex
  bne attributes
  rts
.endproc
.proc map_play
  lda #BANK_PLAY
  sta $5115
  rts
.endproc
.proc map_load
  lda #BANK_LOAD
  sta $5115
  rts
.endproc
.proc map_logo
  lda #BANK_LOGO
  sta $5115
  rts
.endproc
.proc map_music
  lda #BANK_MUSIC
  sta $5115
  rts
.endproc
.proc screen_off
  lda #0
  sta $2000          ; NMI off
  sta $2001
  sta $5204          ; scanline IRQ off
  bit $2002
  rts
.endproc

.proc screen_on
  bit $2002
: bit $2002
  bpl :-
  lda #$A0           ; NMI on, 8x16 sprites
  sta $2000
  rts
.endproc

; Screen end_at of an ending: 1 KB of names, 1 KB of extended attributes, the palette.
.proc load_ending
  jsr screen_off
  lda end_left       ; 0 for the warning at power on, which is silent
  beq quiet
  ldy f_char         ; the ending's tune carries on from page to page
  lda m_on
  beq start
  lda m_kind
  cmp ending_song,y
  beq tuned
start:
  jsr music_stop
  ldy f_char
  lda ending_song,y
  sta m_kind
  jsr music_start
  jmp tuned
quiet:
  jsr music_stop
tuned:
  ldx end_at
  lda end_window,x
  sta $5130
  lda end_bank,x
  sta $5115
  lda end_lo,x
  sta ptr
  lda end_hi,x
  sta ptr+1
  jsr oam_hide             ; no sprites
  jsr ppu_top
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  jsr draw_at
  jsr ppu_pal
colours:
  lda (ptr),y
  sta $2007
  iny
  cpy #16
  bne colours
  jsr map_play
  lda #1
  sta $5104
  lda #4
  sta mode
  lda #0
  sta post_t
  jmp screen_on
.endproc

; A or Start turns the page, after a moment so a held button does not skip it.
WARN_FRAMES = 240    ; the warning leaves by itself after 4 seconds
.proc end_tick
  jsr read_pads
  ldy #90            ; a page of an ending stays a moment; the warning goes at once
  lda end_left
  bne :+
  ldy #8
: sty tmp
  lda post_t
  cmp tmp
  bcs ready
  inc post_t
  rts
ready:
  lda end_left
  bne page
  inc post_t
  lda post_t
  cmp #WARN_FRAMES
  bcs warned
page:
  jsr new_press
  and #(BTN_A|BTN_START)
  beq done
  lda end_left
  beq warned
  dec end_left
  beq over
  inc end_at
  jmp load_ending
over:                ; the ending is over: back to the start screen
warned:
  lda #0             ; the title's tiles are in the first 256 KB again
  sta $5130
  jmp load_title
done:
  rts
.endproc

; The company logo: it rings twice, shining white with each ring.
RING_1 = 30
RING_2 = 46
LOGO_END = 170
.proc load_logo
  jsr screen_off
  lda #0
  sta $5130
  sta logo_t
  sta flash
  jsr oam_hide             ; no sprites
  jsr ppu_pal
: lda logo_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr ppu_top
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  jsr map_logo
  lda #<logo_data
  ldy #>logo_data
  jsr draw_picture
  jsr map_play
  lda #1
  sta $5104
  lda #5
  sta mode
  jmp screen_on
.endproc

.proc logo_tick
  jsr read_pads
  lda flash
  beq :+
  dec flash
: inc logo_t
  lda logo_t
  cmp #RING_1
  bne :+
  ldx #$54           ; E6
  ldy #$55
  jsr ring
: lda logo_t
  cmp #RING_2
  bne :+
  ldx #$38           ; B6, a fifth up
  ldy #$39
  jsr ring
: lda logo_t
  cmp #LOGO_END
  beq over
  cmp #RING_1        ; A or Start skips, once something has been seen
  bcc done
  jsr new_press
  and #(BTN_A|BTN_START)
  beq done
over:
  lda #WARN_SCREEN
  sta end_at
  lda #0             ; no screens of an ending: the title is next
  sta end_left
  jmp load_ending
done:
  rts
; A bell: both pulses with a fading envelope, very slightly apart so they shimmer.
; X, Y = their periods.
ring:
  lda #$85           ; half duty, envelope fading
  sta $4000
  lda #$45           ; quarter duty
  sta $4004
  stx $4002
  sty $4006
  lda #$08           ; long length counter, period high 0; restarts the envelope
  sta $4003
  sta $4007
  lda #8
  sta flash
  rts
.endproc

; In the blank: the logo's colours, all white while it shines.
.proc logo_colours
  jsr ppu_pal
next:
  lda logo_pal,x
  ldy flash
  beq put
  cmp #$0F           ; the black around it stays
  beq put
  lda #$30
put:
  sta $2007
  inx
  cpx #16
  bne next
  jsr ppu_top           ; leave the address off the palette
  rts
.endproc

; The title screen, shown at power on.
.proc load_title
  jsr screen_off
  jsr ppu_pal
: lda title_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr oam_hide             ; no sprites
  jsr ppu_top
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  jsr map_load
  lda #<title_nt
  ldy #>title_nt
  jsr draw_picture
  jsr map_play
  jsr title_extra
  lda #TITLE_SONG
  jsr play_song
  lda #1
  sta $5104
  lda #3
  sta mode
  jmp screen_on
.endproc

.proc title_tick
  inc ticks
  jsr read_pads
  jsr new_press
  beq quiet
  jsr title_move
  pha
  jsr cheat_key
  pla
  bcs done
  jsr title_hook
done:
  rts
quiet:               ; nothing new: count towards the attract loop
  jsr title_hook
  rts
.endproc

.proc load_select
  jsr screen_off
  lda #0
  sta $5130
  jsr ppu_pal
: lda select_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  ldx #0
: lda cursor_pal,x
  sta $2007
  inx
  cpx #16
  bne :-
  jsr ppu_top
  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  jsr map_load
  lda #<select_nt
  ldy #>select_nt
  jsr draw_picture
  jsr hide_bosses
  jsr new_run
  jsr grey_beaten
  jsr map_play
  lda #1
  sta $5104
  lda #0
  sta mode
  sta wins
  sta wins+1
  sta ready_p
  sta ready_p+1
  sta picked
  sta altc
  sta altc+1
  jsr select_oam
  lda #SELECT_SONG
  jsr play_song
  jmp screen_on
.endproc

.segment "RODATA"
; Y = the fighter blocking: a special still hurts a little, but never knocks out.
.proc chip_damage
  lda chip
  beq done
  lda health,y
  sec
  sbc chip
  beq last_point
  bcs store
last_point:
  lda #1
store:
  sta health,y
done:
  rts
.endproc

; X = player
.proc select_input
  lda prev,x
  eor #$FF
  and pad,x          ; newly pressed
  sta tmp
  lda ready_p,x
  beq choosing
  lda tmp
  and #BTN_B
  beq :+
  lda #0
  sta ready_p,x
: rts
choosing:
  lda cursor,x
  sta tmp+1
  lda tmp
  and #BTN_LEFT
  beq :+
  ldy cursor,x
  lda card_to_left,y
  sta cursor,x
: lda tmp
  and #BTN_RIGHT
  beq :+
  ldy cursor,x
  lda card_to_right,y
  sta cursor,x
: lda tmp
  and #BTN_UP
  beq :+
  ldy cursor,x
  lda card_to_up,y
  sta cursor,x
: lda tmp
  and #BTN_DOWN
  beq :+
  ldy cursor,x
  lda card_to_down,y
  sta cursor,x
: lda unlocked       ; the bosses' cards are out of reach until unlocked
  bne :+
  lda cursor,x
  cmp #8
  bcc :+
  lda tmp+1
  sta cursor,x
: lda cursor,x
  cmp tmp+1          ; did the cursor move?
  beq :+
  lda #SFX_MOVE
  jsr sfx_play
: lda tmp
  and #(BTN_A|BTN_B)
  beq done
  ldy cursor,x
  lda playable,y
  beq done
  txa                ; nobody fights their own double
  eor #1
  tay
  lda ready_p,y
  beq :+
  lda cursor,y
  cmp cursor,x
  beq done
: lda #0
  sta altc,x
  lda tmp
  and #BTN_B
  beq :+
  inc altc,x
: lda #1
  sta ready_p,x
  lda #SFX_PICK
  jsr sfx_play
done:
  rts
.endproc

.segment "CODE"
.proc select_tick
  inc ticks
  jsr read_pads
  ldx #0
  jsr select_input
  lda vs_mode
  bne two
  lda ready_p        ; one player: the opponent is drawn, not chosen
  bne alone
  sta picked         ; cancelled: draw again next time
  beq draw
alone:
  lda free_bonus     ; a bonus stage has no opponent to draw
  beq :+
  jmp load_bonus
: lda picked
  bne counting
  jsr draw_opponent  ; and a moment to see who it is
  jmp draw
counting:
  jsr new_press
  and #BTN_START
  bne one
  dec countdown
  bne draw
one:
  lda #0
  beq go
two:
  ldx #1
  jsr select_input
  jsr new_both           ; Select, on either pad: back to the title
  and #BTN_SELECT
  beq :+
  jmp load_title
: lda ready_p
  and ready_p+1
  beq waiting
  dec countdown
  bne draw
  lda #1
go:
  sta versus
  jmp to_match
waiting:
  lda #30
  sta countdown
draw:
  jmp select_oam
.endproc

; A = x, tmp+1 = y, tmp+2 = tile, tmp+3 = attributes, X = OAM offset
.proc put_sprite
  sta OAM+3,x
  lda tmp+1
  sta OAM,x
  lda tmp+2
  sta OAM+1,x
  lda tmp+3
  sta OAM+2,x
  inx
  inx
  inx
  inx
  rts
.endproc

; Cursors: corners blink until confirmed. Sharing a card, each player keeps one side.
.proc select_oam
  ldx #0
  ldy #0             ; player
player:
  cpy #1
  bne :+
  lda vs_mode
  ora picked
  beq hidden
: sty tmp+4
  lda cursor,y
  sta tmp+5
  lda ready_p,y
  bne shown
  lda ticks
  and #8
  beq label
shown:
  lda vs_mode        ; alone on the screen: the whole frame
  ora picked
  beq both
  lda cursor
  cmp cursor+1
  bne both
  cpy #1
  beq right_side
  jsr left_corners
  jmp label
both:
  jsr left_corners
right_side:
  jsr right_corners
label:
  ldy tmp+5
  lda card_y,y
  sec
  sbc #8
  sta tmp+1
  lda tmp+4          ; "1" or "2", then "P"
  asl a
  clc
  adc #7
  sta tmp+2
  lda tmp+4
  sta tmp+3
  lda card_x,y
  ldy tmp+4
  beq :+
  clc
  adc #42
: sta tmp
  jsr put_sprite
  lda #11
  sta tmp+2
  lda tmp
  clc
  adc #8
  jsr put_sprite
  ldy tmp+4
  iny
  cpy #2
  bcc player
hidden:
  lda #$FF
: sta OAM,x
  inx
  bne :-
  rts
left_corners:
  lda #0
  jsr corner_pair
  rts
right_corners:
  lda #1
  jsr corner_pair
  rts
corner_pair:         ; A = 0 left, 1 right
  sta tmp
  lda #5
  sta tmp+2
  ldy tmp+5
  lda tmp
  beq :+
  lda #$40           ; mirrored
: ora tmp+4          ; player palette
  sta tmp+3
  lda card_y,y
  sec
  sbc #3
  sta tmp+1
  jsr corner_x
  jsr put_sprite
  ldy tmp+5
  lda card_y,y
  clc
  adc #CARD_BOTTOM
  sta tmp+1
  lda tmp+3
  ora #$80           ; upside down
  sta tmp+3
  jsr corner_x
  jmp put_sprite
corner_x:
  ldy tmp+5
  lda tmp
  bne :+
  lda card_x,y
  sec
  sbc #2
  rts
: lda card_x,y
  clc
  adc #52
  rts
.endproc

; Sprite palettes 2 and 3 belong to players 1 and 2: headgear, or capoeira's trousers.
.proc accent_palettes
  ldx #1
each:
  ldy f_char,x
  lda proj_pal,y
  sta shot_pal,x
  lda f_char
  cmp #PRESIDENT
  bcs own
  cmp #CAPOEIRA
  beq own
  cmp #SPY
  beq own
  lda f_char+1
  cmp #PRESIDENT
  bcs own
  cmp #CAPOEIRA
  beq own
  cmp #SPY
  bne colours
own:                 ; the usual projectile palette may be green: use your own
  txa
  clc
  adc #2
  sta shot_pal,x
colours:
  lda f_char,x
  cmp #FIGHTER
  bne :+
  txa
  sta shot_pal,x
: lda #$3F
  sta $2006
  lda accent_at,x
  sta $2006
  lda f_char,x
  cmp #CAPOEIRA
  bne plain
  ldy altc,x
  lda dye_dark,y
  sta $2007
  lda #$17
  sta $2007
  lda dye_pants,y
  sta $2007
  jmp next
plain:
  txa
  eor #1
  tay
  lda dye_dark,x     ; colour 1 is only seen in projectiles
  cpy #0
  bne :+
  lda #$27           ; player 2
: pha
  lda f_char,y
  cmp #CAPOEIRA
  bne :+
  pla
  lda #$27           ; keep flames orange in this palette
  pha
: pla
  sta $2007
  ldy f_char,x
  lda accent2,y
  sta $2007
  cpy #PRESIDENT     ; the bosses keep their own hair and trim on both sides
  bcs own_trim
  lda altc,x
  bne second
own_trim:
  lda accent,y
  jmp :+
second:
  lda #$28
: sta $2007
next:
  dex
  bmi :+
  jmp each
: rts
.endproc

.proc load_fight
  jsr screen_off
  lda #0
  sta $5130
  jsr ppu_pal
  lda bonus
  bne picked
  lda versus         ; in Versus the players picked the arena
  beq home
  lda demo
  bne home
picked:
  lda arena
  jmp there
home:
  ldy cursor+1       ; else the fight is at the opponent's home
  lda card_char,y    ; stages are in the order of the characters
there:
  sta stage
  tay
  lda stage_lol,y
  sta col_lop
  lda stage_loh,y
  sta col_lop+1
  lda stage_hil,y
  sta col_hip
  lda stage_hih,y
  sta col_hip+1
  lda stage_banks,y
  sta stage_bank
  lda stage_bars,y
  sta bar_full
  lda stage_split,y
  sta split_on
.repeat 3, i
  lda .ident(.sprintf("art_col%d", i)),y
  sta art_col+i
  lda .ident(.sprintf("hud_col%d", i)),y
  sta hud_col+i
.endrepeat
  lda stage_song,y
  sta m_kind
  tya
  asl a
  asl a
  asl a
  asl a
  tay
: lda stage_pals,y   ; background colours come with the stage
  sta $2007
  iny
  inx
  cpx #16
  bne :-
  ldx #0
: lda sprite_pal,x
  sta $2007
  inx
  cpx #16
  bne :-

  ldx #1             ; characters chosen on the selection screen
chosen:
  ldy cursor,x
  lda card_char,y
  sta f_char,x
  tay
.repeat 21, i
  lda c_idle+i*NUM_CHARS,y
  sta f_idle+i*2,x
.endrepeat
  dex
  bpl chosen
  ldx #1             ; body colours: sprite palettes 0 and 1
colours:
  lda #$3F
  sta $2006
  lda body_at,x
  sta $2006
  lda f_char,x
  asl a
  clc
  adc altc,x
  sta tmp
  asl a
  clc
  adc tmp            ; (character*2 + colour choice) * 3
  tay
.repeat 3, i
  lda body_pal+i,y
  sta $2007
.endrepeat
  dex
  bpl colours
  jsr accent_palettes
  jsr ppu_top           ; both nametables
  sta ptr
  ldy stage
  lda stage_nth,y    ; page aligned: STAGES starts with 2 KB maps
  sta ptr+1
  lda stage_bank
  sta $5115
  ldx #8
  ldy #0
: lda (ptr),y
  sta $2007
  iny
  bne :-
  inc ptr+1
  dex
  bne :-
  jsr map_play

  lda #2             ; ExRAM as plain RAM while filling it
  sta $5104
  lda #$80           ; HUD rows: bank 0, palette 2
  ldx #127
: sta $5C00,x
  dex
  bpl :-
  lda #CAM_MAX/2
  sta cam
  sta shown_x
  lsr a
  lsr a
  lsr a
  sta col_f
  sta tmp+1
  inc tmp+1          ; the window starts one column right of col_f
  lda #32
  sta tmp
: lda tmp+1
  jsr write_column
  inc tmp+1
  dec tmp
  bne :-
  lda #1             ; extended attribute mode
  jsr round_start
  lda #1             ; extended attribute mode
  sta $5104
  sta mode
  lda #0
  sta over_t
  jsr game_init
  jsr build_oam
  lda picking
  ora bonus
  beq :+
  jsr map_logo
  jsr screen_extra
  jsr map_play
:
  lda m_on           ; the music carries on between rounds
  bne :+
  jsr map_music
  jsr music_start    ; a register stream maps its own bank
  jsr map_play
:
  jmp screen_on
.endproc

.proc setup
  jsr save_load
  lda #EFFECTS_BANK  ; in slot 2
  sta $5125
  jsr sfx_init
  jsr load_logo      ; company logo, then the warning, then the title
  cli
forever:
  lda frame_done
  beq forever
  lda mode
  beq menu
  cmp #1
  beq fight
  cmp #3
  beq title
  cmp #4
  beq ending
  cmp #5
  beq logo
  cmp #6
  beq again
  cmp #MODE_VS
  beq facing
  cmp #MODE_OPTIONS
  bcc result
  jsr menu_tick
  jmp ran
result:
  jsr post_tick
  jmp ran
menu:
  jsr select_tick
  jmp ran
title:
  jsr title_tick
  jmp ran
ending:
  jsr end_tick
  jmp ran
logo:
  jsr logo_tick
  jmp ran
again:
  jsr continue_tick
  jmp ran
facing:
  jsr vs_tick
  jmp ran
fight:
  jsr tick
ran:
  lda paused         ; only ever set during a fight
  bne silent
  jsr sfx_update
  jsr map_music
  jsr music_update
  jsr map_play
silent:
  lda #0
  sta frame_done
  jmp forever
.endproc

.proc nmi
  pha
  txa
  pha
  tya
  pha
  lda frame_done     ; logic still running: keep last frame's picture
  beq :+
  jmp show
:
  sta $2003
  lda #2
  sta $4014
  lda mode
  cmp #1
  bne not_fight
  jmp :+
not_fight:
  cmp #6
  bne not_again
  jsr continue_blank
  jmp still
not_again:
  cmp #5
  bne not_logo
  jsr logo_colours
  jmp still
not_logo:
  cmp #3             ; the title's arrow
  beq menu
  cmp #MODE_OPTIONS
  bcc still
menu:
  jsr vq_flush
still:
  inc frame_done
  jmp show
: lda banks
  sta $5121
  lda banks+1
  sta $5123
  lda tmp
  pha
  lda health
  ldy #$43
  jsr draw_bar
  lda health+1
  ldy #$53
  jsr draw_bar
  pla
  sta tmp
  lda #$20           ; round marks: tiles 4 empty, 5 won
  sta $2006
  lda #$41           ; at the screen's edges: column 0 is hidden
  sta $2006
  lda wins
  cmp #1
  lda #4
  adc #0
  sta $2007
  lda wins
  cmp #2
  lda #4
  adc #0
  sta $2007
  lda #$20
  sta $2006
  lda #$5D
  sta $2006
  lda wins+1
  cmp #2
  lda #4
  adc #0
  sta $2007
  lda wins+1
  cmp #1
  lda #4
  adc #0
  sta $2007
  jsr hud_write
  jsr glow_write
  jsr scroll_columns
  lda cam
  sta shown_x
  inc frame_done
show:
  lda #$A0
  sta $2000
  lda mode
  cmp #1
  beq :+
  lda #0
  sta $2005
  sta $2005
  lda #$1E
  sta $2001
  jmp done
: lda split_on       ; give the bars their colours back
  beq :+
  bit $2002
  lda #$3F
  sta $2006
  lda #$09
  sta $2006
  lda hud_col
  sta $2007
  lda hud_col+1
  sta $2007
  lda hud_col+2
  sta $2007
  lda #0
  sta $2006
  sta $2006
: lda #0             ; the HUD does not scroll
  sta $2005
  sta $2005
  lda #$18           ; left 8 pixels hidden: they cover the column being swapped
  sta $2001
  lda #26
  sta $5203
  lda #$80
  sta $5204
done:
  pla
  tay
  pla
  tax
  pla
  rti
.endproc

SPLIT_WAIT = 5       ; the colour writes must fall in that gap: Mesen and the console show them
SPLIT_REST = 35
SPLIT_LINE = 29
; scanline 26, inside the black band: scroll the stage
.proc irq
  pha
  lda $5204
  lda split_on
  bne recolour
  lda shown_x
  sta $2005
  lda #0
  sta $2005
  pla
  rti

; Palette memory can only be written with rendering off. All of this happens over black lines:
; the colours are written between two of them, then the picture restarts at line SPLIT_LINE.
recolour:
  txa
  pha
  tya
  pha
  ldx #SPLIT_WAIT    ; to the gap at the end of the line
: dex
  bne :-
  stx $2001
  stx $5204          ; rendering restarts the MMC5 line count: no second interrupt
  bit $2002
  lda #$3F
  sta $2006
  ldx art_col+1
  ldy art_col+2
  lda #$09
  sta $2006
  lda art_col
  sta $2007
  stx $2007
  sty $2007
  lda #0
  sta $2006          ; off the palette at once, or its colour would show
  sta $2006
  ldx #SPLIT_REST
: dex
  bne :-
  sta $2006          ; full scroll: line SPLIT_LINE, column shown_x
  lda #SPLIT_LINE
  sta $2005
  lda shown_x
  sta $2005
  lsr a
  lsr a
  lsr a
  ora #(SPLIT_LINE & $F8) << 2
  sta $2006
  lda #$18
  sta $2001
  pla
  tay
  pla
  tax
  pla
  rti
.endproc

.segment "RODATA"
.segment "LOADDATA"
.include "build/select_grey.inc"
select_nt:  .incbin "build/select_nt.bin"
select_ex:  .incbin "build/select_ex.bin"
title_nt:   .incbin "build/title_nt.bin"
title_ex:   .incbin "build/title_ex.bin"
post_ex:    .incbin "build/post_ex.bin"
.segment "RODATA"
playable:   .byte 1,1,1,1, 1,1,1,1, 1,1,1       ; cards that have a fighter
card_char:  .byte 0,7,5,2, 1,6,3,4, 8,9,10
body_at:    .byte $11,$15          ; $3F11, $3F15: sprite palettes 0 and 1
body_pal:                                 ; per character: player 1, player 2
  .byte $0F,$1A,$37, $0F,$12,$37
  .byte $07,$27,$30, $01,$27,$30         ; gaucho: brown or navy, skin, white
  .byte $01,$27,$30, $0A,$27,$30         ; cosplayer: navy or green, skin, white
  .byte $0F,$17,$30, $01,$17,$30         ; capoeira: skin, white shirt
  .byte $0F,$27,$37, $01,$27,$31         ; indigena: skin, straw or blue
  .byte $0F,$27,$12, $0F,$27,$1A         ; trucker: skin, denim or green
  .byte $0F,$27,$25, $0F,$27,$21         ; spy: skin, pink or light blue
  .byte $0F,$27,$02, $0F,$27,$06         ; fighter: skin, navy or maroon
  .byte $0F,$27,$02, $0F,$27,$06         ; President: black outline, skin, navy or red suit
  .byte $0F,$27,$00, $0F,$27,$0C         ; Billionaire: dark grey or dark teal
  .byte $0F,$27,$0C, $0F,$27,$08         ; Puton: dark uniform or olive
proj_pal:   .byte 3, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3
accent:     .byte $30, $30, $16, $1A, $16, $16, $25, $17, $28, $07, $28
; second colour of each fighter's extra layer: white, the President's red tie, a blue pistol
accent2:    .byte $30, $30, $30, $30, $30, $30, $30, $30, $16, $21, $30
accent_at:  .byte $19, $1D
dye_dark:   .byte $0F, $01
dye_pants:  .byte $1A, $12
cursor_pal:
  .byte $0F,$16,$28,$30, $0F,$12,$21,$30, $0F,$0F,$30,$30, $0F,$0F,$30,$30
char_card:  .byte 0, 4, 3, 6, 7, 2, 5, 1, 8, 9, 10            ; selection card of each character
sprite_pal:
  .byte $0F,$0F,$1A,$37, $0F,$0F,$12,$37, $0F,$0F,$30,$30, $0F,$27,$30,$28

.segment "VECTORS"
  .word nmi, reset, irq
