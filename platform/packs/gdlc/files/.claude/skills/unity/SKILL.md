---
name: unity
description: Build games with Unity 6 — project structure under Assets/_Game with asmdefs, MonoBehaviour vs ScriptableObject data, FixedUpdate vs Update, new Input System, URP, Cinemachine cameras, Animator and tweening, UI Toolkit, Addressables, batchmode builds and tests from the CLI. Use for Unity projects or when the team chooses Unity.
category: game
---

# Unity 6

Version check: the editor version in `ProjectSettings/ProjectVersion.txt`; read release notes for the
installed LTS. License terms are the user's decision — flag them at the CONCEPT GATE.

## Layout

```text
Assets/_Game/
  Core/        pure C# sim (no UnityEngine where possible) + asmdef → EditMode tests
  Features/<F>/ MonoBehaviours (view), <F>Feel.cs, <F>Tunables.asset (ScriptableObject)
  UI/          UI Toolkit (UXML/USS from tokens) or uGUI
  Audio/       AudioMixer + snapshots
  Content/     levels, balance ScriptableObjects, dialogue
  Settings/    URP assets, Input actions
```

## Idioms

ScriptableObjects for tunables and events (data-driven); `FixedUpdate` for simulation/physics,
`Update` for input and visuals, interpolation on Rigidbody; Input System action maps with rebinding UI;
Cinemachine for follow/look-ahead/impulse (shake via Impulse Source); object pooling via
`UnityEngine.Pool.ObjectPool<T>`; Addressables for content loading.

## Feel

Hit-stop via a custom time scale on your sim (avoid global `Time.timeScale` side effects on UI);
squash/stretch with a tween library or coroutines reading motion tokens; Cinemachine Impulse for trauma-
style shake; URP Volume for flashes/vignette (respect reduced motion).

## CLI (batchmode)

```bash
Unity -batchmode -nographics -projectPath game/client -executeMethod Build.WebGL -quit -logFile -
Unity -batchmode -nographics -projectPath game/client -runTests -testPlatform EditMode -testResults results.xml
```

`Build.WebGL` is your static editor method calling `BuildPipeline.BuildPlayer`. Unity editor binaries are
found via Unity Hub (`/Applications/Unity/Hub/Editor/<version>/Unity.app/Contents/MacOS/Unity` on macOS).
