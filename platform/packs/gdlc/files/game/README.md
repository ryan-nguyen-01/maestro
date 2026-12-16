# game/

The playable product. One folder per deliverable:

```text
game/
  client/      the game itself (web, desktop, or mobile build) — engine project lives here
  server/      authoritative server for online modes (only if the concept needs it)
  shared/      engine-agnostic simulation core shared by client and server (optional)
```

Layout inside each folder: [.workspace/framework/docs/code-layout.md](../.workspace/framework/docs/code-layout.md)
(simulation core · features with logic/view/feel · scenes · ui · fx · audio · input · save · content).

Nothing is generated here until the **Concept gate** is approved (pitch + pillars + originality check +
art/motion direction). The first build is a **greybox prototype** that answers one question: *is the
core loop fun?* Register each folder in `.workspace/registry/components.yaml` so coders get scoped write
paths.

Every build must keep: one seeded RNG, a fixed-timestep simulation, a debug overlay behind a key, and a
headless smoke path (`boot → play → win/lose → results`) that the playtest gate can run.
