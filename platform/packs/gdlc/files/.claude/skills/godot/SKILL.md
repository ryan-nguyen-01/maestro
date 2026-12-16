---
name: godot
description: Build 2D and 3D games with Godot 4.x (4.6 current early 2026) — project structure, scenes and nodes, GDScript 2.0 idioms (typed, @export, @onready, signals, await), autoloads, _physics_process fixed step, Tween API, AnimationPlayer, InputMap, Theme for UI, shaders, Jolt physics (default 3D in 4.6), headless CLI for tests and exports, Web export. Use for Godot projects, the Godot MCP bridge, or when choosing an engine.
category: game
---

# Godot 4.x

Version check: `godot --version` (or `python3 scripts/toolchain-check.py`). Read the official
migration notes when the minor version changes (4.6: Jolt is the default 3D physics for new projects,
new editor theme, IK framework returns via IKModifier3D, D3D12 default on Windows).

## Project layout (inside game/client/)

```text
project.godot
scenes/<feature>/<feature>.tscn + .gd (+ <feature>_feel.gd)
core/        sim scripts with no Node dependency (RefCounted) — testable headless
autoload/    events.gd (signal bus), audio.gd, save.gd, settings.gd, rng.gd
ui/          Control scenes + theme.tres generated from tokens
content/     levels (LDtk/Tiled imports), balance .tres/.json, dialogue
tests/       GUT or gdUnit4
```

## GDScript idioms

```gdscript
class_name Hero extends CharacterBody2D
signal landed(impact: float)
@export var tun: HeroTunables              # Resource with jump_height, accel… (data, not literals)
@onready var sprite: Sprite2D = $Sprite

func _physics_process(delta: float) -> void:   # fixed step (Project Settings → physics ticks/sec)
	var was_on_floor := is_on_floor()
	move_and_slide()
	if not was_on_floor and is_on_floor():
		landed.emit(velocity.y)
		_squash()

func _squash() -> void:
	var t := create_tween()
	t.tween_property(sprite, "scale", Vector2(1.25, 0.78), Motion.INSTANT)
	t.tween_property(sprite, "scale", Vector2.ONE, Motion.QUICK).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
```

Use typed GDScript, signals for decoupling (sim → feel/audio/UI), `await get_tree().create_timer(t).timeout`
for short sequences, `Engine.time_scale` (or your own clock) for hit-stop.

## Pixel-perfect 2D

Project Settings: default texture filter Nearest; viewport stretch mode `viewport` (strict pixels) or
`canvas_items`; integer scaling; Camera2D position smoothing for follow; snap 2D transforms to pixel.

## CLI (headless, used by agents and the playtest gate)

```bash
GODOT="$(python3 scripts/toolchain-check.py --path godot)"
"$GODOT" --headless --path game/client --import                          # import assets once (CI)
"$GODOT" --headless --path game/client --script res://tests/run_tests.gd  # custom test runner
"$GODOT" --headless --path game/client --export-release "Web" ../../build/web/index.html
```

Export presets live in `export_presets.cfg`; export templates are installed once from the editor (user
action). Web export needs the proper headers for threads (or a single-threaded export).

## MCP bridge

For interactive editor work use the Godot MCP bridge (see game-toolchain.md) — launch/run scenes, read
debug output; still commit changes as files and run the headless tests.
