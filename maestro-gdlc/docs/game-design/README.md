# docs/game-design/

The creative source of truth. Agents read these before building; when code and these docs disagree,
code wins for *how it works today*, these docs win for *what it should be* (R-002-11).

```text
docs/game-design/
  concepts/            concept cards from /ideate (kept, including the rejected ones and why)
  pitch.md             the approved one-page pitch: hook, pillars, core loop, audience, originality
  gdd.md               living game design document (mechanics, systems, progression, content plan)
  art-bible.md         visual identity: palette, shape language, silhouettes, lighting, UI style
  motion-bible.md      motion identity: tokens (durations, easings, springs), signature moves, juice
  audio-bible.md       sonic identity: palette of sounds, music direction, mix rules (optional)
  levels/<id>.md       level briefs: purpose, beats, teach → test → twist, metrics
  economy.md           progression and balance tables, difficulty curve, monetization ethics
  narrative.md         world, characters, tone — original IP only
```

Templates: `.workspace/framework/templates/` (`game-pitch`, `gdd`, `art-bible`, `motion-bible`, `level-brief`).
