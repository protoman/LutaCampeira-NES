; The bonus stage: break the fusca before the time runs out. It is stage 11 (tools/bonus.py).
; The car is fighter 2, never drawn or moved, with a hurt box as wide as itself: hits,
; projectiles, the health bar and the clock are the fight's own.

BONUS_STAGE = 11     ; bonus is 1; 2 is the tile breaking stage, after it
TILES_X = 84         ; where the breaker stands
BAG_X = 152          ; the sandbag (tools/bonus.py draws it there, from sprite bank
BAG_BANK = 208       ; 208 on)
BAG_GOOD = 20        ; what a hit takes off it as it swings in, of 100,
BAG_POOR = 3         ; and at any other time
TILES_POWER = 4      ; what a press adds to the power, which drains by 1 in 8 frames
CAR_X = 128          ; its middle, on the screen (the camera stays put)
CAR_LEFT = 50        ; how near a fighter on the ground can come, from each side
CAR_RIGHT = 206

.segment "RODATA"
bag_box: .byte <-16, 24, 32, 72,  0,0,0,0,  0,0,0
car_box:             ; a frame record: hurt box only
  .byte <-72, 0, 144, 104,  0,0,0,0,  0,0,0

.segment "CODE"
.proc load_bonus     ; A = 1 the car, 2 the tiles
  sta bonus
  clc
  adc #BONUS_STAGE-1
  sta arena
  lda #0
  sta wins
  sta wins+1
  jmp load_fight
.endproc

.proc bonus_step     ; every frame of the fight, after the hits
  jsr map_logo
  lda bonus
  cmp #3
  bne car
  jsr bag_frame
  jmp map_play
car:
  jsr bonus_frame
  jsr map_play
  rts
.endproc

; The car is a floor the height of its outline. While the player is updated, yh counts from
; that floor (lift), so standing, attacking and jumping work up there as on the ground; the
; rest of the time it is the height above the ground, as everywhere else.
.segment "CODE"
.proc car_before     ; before the player's update
  lda bonus
  cmp #1
  bne done
  jsr map_logo
  lda xh
  sta car_px
  lda yh             ; below the floor wraps, which the update takes as landing
  sec
  sbc lift
  sta yh
  jmp map_play
done:
  rts
.endproc
.proc car_after      ; after it
  lda bonus
  cmp #1
  bne done
  jsr map_logo
  jsr car_stand
  jmp map_play
done:
  rts
.endproc

.segment "CODE"
.proc bag_oam        ; from build_oam
  lda bonus
  cmp #3
  bne done
  jsr map_logo
  jsr bag_draw
  jmp map_play
done:
  rts
.endproc
.proc tiles_tick     ; the whole frame of the tile breaking stage
  lda tile_phase
  bne :+
  jsr clock          ; five seconds to build up power
: jsr map_logo
  jsr tiles_step     ; chooses the player's buttons
  jsr map_play
  lda tile_phase
  cmp #2
  bne :+
  jmp bonus_over
: ldx #0
  jsr update
  jsr clamp_x
  jmp build_oam
.endproc

.segment "LOGO"
; The right-hand bar is the power: A and B fill it. Then comes one strong punch.
.proc tiles_setup
  lda #0
  sta health+1
  sta tile_phase
  sta tile_t
  sta tile_raw
  sta car_state
  sta frame+1
  sta intro_len      ; no "round one" from the narrator
  sta intro_t
  sta secs
  lda #5
  sta secs+1
  lda #TILES_X
  sta xh
  lda #128           ; to look at
  sta xh+1
  lda #MSG_MASH
  sta hud_msg
  lda #1
  sta hud_dirty
  rts
.endproc

.proc tiles_step
  ldy pad            ; the buttons really held
  lda tile_phase
  bne blow
  lda tile_raw
  eor #$FF
  and pad
  and #BTN_A|BTN_B
  sty tile_raw
  beq idle
  lda health+1
  clc
  adc #TILES_POWER
  cmp #HEALTH
  bcc :+
  lda #HEALTH
: sta health+1
idle:
  lda #0
  sta pad
  inc tile_t
  lda tile_t
  and #7
  bne :+
  lda health+1
  beq :+
  dec health+1
: lda timeup
  bne strike
  lda health+1
  cmp #HEALTH
  bcc done
strike:
  lda #1
  sta tile_phase
  lda #0
  sta tile_t
done:
  rts
blow:
  inc tile_t
  lda #0
  sta pad
  lda tile_t
  cmp #14            ; holding it makes it the strong punch
  bcs :+
  lda #BTN_A
  sta pad
: lda tile_t
  cmp #150
  bne :+
  lda #2
  sta tile_phase
  rts
: cmp #24
  bne done
  ldx #0             ; how far it broke
  lda health+1
  cmp #25
  bcc :+
  inx
  cmp #50
  bcc :+
  inx
  cmp #90
  bcc :+
  inx
