ROM = build/fighter.nes
$(shell mkdir -p build)
STAGE ?= korea
all: $(ROM)
build/stage.name: FORCE
	@echo $(STAGE) | cmp -s - $@ || echo $(STAGE) > $@
FORCE:
art/poses/00.png: art/poses_001.png art/poses_002.png art/poses_003.png tools/cut_poses.py
	python3 tools/cut_poses.py
art/poses/200.png: art/gaucho_sprites.png art/gaucho_sprites_002.png tools/cut_gaucho.py art/poses/00.png
	python3 tools/cut_gaucho.py
build/data.inc build/sprites.bin &: data/fighters/kwon.json data/fighters/gaucho.json art/poses/200.png tools/build_assets.py tools/check.py art/poses/00.png
	python3 tools/check.py
	python3 tools/build_assets.py
build/stage.inc build/stage_chr.bin build/stage_nt.bin build/stage_ex.bin &: art/concept_korean_fighter.png art/gaucho.png tools/stage.py build/stage.name
	python3 tools/stage.py $(STAGE)
build/select.inc build/select_chr.bin build/select_nt.bin build/select_ex.bin &: art/player_select.png tools/select.py
	python3 tools/select.py
$(ROM): build/select.inc build/select_chr.bin build/select_nt.bin build/select_ex.bin
build/music.inc: tools/midi_music.py tools/ftm_music.py $(wildcard art/music/milonga-para-as-missoes.mid) art/music/Free_NES_Music_Pack/Famitracker\ Files/nes_07-simple.ftm build/stage.name
	python3 tools/midi_music.py $(STAGE)
$(ROM): build/music.inc src/player.inc
build/post.inc build/post_chr.bin build/post_ex.bin &: art/post_fight.png tools/post_fight.py
	python3 tools/post_fight.py
$(ROM): build/post.inc build/post_chr.bin build/post_ex.bin
$(ROM): src/main.s src/sfx.inc src/mmc5.cfg build/data.inc build/sprites.bin build/stage.inc build/stage_chr.bin build/stage_nt.bin build/stage_ex.bin
	ca65 -g -I . -o build/main.o src/main.s
	ld65 -C src/mmc5.cfg -Ln build/labels.txt -o $@ build/main.o
run: $(ROM)
	QT_QPA_PLATFORM=xcb fceux $(ROM)
clean:
	rm -rf build/*
