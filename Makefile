ROM = build/fighter.nes
$(shell mkdir -p build)
all: $(ROM)
art/poses/00.png: art/poses_001.png art/poses_002.png art/poses_003.png tools/cut_poses.py
	python3 tools/cut_poses.py
art/poses/190.png art/poses/290.png art/poses/345.png &: art/sprites/extra_taekwon.png art/sprites/extra_rodrigo.png art/sprites/extra_cosplayer.png tools/cut_extra.py art/poses/00.png art/poses/200.png art/poses/300.png
	python3 tools/cut_extra.py
art/poses/200.png: art/gaucho_sprites.png art/gaucho_sprites_002.png tools/cut_gaucho.py art/poses/00.png
	python3 tools/cut_gaucho.py
art/poses/300.png: art/sprites/cosplayer.png art/sprites/cosplayer_002.png tools/cut_cosplayer.py art/poses/00.png
	python3 tools/cut_cosplayer.py
art/poses/400.png: art/sprites/capoeira.png art/sprites/capoeira_002.png tools/cut_fighter.py
	python3 tools/cut_fighter.py capoeira
art/poses/500.png: art/sprites/indigena.png art/sprites/indigena_002.png tools/cut_fighter.py
	python3 tools/cut_fighter.py indigena
art/poses/600.png: art/sprites/trucker.png art/sprites/trucker_002.png tools/cut_fighter.py
	python3 tools/cut_fighter.py trucker
art/poses/700.png: art/sprites/spy.png art/sprites/spy_002.png tools/cut_fighter.py
	python3 tools/cut_fighter.py spy
build/data.inc build/meta.inc build/sprites.bin &: data/fighters/president.json data/fighters/billionaire.json data/fighters/puton.json art/poses/900.png art/poses/1000.png art/poses/1100.png data/fighters/fighter.json art/poses/800.png art/poses/190.png art/poses/290.png art/poses/345.png data/fighters/trucker.json data/fighters/spy.json art/poses/600.png art/poses/700.png data/fighters/kwon.json data/fighters/gaucho.json data/fighters/cosplayer.json data/fighters/capoeira.json data/fighters/indigena.json art/poses/200.png art/poses/300.png art/poses/400.png art/poses/500.png tools/build_assets.py tools/voicelist.py tools/check.py art/poses/00.png
	python3 tools/check.py
	python3 tools/build_assets.py
art/poses/900.png art/poses/1000.png art/poses/1100.png &: art/sprites/president.png art/sprites/billionaire.png art/sprites/puton.png $(wildcard art/prompts/attach/poses_*_002.png) tools/cut_boss.py tools/cut_fighter.py
	python3 tools/cut_boss.py
art/backgrounds/clean/president.png art/backgrounds/clean/billionaire.png art/backgrounds/clean/puton.png &: art/backgrounds/president.png art/backgrounds/billionaire.png art/backgrounds/puton.png tools/clean_stages.py
	python3 tools/clean_stages.py
