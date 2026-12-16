---
name: game-audio
description: Game audio design and implementation — sonic identity, procedural SFX synthesis (jsfxr-style parameters, WebAudio), layering and variation, mix buses with ducking, adaptive/vertical-layer music, spatial audio, loudness, audio sprites, engine audio (Howler, WebAudio, Godot buses, Unity mixer/FMOD). Use when adding sounds, music, feedback audio, or fixing a fatiguing mix.
category: game
---

# Game Audio

Sound is half of game feel: an impact without sound is unfinished (GS-04). Reference synth:
[references/sfx-synth.ts](references/sfx-synth.ts) — tiny WebAudio SFX from parameters (original,
re-tunable, no files).

## Sonic identity (audio bible, 1 page)

```text
Palette     e.g. "glassy plucks + soft noise + warm sub" — matches art bible adjectives
Music       genre/instrumentation, tempo range, states (explore / tension / combat / victory)
Rules       UI = high & short; gameplay feedback = mid; impacts = low-mid transient + body;
            ambience = wide, low level; nothing harsh in 2-5 kHz repeated
```

## SFX design

```text
Layering     transient (click/snap, 5-20 ms) + body (tone/noise, 50-200 ms) + tail (reverb/decay)
Variation    pitch ±5-10 %, 2-4 variants, random start offset; cooldown so the same cue does not
             retrigger within 50 ms (prevents machine-gun effect)
Information  rising pitch = progress/combo; falling = loss; distinct timbre per category
Procedural   jsfxr-style params (wave, attack/sustain/decay, start/end freq, slide, vibrato, duty,
             lowpass) stored as JSON in assets/audio/sfx/*.json → original by construction
Recording    foley with a phone + cleanup (SoX/Audacity) is also original — log it in MANIFEST
```

## Mixing

```text
Buses        master · music · sfx · ui · voice/ambience — each with a user volume slider (GS-08)
Ducking      music −6 to −10 dB under important sfx/dialogue, release 200-400 ms
Voice limits max N concurrent instances per cue (3-5); steal oldest
Loudness     master peak ≤ −1 dBFS; consistent perceived loudness between cues; no clipping
Spatial      2D: pan by screen x (±0.6 max), attenuate by distance; 3D: engine panner/HRTF
```

## Adaptive music

Vertical layering (stems fade in/out with intensity) is simplest and robust; horizontal re-sequencing
(switch sections on bar boundaries) for state changes; stingers for events, quantised to the beat.
Keep stems loop-aligned; crossfade 0.5-2 s.

## Implementation notes

```text
Web      AudioContext must be resumed after a user gesture (title screen "press to start");
         decode once, reuse AudioBuffers; Howler.js for sprites/format fallbacks; ogg/webm (opus)
         + m4a/mp3 fallback for Safari where needed.
Godot    AudioServer buses + AudioEffect (compressor, reverb); AudioStreamRandomizer for variation.
Unity    AudioMixer groups + snapshots; or FMOD/Wwise for complex adaptive music.
Pipeline ffmpeg -i in.wav -c:a libopus -b:a 96k out.webm · sox in.wav out.wav norm -1 · MANIFEST entry.
```
