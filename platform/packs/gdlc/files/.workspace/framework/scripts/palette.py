#!/usr/bin/env python3
"""Generate an original, role-based game palette in OKLCH and check it (contrast + colour-blind safety).

The output is a STARTING POINT for the art bible (art-director curates it): semantic roles, not a
random swatch strip, so the palette becomes tokens in code (GS-02).

Usage:
  python3 .workspace/framework/scripts/palette.py --hue 205 --mood dusk
  python3 .workspace/framework/scripts/palette.py --hue 20 --mood candy --harmony triadic --format css
  python3 .workspace/framework/scripts/palette.py --seed 7 --mood toxic --svg docs/game-design/art/palette.svg
  python3 .workspace/framework/scripts/palette.py --list-moods

Formats: table (default) | css | json. Exit 1 if a required check fails (text contrast < 4.5:1,
player vs danger indistinguishable under protan/deutan/tritan simulation).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

# mood: (bg lightness, bg chroma, accent lightness, accent chroma, hue drift of the background)
MOODS = {
    "dusk":    (0.20, 0.05, 0.74, 0.16, -30),
    "dawn":    (0.93, 0.03, 0.62, 0.17, 40),
    "candy":   (0.95, 0.04, 0.70, 0.20, 160),
    "noir":    (0.14, 0.01, 0.80, 0.10, 0),
    "toxic":   (0.18, 0.06, 0.86, 0.22, 120),
    "forest":  (0.24, 0.05, 0.78, 0.15, 90),
    "arcade":  (0.12, 0.08, 0.80, 0.24, 180),
    "paper":   (0.96, 0.02, 0.48, 0.14, 0),
    "ember":   (0.17, 0.05, 0.75, 0.19, 160),
    "glacier": (0.92, 0.03, 0.55, 0.13, -20),
}
HARMONIES = {
    "complementary": [0, 180, 150],
    "split":         [0, 150, 210],
    "triadic":       [0, 120, 240],
    "analogous":     [0, 35, -35],
    "tetradic":      [0, 90, 180],
}


# ---------- colour math (OKLab / OKLCH <-> sRGB, Björn Ottosson) ----------
def oklch_to_srgb(l: float, c: float, h: float) -> tuple[float, float, float]:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    bl = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return tuple(_gamma(v) for v in (r, g, bl))  # type: ignore[return-value]


def _gamma(v: float) -> float:
    return 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1 / 2.4)) - 0.055


def _linear(v: float) -> float:
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def in_gamut(rgb: tuple[float, float, float]) -> bool:
    return all(-1e-4 <= v <= 1 + 1e-4 for v in rgb)


def fit(l: float, c: float, h: float) -> tuple[float, float, float, tuple[float, float, float]]:
    """Reduce chroma until the colour is inside sRGB (keeps hue and lightness = keeps the design intent)."""
    while c > 0 and not in_gamut(oklch_to_srgb(l, c, h)):
        c -= 0.005
    c = max(c, 0.0)
    rgb = tuple(min(1.0, max(0.0, v)) for v in oklch_to_srgb(l, c, h))
    return l, c, h % 360, rgb  # type: ignore[return-value]


def hex_of(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)


def luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_linear(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# Machado et al. 2009 full-severity matrices (linear RGB)
CVD = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def simulate(rgb: tuple[float, float, float], kind: str) -> tuple[float, float, float]:
    lin = [_linear(v) for v in rgb]
    out = [sum(m * v for m, v in zip(row, lin)) for row in CVD[kind]]
    return tuple(_gamma(min(1.0, max(0.0, v))) for v in out)  # type: ignore[return-value]


def oklab(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = (_linear(v) for v in rgb)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def delta_e(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.dist(oklab(a), oklab(b))


# ---------- palette construction ----------
def roles_for(hue: float, mood: str, harmony: str) -> tuple[dict[str, list[float]], bool]:
    bl, bc, al, ac, drift = MOODS[mood]
    dark = bl < 0.5
    h_bg = hue + drift
    offs = HARMONIES[harmony]
    h_player, h_danger, h_reward = hue + offs[0], hue + offs[1], hue + offs[2]
    sign = 1 if dark else -1
    roles = {
        "bg.deep":       [bl, bc, h_bg],
        "bg":            [bl + 0.05 * sign, bc * 1.1, h_bg],
        "surface":       [bl + 0.12 * sign, bc * 1.2, h_bg + 10],
        "line":          [bl + 0.25 * sign, bc * 0.9, h_bg],
        "muted":         [0.62 if dark else 0.50, bc * 0.8, h_bg],
        "ink":           [0.95 if dark else 0.20, 0.02, h_bg],
        "accent.player": [al, ac, h_player],
        "accent.danger": [al - 0.06, ac * 1.05, h_danger],
        "accent.reward": [min(0.90, al + 0.08), ac * 0.95, h_reward],
        "accent.info":   [al, ac * 0.6, h_player + 25],
        "glow":          [min(0.97, al + 0.18), ac * 0.5, h_player],
    }
    return roles, dark


def realise(roles: dict[str, list[float]]) -> dict[str, dict]:
    return {name: dict(zip(("l", "c", "h", "rgb"), fit(*v))) for name, v in roles.items()}


def build(hue: float, mood: str, harmony: str) -> tuple[dict[str, dict], list[str]]:
    """Build role colours, then repair them until contrast and colour-blind checks pass (bounded)."""
    roles, dark = roles_for(hue, mood, harmony)
    step = 0.02 if dark else -0.02
    notes: list[str] = []
    for _ in range(60):
        pal = realise(roles)
        changed = False
        for acc in ("accent.player", "accent.danger", "accent.reward", "accent.info"):
            if contrast(pal[acc]["rgb"], pal["bg.deep"]["rgb"]) < 3.2 and 0.25 < roles[acc][0] < 0.95:
                roles[acc][0] += step
                changed = True
        for bg in ("bg.deep", "surface"):
            if contrast(pal["muted"]["rgb"], pal[bg]["rgb"]) < 3.0 and 0.2 < roles["muted"][0] < 0.95:
                roles["muted"][0] += step
                changed = True
                break
        worst = min(delta_e(simulate(pal["accent.player"]["rgb"], k), simulate(pal["accent.danger"]["rgb"], k)) for k in CVD)
        if worst < 0.09:
            # Lightness survives every colour-vision deficiency: separate player and danger in lightness.
            lp, ld = roles["accent.player"][0], roles["accent.danger"][0]
            if dark:
                roles["accent.player"][0] = min(0.93, lp + 0.02)
            else:
                roles["accent.player"][0] = max(0.30, lp - 0.02)
            if abs(roles["accent.player"][0] - lp) < 1e-9:
                roles["accent.danger"][2] += 8   # out of lightness room: rotate danger hue instead
            changed = True
        if not changed:
            break
    base, _ = roles_for(hue, mood, harmony)
    for k in roles:
        if abs(roles[k][0] - base[k][0]) > 1e-6 or abs(roles[k][2] - base[k][2]) > 1e-6:
            notes.append(f"{k}: adjusted for contrast/colour-blind safety")
    return realise(roles), notes


def checks(p: dict[str, dict]) -> list[dict]:
    res = []
    for fg in ("ink", "muted"):
        for bg in ("bg.deep", "surface"):
            need = 4.5 if fg == "ink" else 3.0
            val = contrast(p[fg]["rgb"], p[bg]["rgb"])
            res.append({"check": f"contrast {fg}/{bg}", "value": round(val, 2), "need": need, "ok": val >= need})
    for acc in ("accent.player", "accent.danger", "accent.reward"):
        val = contrast(p[acc]["rgb"], p["bg.deep"]["rgb"])
        res.append({"check": f"contrast {acc}/bg.deep", "value": round(val, 2), "need": 3.0, "ok": val >= 3.0})
    for kind in CVD:
        d = delta_e(simulate(p["accent.player"]["rgb"], kind), simulate(p["accent.danger"]["rgb"], kind))
        res.append({"check": f"player vs danger ({kind})", "value": round(d, 3), "need": 0.08, "ok": d >= 0.08})
    return res


def to_css(p: dict[str, dict]) -> str:
    lines = [":root {"]
    for name, v in p.items():
        var = "--color-" + name.replace(".", "-")
        lines.append(f"  {var}: {hex_of(v['rgb'])}; /* oklch({v['l']:.3f} {v['c']:.3f} {v['h']:.1f}) */")
    lines.append("}")
    return "\n".join(lines)


def to_svg(p: dict[str, dict], title: str) -> str:
    w = 96
    items = []
    for i, (name, v) in enumerate(p.items()):
        x = i * w
        items.append(f'<rect x="{x}" y="0" width="{w}" height="96" fill="{hex_of(v["rgb"])}"/>'
                     f'<text x="{x + 6}" y="114" font-size="10" font-family="monospace">{name}</text>'
                     f'<text x="{x + 6}" y="128" font-size="10" font-family="monospace">{hex_of(v["rgb"])}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * len(p)}" height="140" '
            f'viewBox="0 0 {w * len(p)} 140"><title>{title}</title>{"".join(items)}</svg>\n')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hue", type=float, help="base hue 0-360 (default: from --seed)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--mood", choices=sorted(MOODS), default="dusk")
    ap.add_argument("--harmony", choices=sorted(HARMONIES), default="split")
    ap.add_argument("--format", choices=["table", "css", "json"], default="table")
    ap.add_argument("--svg", help="also write a swatch SVG to this path")
    ap.add_argument("--list-moods", action="store_true")
    args = ap.parse_args()
    if args.list_moods:
        print(", ".join(sorted(MOODS)))
        return 0
    hue = args.hue if args.hue is not None else random.Random(args.seed).uniform(0, 360)
    pal, notes = build(hue, args.mood, args.harmony)
    results = checks(pal)
    if args.svg:
        out = Path(args.svg)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(to_svg(pal, f"{args.mood} {args.harmony} hue {hue:.0f}"), encoding="utf-8")
    if args.format == "css":
        print(to_css(pal))
    elif args.format == "json":
        print(json.dumps({"hue": round(hue, 1), "mood": args.mood, "harmony": args.harmony,
                          "tokens": {k: {"hex": hex_of(v["rgb"]), "oklch": [round(v["l"], 3), round(v["c"], 3), round(v["h"], 1)]}
                                     for k, v in pal.items()},
                          "checks": results}, indent=2))
    else:
        print(f"Palette — mood {args.mood}, harmony {args.harmony}, base hue {hue:.0f}")
        for k, v in pal.items():
            print(f"  {k:<15} {hex_of(v['rgb'])}  oklch({v['l']:.3f} {v['c']:.3f} {v['h']:6.1f})")
        for n in notes:
            print(f"  note: {n}")
        print("Checks")
        for r in results:
            print(f"  {'ok ' if r['ok'] else 'FAIL'} {r['check']:<34} {r['value']} (need >= {r['need']})")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