: stx car_state
  lda health+1       ; scored as a fight is: 10 points a point of power,
  jsr add_tens       ; (keeps X)
  cpx #3
  bne :+
  lda #100           ; 1000 for breaking them all
  jsr add_tens
  lda secs+1         ; and 100 for each second left over
  asl a
  asl a
  clc
  adc secs+1
  asl a
  jsr add_tens
: lda tiles_lo,x
  sta ptr
  lda tiles_hi,x
  sta ptr+1
  lda #<($5C00+20*32+22)
  sta cptr
  lda #>($5C00+20*32+22)
  sta cptr+1
  ldx #6
row:
: bit $5204          ; ExRAM only takes writes while the picture is being drawn
  bvc :-
  ldy #9
: lda (ptr),y
  sta (cptr),y
  dey
  bpl :-
  lda ptr
  clc
  adc #10
  sta ptr
  bcc :+
  inc ptr+1
: lda cptr
  clc
  adc #32
  sta cptr
  bcc :+
  inc cptr+1
: dex
  bne row
  rts
tiles_lo: .lobytes tiles_ex, tiles_ex+60, tiles_ex+120, tiles_ex+180
tiles_hi: .hibytes tiles_ex, tiles_ex+60, tiles_ex+120, tiles_ex+180
tiles_ex: .incbin "build/tiles_states.bin"
.endproc

.segment "LOGO"
; The sandbag is fighter 2, like the car, but it swings and is drawn with sprites. Swinging in,
; a hit counts; the bar is what is left of it.
.proc bag_setup      ; the screen is off
  lda #<bag_box
  sta f_infl+1
  lda #>bag_box
  sta f_infh+1
  lda #TILES_X
  sta xh
  lda #BAG_X
  sta xh+1
  lda #HEALTH
  sta car_hp
  lda #0
  sta car_state      ; the frame it shows
  sta bag_t
  sta bag_bulge
  sta frame+1
  sta intro_len
  sta intro_t
  sta secs+1
  lda #2             ; twenty seconds
  sta secs
  lda #MSG_TIME_HITS
  sta hud_msg
  lda #1
  sta hud_dirty
  lda #$3F           ; sprite palettes 1 and 3, the opponent's: leather, chain and sand
  sta $2006
  lda #$15
  sta $2006
  lda #$0F
  sta $2007
  lda #$06
  sta $2007
  lda #$17
  sta $2007
  lda #$3F
  sta $2006
  lda #$1D
  sta $2006
  lda #$0F
  sta $2007
  lda #$10
  sta $2007
  lda #$37
  sta $2007
  rts
.endproc

.proc bag_frame      ; every frame, after the hits
  lda bag_t          ; 128 frames a swing: straight, away, straight, in
  clc
  adc #1
  and #127
  sta bag_t
  lda car_hp
  cmp health+1
  beq swing
  lda #BAG_POOR
  ldx #6
  ldy car_state
  cpy #1             ; it was coming in
  bne :+
  lda #BAG_GOOD
  ldx #20
  ldy #32            ; knocked away
  sty bag_t
: stx bag_bulge
  sta tmp
  lda car_hp
  sec
  sbc tmp
  beq gone
  bcs :+
gone:
  lda #0
  sta bag_bulge
: sta car_hp
  sta health+1
swing:
  lda #BAG_X         ; it does not move, block or get dizzy
  sta xh+1
  lda #0
  sta yh+1
  sta yl+1
  sta vyh+1
  sta vyl+1
  sta frame+1
  sta down+1
  sta stun+1
  sta move+1
  sta hold+1
  sta fly+1
  sta jvx+1
  sta guard+1
  sta heat+1
  sta dizzy+1
  ldx #4             ; torn
  lda car_hp
  beq show
  ldx #3             ; bulging from a hit
  lda bag_bulge
  beq :+
  dec bag_bulge
  jmp show
: lda bag_t
  lsr a
  lsr a
  lsr a
  lsr a
  lsr a
  tay
  ldx bag_frames,y
show:
  stx car_state
  rts
bag_frames: .byte 0, 2, 0, 1
.endproc

.proc bag_draw       ; after the fighters in OAM
  lda car_state
  lsr a              ; two frames to a 2 KB bank, in the opponent's slot
  clc
  adc #BAG_BANK
  sta banks+1
  lda car_state
  asl a
  tax
  lda bag_data,x
  clc
  adc #<bag_data
  sta ptr
  lda bag_data+1,x
  adc #>bag_data
  sta ptr+1
  ldy #0
  lda (ptr),y
  sta tmp
  iny
  ldx oam_i
loop:
  lda (ptr),y
  sta OAM+3,x
  iny
  lda (ptr),y
  sta OAM,x
  iny
  lda (ptr),y
  sta OAM+1,x
  iny
  lda (ptr),y
  sta OAM+2,x
  iny
  inx
  inx
  inx
  inx
  beq full
  dec tmp
  bne loop
