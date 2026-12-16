# assets/

Source and exported art, audio, fonts, and shaders. **Every file is listed in
[MANIFEST.yaml](MANIFEST.yaml)** with its source, author/tool, license, and an originality note —
`python3 .workspace/framework/scripts/asset-check.py` fails the playtest gate when a file is missing from the manifest or
carries a license that is not allowed (GS-09, R-013).

```text
assets/
  MANIFEST.yaml     provenance for every file (see .workspace/framework/templates/asset-manifest.template.yaml)
  art/<set>/        sources (.aseprite .svg .kra .blend) + exports
  audio/sfx/        sfx parameter files (.json from the synth tool) + exports (.ogg/.wav)
  audio/music/      stems + exports
  fonts/            OFL or purchased fonts, each with its license file beside it
  shaders/          GLSL / WGSL / TSL / .gdshader sources
  generated/        outputs of tools/ generators — reproducible from seed + script
```

Rules of the house:

- Original by default. Look and motion come from the project's art bible and motion bible
  (`docs/game-design/`), not from another game. References inspire; they are never traced or copied.
- No ripped sprites, fan art of existing IP, or "temporary" copyrighted music — temporary assets end up
  shipped.
- Generative AI output that players will see or hear is recorded as `origin: ai-assisted` with the tool
  and the human edit pass; store pages (e.g. Steam) require disclosing it.
- Prefer procedural and code-generated assets (`coder-assets`, `tools/`): they are original, tiny, and
  re-tunable from the palette and motion tokens.
