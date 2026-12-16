<<<<<<< core
20 domain experts operating as **in-pipeline advisors**: invoked by a workflow agent,
=======
35 domain experts (20 core + 15 game studio) operating as **in-pipeline advisors**: invoked by a workflow agent,
>>>>>>> pack
<<<<<<< core
| Test strategy, test-case design, coverage (advises qc) | `qa-strategist` | research-qa | sonnet | task-analysis, qc-handoff |

=======
| Test strategy, test-case design, coverage (advises qc) | `qa-strategist` | research-qa | sonnet | task-analysis, qc-handoff |

## Game studio (15)

| When you need advice on… | Specialist | Category | Model | Invoked by |
|--------------------|-----------|----------|-------|---------------|
| Vision, pillars, scope, originality, gate readiness (pass / pivot / kill) | `game-director` | game-design | opus | coordinator (concept + every milestone gate), task-analysis, qc-handoff |
| Core verb, loops, rules, systems, MDA, GDD mechanics | `game-designer` | game-design | opus | coordinator (concept), task-analysis, solution-architect |
| Level briefs, pacing, teach-test-twist, metrics, procedural level rules | `level-designer` | game-design | sonnet | task-analysis, coder-leader |
| World, characters, tone, dialogue systems, naming (original IP) | `narrative-designer` | game-design | sonnet | coordinator (concept), task-analysis |
| Progression/difficulty curves, balance tables, economy, monetization ethics | `economy-designer` | game-design | opus | task-analysis, solution-architect, qc-handoff |
| Controls, juice stacks, hit-stop, shake, camera, coyote/buffer, haptics | `game-feel-designer` | game-design | sonnet | coder-leader, dev-verification, qc-handoff |
| Art bible, palette, shape language, silhouettes, visual originality | `art-director` | game-art | opus | coordinator (concept, /art-direction), coder-leader, dev-verification |
| Motion bible, motion tokens, signature moves, UI/character/FX timing | `motion-designer` | game-art | sonnet | coordinator (/art-direction), coder-leader, dev-verification |
| Shaders, particles, post-fx, procedural art, asset pipeline, atlases | `tech-artist` | game-art | sonnet | coder-leader, solution-architect, dev-verification |
| SFX design, adaptive music, mix buses, ducking, variation | `audio-designer` | game-art | sonnet | coder-leader, dev-verification |
| HUD, menus, diegetic UI, controller focus navigation | `game-ui-designer` | game-art | sonnet | task-analysis, coder-leader, dev-verification |
| Engine choice, game loop, ECS/scenes, determinism, save, build targets | `engine-architect` | game-tech | opus | coordinator (concept), solution-architect, task-analysis |
| Enemy/NPC behaviour: FSM, behaviour trees, utility AI, pathfinding | `gameplay-ai-designer` | game-tech | sonnet | task-analysis, coder-leader |
| Netcode: rollback, prediction, authoritative server, matchmaking, anti-cheat | `multiplayer-architect` | game-tech | opus | solution-architect, task-analysis, dev-verification |
| Playtest plans, metrics + thresholds, bots, telemetry, report synthesis | `playtest-analyst` | research-qa | sonnet | task-analysis, qc-handoff, solution-architect |

In-game UI goes to `game-ui-designer`; `ui-ux-designer` keeps out-of-game web surfaces (store page,
launcher, account portal). LLM-driven NPCs use `ml-ai-architect` + `eval-engineer`; classic game AI uses
`gameplay-ai-designer`.

>>>>>>> pack
