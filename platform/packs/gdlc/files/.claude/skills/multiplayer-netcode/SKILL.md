---
name: multiplayer-netcode
description: Multiplayer and netcode — choosing lockstep, rollback, client-side prediction with server reconciliation, or authoritative snapshot interpolation; tick rates, entity interpolation, lag compensation, interest management, message design, reconnects, matchmaking and rooms, anti-cheat, testing under latency/loss; Colyseus, Nakama, WebSocket, WebRTC. Use when a game has online play or sync problems.
category: game
---

# Multiplayer & Netcode

## Choose the model by genre

```text
Turn-based / async        server validates moves; simple request/response (REST/WebSocket); easiest
Lockstep (deterministic)  RTS, many units: send inputs only; all peers simulate; needs strict
                          determinism (fixed-point or same-platform floats) and waits for slowest peer
Rollback                  fighting/precision action 1v1-4: predict remote inputs, re-simulate on
                          correction; needs a fast, deterministic, snapshot-able sim
Prediction + reconcil.    shooters/action with server authority: client predicts own movement,
                          server sends authoritative state, client replays unacknowledged inputs
Snapshot interpolation    others are rendered ~100 ms in the past between snapshots; smooth and simple
Co-op casual              host-authoritative or relay; trust more, validate key events
```

Never trust the client: the server validates every action (cooldowns, movement speed, hit claims).

## Numbers to start from

Tick 20-30 Hz (casual), 60 Hz (competitive); send rate = tick or half; interpolation delay ~2 snapshots;
design for 150 ms RTT and 2 % loss from day one; quantise positions/angles; delta-compress snapshots;
interest management (only send what each client can see).

## Messages

Inputs carry tick numbers and sequence ids; state messages carry the last processed input per client;
binary encoding when bandwidth matters (MessagePack/flat schemas); versioned protocol; rate limits per
client.

## Stack options

```text
Colyseus (Node)       rooms, state sync, matchmaking — quick for web games
Nakama (Go)           accounts, leaderboards, matchmaking, realtime, storage — batteries included
Plain WebSocket       full control; you build rooms/state sync
WebRTC data channels  P2P/low latency (needs signalling; TURN for NAT); good for rollback P2P
Engine-native         Godot MultiplayerAPI/ENet; Unity Netcode for GameObjects / third-party
```

## Testing

Latency/jitter/loss injection (browser devtools throttling is not enough — use a proxy or `tc netem` on
Linux, or the framework's simulator); headless bot clients; desync detection by hashing sim state per
tick (lockstep/rollback); reconnect and host-migration tests; load test rooms. Security review for
abuse: spam, speed hacks, packet replay, account takeover (security-auditor).
