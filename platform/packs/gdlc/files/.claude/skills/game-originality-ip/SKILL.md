---
name: game-originality-ip
description: Keep games original and legally clean — idea vs expression, what is safe to share (genres, mechanics) vs what is not (names, characters, art, music, levels, trade dress), naming and trademark checks, asset licenses, AI-generated content disclosure. Use at the CONCEPT GATE, when naming, when adding any third-party or AI asset, or when a request references an existing game.
category: game
---

# Originality & IP (GS-01, GS-09)

Not legal advice — a studio practice that keeps work original and flags when a lawyer is needed.

## Shared language vs someone else's expression

```text
SHARED (fine to use)                       NOT OURS (never recreate, even renamed)
genres: platformer, roguelike, deckbuilder  a specific game's name, logo, title screen
mechanics: double jump, deckbuilding,       its characters, creatures, their designs and names
  match-3, tower defence, rollback netcode  its story, lore, dialogue, quests
conventions: HUD health bar, XP, combos     its levels/maps and their layouts
generic settings: space, fantasy, cities    its art, sprites, music, sound effects, fonts
                                            its distinctive look-and-feel ("trade dress")
```

When a user asks for "game X but ..." → challenge (R-028) and offer the same *kind of fun* in an
original package: extract the genre grammar and the fantasy, then design a new verb twist, world,
characters, look, and sound.

## Originality check at the CONCEPT GATE

```text
1. List the 3 nearest existing games honestly.
2. For each: what we share (must be genre/mechanic/convention only) and what is ours.
3. If removing the borrowed parts leaves nothing distinctive → back to /ideate.
4. Search the working title + character names: app stores, Steam, itch.io, a trademark database
   (USPTO TESS/WIPO Global Brand) — note results in the pitch. Avoid names confusingly close to a
   known game.
```

## Assets and licenses

```text
Allowed by default: original, procedural (our generators), CC0-1.0, CC-BY-4.0 (with attribution),
OFL-1.1 fonts, MIT code, purchased-commercial with the license file kept.
Not allowed: "free" assets without a stated license, ripped game assets, fan art of existing IP,
NC (non-commercial) licenses for a commercial game, ND licenses when we modify, music from
streaming services, fonts copied from the OS for redistribution.
Every file → assets/MANIFEST.yaml entry; python3 scripts/asset-check.py gates it.
```

## AI-generated content

- Allowed only with: the tool recorded (`ai_tool`), a human edit pass (`human_edit`), and the art
  bible applied — never prompts that name living artists or existing games/characters.
- Disclose where the store requires it. Steam (rules rewritten January 2026) asks about AI content
  players see/hear or that appears on the store page, pre-generated or live-generated, and expects
  guardrails for live generation; behind-the-scenes efficiency tools are not in scope. Check the current
  Steamworks form before release.
- Prefer procedural generation (`coder-assets`): original by construction, tiny, re-tunable.

## Red flags → stop and ask the user (and suggest a lawyer)

Using a real brand/person/team; parody of a specific franchise; music sampling; licensed sports or
vehicles; anything a publisher contract governs.
