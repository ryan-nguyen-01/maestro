# {{GAME_TITLE}} — Motion Bible

> Owner: motion-designer (+ game-feel-designer for action feedback) · Standard: GS-03..06, GS-08
> Every value here exists as a token in code (game/client/src/theme/motion.*). Literals in code are findings.

## 1. Motion personality
{{snappy | bouncy | heavy | floaty | glitchy}} — why it fits the pillars

## 2. Tokens
| Token | Value | Use |
| --- | --- | --- |
| dur.instant | 80 ms | press feedback |
| dur.quick | 160 ms | small UI state change |
| dur.base | 280 ms | panel enter/exit |
| dur.slow | 480 ms | scene transitions |
| ease.out | cubic-bezier(.2,.8,.2,1) | entrances |
| ease.in | cubic-bezier(.5,0,.9,.4) | exits |
| ease.overshoot | easeOutBack(1.6) | rewards, pops |
| spring.snappy | k=520 d=26 | UI follow |
| spring.wobbly | k=300 d=12 | squash recover |
| stagger | 35 ms | lists, bursts |

## 3. Signature moves (2-3 — unique to this game)
| Move | Trigger | Frames / timing | Easing / spring | Sound | Reduced-motion variant |
| --- | --- | --- | --- | --- | --- |

## 4. Families
- UI: enter/exit, focus, press, number ticks, notifications
- Character: idle (breathing), run cycle timing, jump (anticipation/apex hang/land squash), hurt, death
- FX: impact, pickup, explosion, trails — lifetime and fade curves
- Camera: follow lerp/spring, look-ahead, shake (trauma model: max offset, max angle, decay/s), zoom punches

## 5. Action feedback stacks (from game-feel-designer)
| Action | Anticipation | Impact | Hit-stop | Trauma | Particles | SFX | Haptic | Follow-through |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## 6. Choreography rules
Hierarchy (what moves first) · overlap · stagger · never more than {{n}} simultaneous focal motions

## 7. Reduced motion (GS-08)
Shake → off · flashes → colour pulse ≤ 3 Hz · parallax → static · transitions → crossfade {{ms}}