STAGES = korea gaucho cosplayer capoeira indigena trucker spy fighter president billionaire puton
STAGE_OUT = build/stages.inc $(foreach s,$(STAGES),build/stage_$s_chr.bin build/stage_$s_nt.bin build/stage_$s_ex.bin)
$(STAGE_OUT) &: art/backgrounds/clean/president.png art/backgrounds/clean/billionaire.png art/backgrounds/clean/puton.png art/concept_korean_fighter.png art/gaucho.png $(wildcard art/backgrounds/*.webp) $(wildcard art/redraw/*.png art/redraw/*.json) tools/stage.py tools/bonus.py art/prompts/bonus/fusca.png art/prompts/bonus/background.png
	python3 tools/stage.py
build/select.inc build/select_grey.inc build/select_chr.bin build/select_nt.bin build/select_ex.bin &: art/player_select.png art/portraits/gaucho.png art/backgrounds/villains.png tools/select.py
	python3 tools/select.py
build/title.inc build/title_chr.bin build/title_nt.bin build/title_ex.bin &: art/start_screen.webp tools/title.py tools/boldfont.py
	python3 tools/title.py
$(ROM): build/title.inc build/title_chr.bin build/title_nt.bin build/title_ex.bin
$(ROM): build/select.inc build/select_chr.bin build/select_nt.bin build/select_ex.bin
build/music.inc: tools/midi_music.py tools/ftm_music.py tools/songs.py $(wildcard art/music/meu_boi_barroso.mid) $(wildcard art/music/other/*/*.regs.gz art/music/ending/*/*.regs.gz) art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_02-doom.ftm art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_07-jazz.ftm art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_07-simple.ftm art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_11-soft_then_loud.ftm art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_19-upbeat.ftm art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_23-chill.ftm
	python3 tools/midi_music.py
$(ROM): build/music.inc src/player.inc src/cpu.inc
$(ROM): src/bonus.inc src/modes.inc src/far.inc
build/stages.inc: art/prompts/bonus/tiles.png art/prompts/bonus/japanese_temple_bg.png
build/tiles_chr.bin build/tiles_title.bin build/tiles_states.bin: build/stages.inc ;
$(ROM): build/tiles_chr.bin build/tiles_title.bin build/tiles_states.bin
build/stages.inc: art/prompts/bonus/sandbag.png art/prompts/bonus/boxing_ring_bg.png
build/bag_chr.bin build/bag_oam.bin: build/stages.inc ;
$(ROM): build/bag_chr.bin build/bag_oam.bin
$(ROM): build/bonus_chr.bin build/bonus_car.bin
build/bonus_chr.bin build/bonus_car.bin: build/stages.inc ;
art/poses/800.png: art/sprites/fighter.png tools/cut_fighter.py
	python3 tools/cut_fighter.py fighter
build/end.inc: data/endings.json tools/endings.py tools/boldfont.py $(shell sed -n 's/.*"art": "\(.*\)".*/\1/p' data/endings.json)
	python3 tools/endings.py
build/post.inc build/post_grey.inc build/post_chr.bin build/post_ex.bin &: art/post_fight.png art/sprites/win_loose_poses.png art/wine_loose_trucker_spy.png tools/post_fight.py art/bosses_win_loose_cards.png
	python3 tools/post_fight.py
$(ROM): build/post.inc build/post_grey.inc build/post_chr.bin build/post_ex.bin build/end.inc
build/over.inc: art/player_select.png art/portraits/gaucho.png art/backgrounds/villains.png tools/gameover.py tools/boldfont.py tools/hudfont.py
	python3 tools/gameover.py
$(ROM): build/over.inc

build/vs.inc build/vs_chr.bin &: art/player_select.png art/portraits/gaucho.png art/backgrounds/villains.png tools/vs.py tools/gameover.py tools/boldfont.py tools/hudfont.py build/hud.inc build/data.inc
	python3 tools/vs.py

$(ROM): build/vs.inc build/vs_chr.bin src/vs.inc
build/logo.inc build/logo_chr.bin build/logo_data.bin &: art/upperland_logo.png tools/logo.py
	python3 tools/logo.py
$(ROM): build/logo.inc build/logo_chr.bin build/logo_data.bin
build/hud.inc build/arena.inc build/hud_chr.bin &: tools/hudfont.py tools/boldfont.py
	python3 tools/hudfont.py
$(ROM): build/hud.inc build/arena.inc build/hud_chr.bin src/fight.inc src/save.inc src/arena.inc
build/voice.inc: $(wildcard art/sfx/*.wav) tools/voice.py tools/voicelist.py
	python3 tools/voice.py
$(ROM): build/voice.inc tools/voice.py
$(ROM): build/meta.inc src/main.s src/sfx.inc src/mmc5.cfg build/data.inc build/sprites.bin $(STAGE_OUT)
	ca65 -g -I . -o build/main.o src/main.s
	ld65 -C src/mmc5.cfg -Ln build/labels.txt -o $@ build/main.o
	python3 tools/voice.py --rom $@ || { rm -f $@; false; }
run: $(ROM)
	QT_QPA_PLATFORM=xcb fceux $(ROM)
$(ROM): build/menu.inc src/menu.inc src/save.inc
build/menu.inc: tools/menu.py tools/hudfont.py build/post.inc
	python3 tools/menu.py

clean:
	rm -rf build/*
