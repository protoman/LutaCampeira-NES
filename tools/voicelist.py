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
}
# how a round ended, in the order of their messages (MSG_KO, MSG_TIME, MSG_DRAW)
CALLS = ["ko", "time-up", "draw"]
CLIPS = ROUNDS + list(SPECIALS.values()) + CALLS


def voice_of(fighter, move):
    """The voice a move shouts, or 0."""
    clip = SPECIALS.get((fighter, move.split("_")[0]))
    return CLIPS.index(clip) + 1 if clip else 0
