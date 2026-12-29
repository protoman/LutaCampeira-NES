"""The voice clips in art/sfx/, in the order the game numbers them (from 1)."""

# the round calls come first: "ROUND n" uses voice n, "FIGHT!" the fourth
ROUNDS = ["round_one", "round_two", "final_round", "fight"]

# (fighter id, the move's name without _weak/_strong) -> clip
SPECIALS = {
    ("gaucho", "bolas"): "boleadeira-toss",
    ("gaucho", "spurs"): "spur-storm",
    ("cosplayer", "orb"): "heart-flare",
    ("cosplayer", "rise"): "ribbon-raiser",
    ("cosplayer", "dash"): "schoolyears-rush",
    ("spy", "fan"): "silk-fan",
    ("spy", "leap"): "grapnel-leap",
    ("spy", "flurry"): "needle-flurry",
    ("capoeira", "shot"): "axe-trovao",
    ("capoeira", "rise"): "giro-macaco",
    ("capoeira", "dash"): "gingada",
    ("indigena", "shot"): "flecha-espiritual",
    ("indigena", "rise"): "salto-da-onca",
    ("indigena", "dash"): "disparo-tribal",
    ("fighter", "shot"): "arremesso-de-latinha",
    ("fighter", "rise"): "bone-pra-cima",
    ("fighter", "dash"): "ataque-do-beco",
    ("puton", "ram"): "soviet-ram",
    ("puton", "stomp"): "imperial-stomp",
    ("puton", "flip"): "annexation-kick",
}
# how a round ended, in the order of their messages (MSG_KO, MSG_TIME, MSG_DRAW)
CALLS = ["ko", "time-up", "draw"]
# the fighters' names, in the order of the characters (cut from art/sfx/character_names.wav)
NAMES = ["names/" + n for n in ("taekwon", "rodrigo", "hina", "xango", "potira", "buddy", "huang",
                                "mane", "sleepy-d", "mosca", "puton")]
# the ends of a match
JINGLES = ["continue", "you-loose", "you-win", "game-over"]
CLIPS = ROUNDS + list(SPECIALS.values()) + CALLS + NAMES + JINGLES


def voice_of(fighter, move):
    """The voice a move shouts, or 0."""
    clip = SPECIALS.get((fighter, move.split("_")[0]))
    return CLIPS.index(clip) + 1 if clip else 0
