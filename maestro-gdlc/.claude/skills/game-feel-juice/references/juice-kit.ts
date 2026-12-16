// Juice kit — engine-agnostic feel primitives (TypeScript). Copy into game/client/src/fx/.
// All durations/strengths should come from theme motion tokens (GS-03), not literals at call sites.

// ---------- easing ----------
export type Ease = (t: number) => number;
export const ease = {
  linear: (t: number) => t,
  inQuad: (t: number) => t * t,
  outQuad: (t: number) => 1 - (1 - t) * (1 - t),
  outCubic: (t: number) => 1 - Math.pow(1 - t, 3),
  inOutCubic: (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  outBack: (s = 1.70158) => (t: number) => 1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2),
  outElastic: (t: number) =>
    t === 0 || t === 1 ? t : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1,
} as const;

// ---------- tween ----------
export interface Tween { t: number; dur: number; from: number; to: number; ease: Ease; set: (v: number) => void; done?: () => void }
export class Tweens {
  private list: Tween[] = [];
  to(set: (v: number) => void, from: number, to: number, durMs: number, e: Ease = ease.outCubic, done?: () => void) {
    this.list.push({ t: 0, dur: durMs / 1000, from, to, ease: e, set, done });
  }
  update(dt: number) {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const tw = this.list[i];
      tw.t = Math.min(tw.t + dt, tw.dur);
      const k = tw.dur === 0 ? 1 : tw.ease(tw.t / tw.dur);
      tw.set(tw.from + (tw.to - tw.from) * k);
      if (tw.t >= tw.dur) { this.list.splice(i, 1); tw.done?.(); }
    }
  }
}

// ---------- spring (semi-implicit Euler; stable for dt <= 1/30 with typical k, d) ----------
export class Spring {
  value: number; velocity = 0;
  constructor(public target: number, public stiffness = 420, public damping = 22) { this.value = target; }
  update(dt: number) {
    const force = -this.stiffness * (this.value - this.target) - this.damping * this.velocity;
    this.velocity += force * dt;
    this.value += this.velocity * dt;
  }
  kick(impulse: number) { this.velocity += impulse; }
}

// ---------- squash & stretch preserving area ----------
export function squash(amount: number): { sx: number; sy: number } {
  const sy = 1 - amount;            // amount in [-0.4, 0.4]; positive = squash, negative = stretch
  return { sx: 1 / Math.max(0.2, sy), sy };
}

// ---------- trauma screen shake (Squirrel Eiserloh model) ----------
export class Shake {
  trauma = 0;
  private time = 0;
  constructor(public maxOffset = 12, public maxAngleDeg = 2, public decayPerSec = 2, public enabled = true) {}
  add(amount: number) { this.trauma = Math.min(1, this.trauma + amount); }
  update(dt: number) { this.time += dt; this.trauma = Math.max(0, this.trauma - this.decayPerSec * dt); }
  offset(): { x: number; y: number; angle: number } {
    if (!this.enabled || this.trauma === 0) return { x: 0, y: 0, angle: 0 };
    const s = this.trauma * this.trauma;
    const n = (seed: number) => smoothNoise(this.time * 25 + seed);
    return { x: this.maxOffset * s * n(1), y: this.maxOffset * s * n(57), angle: ((this.maxAngleDeg * Math.PI) / 180) * s * n(113) };
  }
}
function smoothNoise(x: number): number {   // cheap smooth noise in [-1, 1] (sum of sines)
  return (Math.sin(x) * 0.5 + Math.sin(x * 2.3 + 1.7) * 0.3 + Math.sin(x * 5.1 + 4.2) * 0.2);
}

// ---------- game clock with hit-stop / time-scale (drive the fixed-step sim from this) ----------
export class GameClock {
  timeScale = 1;
  private freezeLeft = 0;
  hitStop(ms: number) { this.freezeLeft = Math.max(this.freezeLeft, ms / 1000); }
  /** returns the simulation dt; render/particles keep using real dt */
  simDt(realDt: number): number {
    if (this.freezeLeft > 0) { this.freezeLeft -= realDt; return 0; }
    return realDt * this.timeScale;
  }
}

// ---------- particle pool (no per-frame allocation) ----------
export interface Particle { alive: boolean; x: number; y: number; vx: number; vy: number; life: number; maxLife: number; size: number; color: string }
export class Particles {
  readonly pool: Particle[];
  constructor(capacity = 512) {
    this.pool = Array.from({ length: capacity }, () => ({ alive: false, x: 0, y: 0, vx: 0, vy: 0, life: 0, maxLife: 1, size: 1, color: "#fff" }));
  }
  burst(x: number, y: number, count: number, opts: { angle?: number; spread?: number; speed?: [number, number]; life?: [number, number]; size?: number; color: string; rng?: () => number }) {
    const rng = opts.rng ?? Math.random;     // pass the seeded RNG for deterministic replays
    const [s0, s1] = opts.speed ?? [80, 260];
    const [l0, l1] = opts.life ?? [0.2, 0.5];
    const base = opts.angle ?? 0, spread = opts.spread ?? Math.PI * 2;
    for (let i = 0, spawned = 0; i < this.pool.length && spawned < count; i++) {
      const p = this.pool[i];
      if (p.alive) continue;
      const a = base + (rng() - 0.5) * spread, sp = s0 + rng() * (s1 - s0);
      Object.assign(p, { alive: true, x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: 0, maxLife: l0 + rng() * (l1 - l0), size: opts.size ?? 4, color: opts.color });
      spawned++;
    }
  }
  update(dt: number, drag = 4, gravity = 0) {
    for (const p of this.pool) {
      if (!p.alive) continue;
      p.life += dt;
      if (p.life >= p.maxLife) { p.alive = false; continue; }
      const k = Math.exp(-drag * dt);
      p.vx *= k; p.vy = p.vy * k + gravity * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
    }
  }
  /** size multiplier for rendering: shrink out with ease-out */
  static scaleOf(p: Particle) { return 1 - ease.outQuad(p.life / p.maxLife); }
}

// ---------- flash: returns 1 for the first `frames` rendered frames after trigger ----------
export class Flash {
  private framesLeft = 0;
  trigger(frames = 2) { this.framesLeft = frames; }
  next(): number { return this.framesLeft-- > 0 ? 1 : 0; }
}