full:
  stx oam_i
  rts
bag_data: .incbin "build/bag_oam.bin"
.endproc

; its height every 8 pixels from CAR_LEFT: bumper, bonnet, windscreen, roof, tail
car_roof: .byte 18,22,31,35,38,40,44,52,56,56,56,55,53,50,43,36,28,20,18,18

.proc car_floor      ; A = x -> A = the car's height there, 0 beside it
  sec
  sbc #CAR_LEFT
  cmp #CAR_RIGHT-CAR_LEFT
  bcs beside
  lsr a
  lsr a
  lsr a
  tay
  lda car_roof,y
  rts
beside:
  lda #0
  rts
.endproc

.proc car_stand
  lda yh
  sta tmp+1          ; height above the old floor
  clc
  adc lift
  sta yh             ; and above the ground
  lda xh
  jsr car_floor
  sta tmp
  lda tmp+1
  ora vyh
  ora vyl
  bne airborne
  lda lift           ; standing or walking
  bne on_car
  lda tmp
  beq done
  lda car_px         ; walked into its side
  sta xh
done:
  rts
on_car:
  lda tmp
  sta lift
  beq done           ; walked off the end: yh is still up there, so it falls
  sta yh             ; follow the outline
  rts
airborne:
  lda yh
  cmp tmp
  bcs take           ; above it
  lda vyh            ; just under it on the way down: land on it
  bpl side
  lda tmp
  sec
  sbc yh
  cmp #13
  bcs side
take:
  lda tmp
  sta lift
  rts
side:                ; against its side: go no further
  lda car_px
  sta xh
  jsr car_floor
  cmp yh
  bcc :+
  lda yh
: sta lift
  rts
.endproc

.segment "LOGO"
.proc screen_extra   ; load_fight, screen off: the stage select's or the bonus's touches
  lda bonus
  bne :+
  jmp arena_show
: cmp #2
  bne :+
  jmp tiles_setup
: cmp #3
  bne :+
  jmp bag_setup
: lda #<car_box
  sta f_infl+1
  lda #>car_box
  sta f_infh+1
  lda #40
  sta xh
  lda #CAR_X
  sta xh+1
  lda #HEALTH
  sta car_hp
  lda #0
  sta car_state
  sta frame+1
  sta intro_len      ; no "round one" from the narrator
  sta lift
  sta secs+1
  lda #3             ; thirty seconds
  sta secs
  lda #MSG_BONUS
  sta hud_msg
  lda #1
  sta hud_dirty
  rts
.endproc

.proc bonus_frame
  lda car_hp         ; a hit takes half from a car
  sec
  sbc health+1
  beq whole
  clc
  adc #1
  lsr a
  sta tmp
  lda car_hp
  sec
  sbc tmp
  sta car_hp
  sta health+1
whole:
  lda #CAR_X         ; it does not move, fall, block or get dizzy
  sta xh+1
  lda #0
  sta yh+1
  sta yl+1
  sta vyh+1
  sta vyl+1
  sta frame+1
  sta down+1
  sta stun+1
  sta move+1
  sta hold+1
  sta fly+1
  sta jvx+1
  sta guard+1
  sta heat+1
  sta dizzy+1

  ldx #0             ; its state: one for every quarter of its health
  lda car_hp
  cmp #76
  bcs found
  inx
  cmp #51
  bcs found
  inx
  cmp #26
  bcs found
  inx
found:
  cpx car_state
  beq done
  stx car_state
  lda car_lo,x
  sta ptr
  lda car_hi,x
  sta ptr+1
  lda #<($5C00+18*32+16)   ; columns 16-31 of its rows
  sta cptr
  lda #>($5C00+18*32+16)
  sta cptr+1
  lda #<($5C00+18*32-16)   ; and 0-3, reached with the same index
  sta fptr
  lda #>($5C00+18*32-16)
  sta fptr+1
  ldx #8
row:
: bit $5204          ; ExRAM only takes writes while the picture is being drawn
  bvc :-
  ldy #0
: lda (ptr),y
  sta (cptr),y
  iny
  cpy #16
  bne :-
: lda (ptr),y
  sta (fptr),y
  iny
  cpy #20
  bne :-
  lda ptr
  clc
  adc #20
  sta ptr
  bcc :+
  inc ptr+1
: lda cptr
  clc
  adc #32
  sta cptr
  bcc :+
  inc cptr+1
: lda fptr
  clc
  adc #32
  sta fptr
  bcc :+
  inc fptr+1
: dex
  bne row
done:
  rts
car_lo: .lobytes car_ex, car_ex+160, car_ex+320, car_ex+480
car_hi: .hibytes car_ex, car_ex+160, car_ex+320, car_ex+480
car_ex: .incbin "build/bonus_car.bin"
.endproc
.segment "CODE"
