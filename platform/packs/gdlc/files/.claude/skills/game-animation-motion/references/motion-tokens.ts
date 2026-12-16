// Motion tokens — the ONLY source of durations, easings, and springs in game code (GS-03).
// Generated from docs/game-design/motion-bible.md; edit the bible first, then this file.
import { ease, type Ease } from "../fx/juice-kit"; // adjust path to where the juice kit lives

export const reducedMotion =
  typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;

export const dur = {
  instant: 80,
  quick: 160,
  base: 280,
  slow: 480,
  scene: 720,
} as const;

export const easing: Record<"enter" | "exit" | "move" | "pop" | "mechanical", Ease> = {
  enter: ease.outCubic,
  exit: ease.inQuad,
  move: ease.inOutCubic,
  pop: ease.outBack(1.6),
  mechanical: ease.linear,
};

export const spring = {
  snappy: { stiffness: 560, damping: 26 },
  wobbly: { stiffness: 300, damping: 12 },
  lazy: { stiffness: 120, damping: 16 },
} as const;

export const stagger = 35; // ms between siblings

export const feel = {
  hitStopMs: { light: 40, medium: 70, heavy: 120 },
  trauma: { light: 0.15, medium: 0.35, heavy: 0.6 },
  landSquash: 0.22,
  coyoteMs: 100,
  bufferMs: 120,
} as const;

/** Apply the user's reduced-motion setting (options menu overrides the OS preference). */
export function motionScale(userReduced = reducedMotion) {
  return {
    shake: userReduced ? 0 : 1,
    travel: userReduced ? 0.25 : 1,
    parallax: userReduced ? 0 : 1,
    flashMaxPerSec: 3,
  };
}
