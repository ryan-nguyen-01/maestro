<<<<<<< core
tech evaluation/spike ...... tech-researcher          (invoked by task-analysis/solution-architect)
```
=======
tech evaluation/spike ...... tech-researcher          (invoked by task-analysis/solution-architect)
--- game studio (maestro-gdlc) ---
feature vs pillars/scope ... game-director            (invoked by task-analysis/coordinator at gates)
new mechanic/system ........ game-designer            (invoked by task-analysis/solution-architect)
level/wave/encounter ....... level-designer           (invoked by coder-leader)
story/dialogue/naming ...... narrative-designer       (invoked by task-analysis)
balance/progression/economy  economy-designer         (invoked by solution-architect/qc-handoff)
controls/juice/impact ...... game-feel-designer       (invoked by coder-leader/dev-verification)
look/palette/art bible ..... art-director             (invoked by coder-leader/dev-verification)
animation/motion tokens .... motion-designer          (invoked by coder-leader/dev-verification)
shader/particles/pipeline .. tech-artist              (invoked by coder-leader/solution-architect)
sfx/music/mix .............. audio-designer           (invoked by coder-leader/dev-verification)
HUD/menus/in-game UI ....... game-ui-designer         (invoked by coder-leader)
engine/loop/save/build ..... engine-architect         (invoked by solution-architect)
enemy/NPC behaviour ........ gameplay-ai-designer     (invoked by coder-leader)
online/netcode ............. multiplayer-architect    (invoked by solution-architect)
playtest plan/metrics ...... playtest-analyst         (invoked by qc-handoff)
```

Game tasks also set `game_context` in task-analysis.yaml: `milestone` (prototype | vertical-slice | alpha
| beta | release), `pillars_served`, `feel_impact` (none | low | high → high adds game-feel-designer +
motion-designer), `assets_needed` (→ coder-assets / tech-artist), and the playtest question this task
helps answer. Prototype-milestone tasks keep scope to the core loop in greybox (no menus, meta, art).
>>>>>>> pack
