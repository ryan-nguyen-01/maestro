// Tiny procedural SFX synth for the web (WebAudio). Parameters live in data (assets/audio/sfx/*.json),
// so every sound is original, tiny, and tunable. Pass the seeded RNG for deterministic variation.
export interface SfxParams {
  wave: "square" | "sawtooth" | "triangle" | "sine" | "noise";
  attack: number;    // s
  decay: number;     // s
  sustain: number;   // 0..1 level after attack
  release: number;   // s
  freqStart: number; // Hz
  freqEnd: number;   // Hz (slide target)
  vibratoHz?: number;
  vibratoDepth?: number; // Hz
  lowpass?: number;  // Hz
  volume?: number;   // 0..1
  pitchJitter?: number; // 0..0.2 random pitch variation per play
}

let noiseBuffer: AudioBuffer | null = null;
function noise(ctx: AudioContext): AudioBuffer {
  if (noiseBuffer && noiseBuffer.sampleRate === ctx.sampleRate) return noiseBuffer;
  const buf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; // noise source, not gameplay → Math.random is fine
  return (noiseBuffer = buf);
}

export function playSfx(ctx: AudioContext, out: AudioNode, p: SfxParams, rng: () => number = Math.random) {
  const t0 = ctx.currentTime;
  const jitter = 1 + ((rng() * 2 - 1) * (p.pitchJitter ?? 0.06));
  const total = p.attack + p.decay + p.release;
  const gain = ctx.createGain();
  const vol = p.volume ?? 0.5;
  gain.gain.setValueAtTime(0, t0);
  gain.gain.linearRampToValueAtTime(vol, t0 + p.attack);
  gain.gain.linearRampToValueAtTime(vol * p.sustain, t0 + p.attack + p.decay);
  gain.gain.linearRampToValueAtTime(0, t0 + total);

  let src: AudioScheduledSourceNode;
  if (p.wave === "noise") {
    const n = ctx.createBufferSource();
    n.buffer = noise(ctx);
    n.loop = true;
    n.playbackRate.setValueAtTime(Math.max(0.1, (p.freqStart / 1000) * jitter), t0);
    n.playbackRate.linearRampToValueAtTime(Math.max(0.1, (p.freqEnd / 1000) * jitter), t0 + total);
    src = n;
  } else {
    const o = ctx.createOscillator();
    o.type = p.wave;
    o.frequency.setValueAtTime(p.freqStart * jitter, t0);
    o.frequency.exponentialRampToValueAtTime(Math.max(20, p.freqEnd * jitter), t0 + total);
    if (p.vibratoHz && p.vibratoDepth) {
      const lfo = ctx.createOscillator();
      const depth = ctx.createGain();
      lfo.frequency.value = p.vibratoHz;
      depth.gain.value = p.vibratoDepth;
      lfo.connect(depth).connect(o.frequency);
      lfo.start(t0); lfo.stop(t0 + total);
    }
    src = o;
  }
  let node: AudioNode = src;
  if (p.lowpass) {
    const f = ctx.createBiquadFilter();
    f.type = "lowpass"; f.frequency.value = p.lowpass;
    node = node.connect(f);
  }
  node.connect(gain).connect(out);
  src.start(t0);
  src.stop(t0 + total + 0.02);
}

// Example presets — starting points to tune, then store as JSON:
export const presets: Record<string, SfxParams> = {
  jump:   { wave: "square", attack: 0.005, decay: 0.08, sustain: 0.3, release: 0.06, freqStart: 320, freqEnd: 720, volume: 0.35 },
  coin:   { wave: "triangle", attack: 0.002, decay: 0.05, sustain: 0.6, release: 0.12, freqStart: 980, freqEnd: 1480, volume: 0.3 },
  hit:    { wave: "noise", attack: 0.001, decay: 0.06, sustain: 0.2, release: 0.08, freqStart: 1800, freqEnd: 400, lowpass: 3000, volume: 0.5 },
  uiTick: { wave: "sine", attack: 0.001, decay: 0.03, sustain: 0.0, release: 0.02, freqStart: 1400, freqEnd: 1300, volume: 0.2 },
};
