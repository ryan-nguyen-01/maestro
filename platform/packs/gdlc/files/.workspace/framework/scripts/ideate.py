#!/usr/bin/env python3
"""Draw original game concept seeds from combinable decks (verb x twist x world x feeling x constraint).

The cards are SEEDS for /ideate, not finished ideas: the game-director and game-designer advisors
develop, research, and score them (skill: game-ideation). Every deck entry is generic design language —
no existing game, character, or franchise names — so the output starts original by construction.

Usage:
  python3 .workspace/framework/scripts/ideate.py                          # 5 cards, random seed
  python3 .workspace/framework/scripts/ideate.py --count 10 --seed 42     # reproducible
  python3 .workspace/framework/scripts/ideate.py --verb swap --world "tide pool"
  python3 .workspace/framework/scripts/ideate.py --session short --format md --out docs/game-design/concepts/seeds.md
  python3 .workspace/framework/scripts/ideate.py --list                   # show the decks
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import date
from pathlib import Path

VERBS = [
    "aim", "bounce", "build", "carry", "chain", "charge", "climb", "collect", "combine", "cut", "dash",
    "deflect", "dig", "draw", "echo", "fold", "follow", "grow", "guide", "hide", "hook", "juggle", "launch",
    "light", "link", "merge", "mirror", "orbit", "paint", "plant", "pull", "push", "rewind", "ring", "roll",
    "rotate", "sing", "sort", "split", "stack", "steer", "stitch", "swap", "swing", "tilt", "trace", "trade",
    "tune", "weave", "whistle",
]
TWISTS = [
    "every action also moves the level",
    "you control two things with one input",
    "the camera is part of the puzzle",
    "the rules change every 30 seconds",
    "you can only see what you just touched",
    "time only moves when you move",
    "your past runs become obstacles or allies",
    "failure leaves something useful behind",
    "the score is also your health",
    "music beats are the only safe moments",
    "the enemy learns from how you played last round",
    "gravity points toward the last thing you hit",
    "you play the level backwards from the ending",
    "every upgrade has a visible cost on the world",
    "silence is a resource",
    "the map is drawn by your movement",
    "two players share one body",
    "you are the obstacle in someone else's game",
    "objects remember being touched",
    "colour decides physics",
    "the UI is a physical object in the world",
    "you can pause, but the world keeps a tally",
    "the smallest thing on screen is the boss",
    "you win by making things calmer, not by destroying",
    "every room is the same room, changed",
]
WORLDS = [
    "tide pool", "night market", "paper city", "orbital greenhouse", "clockwork orchard", "frozen lighthouse",
    "dream laundromat", "volcanic tea farm", "sunken library", "cloud harbour", "mushroom subway",
    "desert radio station", "glass desert", "moth carnival", "rain forest rooftop", "abandoned observatory",
    "inside a music box", "post office at the end of the world", "snow globe village", "beehive metropolis",
    "kitchen of a giant", "pixel museum after hours", "bioluminescent cave", "migrating island",
    "loom of the weather", "sleepy dragon's hoard (you are the coin)", "magnetic junkyard", "bonsai planet",
]
FEELINGS = [
    "cosy calm", "frantic joy", "clever 'aha'", "rising dread", "playful mischief", "flow trance",
    "bittersweet nostalgia", "proud mastery", "curious wonder", "tense bluff", "chaotic laughter",
    "quiet tenderness", "heroic momentum", "satisfying order from chaos",
]
CONSTRAINTS = [
    "one button only", "no text anywhere", "a single screen", "3-colour palette", "under 2-minute runs",
    "playable with one hand on a phone", "no enemies", "everything is a circle", "sound-first design",
    "every level fits in 16x16 tiles", "turn-based, but each turn is 3 seconds", "no fail state",
    "local co-op on one keyboard", "the whole game is one long level", "procedurally generated daily seed",
]
STRUCTURES = [
    "short roguelite runs with unlocks", "handcrafted puzzle levels with a twist per world",
    "endless score attack with daily seeds", "cosy sandbox with gentle goals", "boss-rush arenas",
    "story in vignettes between levels", "incremental/idle layers over an active core",
    "physics toy with challenge cards", "rhythm-driven stages", "async multiplayer ghosts",
]
MOTION_SEEDS = [
    "everything squashes on landing, then springs back with overshoot",
    "UI folds in like paper, staggered corner by corner",
    "hits freeze for 3 frames, then particles burst along the hit normal",
    "objects ripple like liquid when touched",
    "transitions wipe with the player's last movement direction",
    "rewards orbit the player before snapping into the HUD",
    "idle things breathe on a slow sine; danger breathes faster",
    "menus tilt with a parallax spring toward the cursor",
    "text types on with per-letter bounce",
    "the camera leans into the player's intent (look-ahead) and kicks on impact",
]
SESSIONS = {"short": "2-5 min", "medium": "10-20 min", "long": "30+ min"}


def card(rng: random.Random, args: argparse.Namespace) -> dict:
    verb = args.verb or rng.choice(VERBS)
    return {
        "verb": verb,
        "twist": rng.choice(TWISTS),
        "world": args.world or rng.choice(WORLDS),
        "feeling": args.feeling or rng.choice(FEELINGS),
        "constraint": rng.choice(CONSTRAINTS),
        "structure": rng.choice(STRUCTURES),
        "motion": rng.choice(MOTION_SEEDS),
        "session": SESSIONS[args.session] if args.session else rng.choice(list(SESSIONS.values())),
    }


def render_md(cards: list[dict], seed: int) -> str:
    out = [f"# Concept seeds — {date.today().isoformat()} (seed {seed})", "",
           "Seeds to develop in /ideate: write a hook, the 30-second loop, the great moment, the nearest 3 games",
           "(for distance), the look & motion seed, scope tier, and biggest risk. Reject freely.", ""]
    for i, c in enumerate(cards, 1):
        out += [
            f"## {i}. {c['verb'].capitalize()} in a {c['world']}",
            "",
            f"- **Core verb:** {c['verb']} — **twist:** {c['twist']}",
            f"- **Feeling:** {c['feeling']} · **Session:** {c['session']} · **Structure:** {c['structure']}",
            f"- **Constraint (creative pressure):** {c['constraint']}",
            f"- **Motion seed:** {c['motion']}",
            "- Hook: _…_ · 30-second loop: _…_ · Great moment: _…_ · Nearest games: _…_",
            "",
        ]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=5)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--verb")
    ap.add_argument("--world")
    ap.add_argument("--feeling")
    ap.add_argument("--session", choices=sorted(SESSIONS))
    ap.add_argument("--format", choices=["text", "md"], default="text")
    ap.add_argument("--out", help="write markdown to this path")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    if args.list:
        for name, deck in (("verbs", VERBS), ("twists", TWISTS), ("worlds", WORLDS), ("feelings", FEELINGS),
                           ("constraints", CONSTRAINTS), ("structures", STRUCTURES), ("motion", MOTION_SEEDS)):
            print(f"{name} ({len(deck)}): " + " | ".join(deck))
        return 0
    seed = args.seed if args.seed is not None else random.SystemRandom().randrange(1, 10**6)
    rng = random.Random(seed)
    cards = [card(rng, args) for _ in range(max(1, args.count))]
    md = render_md(cards, seed)
    if args.out:
        path = Path(args.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(md + "\n", encoding="utf-8")
        print(f"wrote {path} ({len(cards)} seeds, seed {seed})")
    if args.format == "md" and not args.out:
        print(md)
    elif not args.out:
        print(f"seed {seed}")
        for i, c in enumerate(cards, 1):
            print(f"{i}. {c['verb'].upper()} in a {c['world']} — {c['twist']}; feel: {c['feeling']}; "
                  f"{c['constraint']}; {c['structure']}; motion: {c['motion']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
