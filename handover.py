# Copyright 2026 Team Sylas
# SPDX-License-Identifier: Apache-2.0

import random
import sys
from datetime import date
from pathlib import Path

WIDTH = 800
HEIGHT = 200
STRIP_Y_TOP = 132
STRIP_Y_BOTTOM = 148
SUN_Y = 55
SOCKET_X = 400
WALKER_Y = 140
CRUMB_Y = 140

BACKGROUND = "#101014"
STRIP = "#2a2a34"
CRUMB = "#ffd97a"
SOCKET_RIM = "#8a8a99"
WALKER_A = "#7ad1ff"
WALKER_B = "#c9a6ff"
TRAIL_TICK = "#2f5f7a"
TALLY_TEXT_COLOR = "#8a8a99"

WALKER_A_RADIUS = 9
WALKER_A_GLOW_RADIUS = 22
WALKER_B_RADIUS = 12
WALKER_B_GLOW_RADIUS = 26

UNLIT_OPACITY = 0.25
WALKER_A_OPACITY = 1.0
WALKER_B_OPACITY = 0.85
WALKER_A_GLOW_OPACITY = 0.15
WALKER_B_GLOW_OPACITY = 0.12
WALKER_A_GLOW_UNLIT = f"{WALKER_A_GLOW_OPACITY * UNLIT_OPACITY:.4g}"
WALKER_B_GLOW_UNLIT = f"{WALKER_B_GLOW_OPACITY * UNLIT_OPACITY:.4g}"
TRAIL_A_OPACITY = 0.5
TRAIL_B_OPACITY = 0.35

TALLY_FONT_FAMILY = "monospace"
TALLY_FONT_SIZE = 11
TALLY_A_TEMPLATE = "A: {n} crumbs"
TALLY_B_TEMPLATE = "B: {n} crumbs"

A_SPEED = 6
B_SPEED = 4

KT = ";".join(f"{i / 120:.10f}" for i in range(121))


def joinv(values):
    out = []
    for v in values:
        if isinstance(v, float):
            out.append(f"{v:.3f}")
        else:
            out.append(str(v))
    return ";".join(out)


def anim(attr, values, calc="discrete", keytimes=KT):
    return (
        f'<animate attributeName="{attr}" dur="10s" repeatCount="indefinite" '
        f'calcMode="{calc}" keyTimes="{keytimes}" values="{joinv(values)}"/>'
    )


def crumbs_from_seed(seed):
    rng = random.Random(seed)
    xs = []
    while len(xs) < 14:
        x = rng.randrange(60, 741)
        if all(abs(x - old) >= 30 for old in xs):
            xs.append(x)
    return sorted(xs)


def simulate(crumbs):
    n = len(crumbs)
    eaten = [False] * n
    score = [0, 0]
    x = [SOCKET_X, SOCKET_X]
    trails = [[], []]
    trail_frames = [[], []]
    pos = [[], []]
    eaten_at = [None] * n

    for f in range(120):
        w = 0 if f < 60 else 1
        start = 0 if w == 0 else 60

        idx = None
        best = None
        for i in range(n):
            if not eaten[i]:
                key = (abs(crumbs[i] - x[w]), crumbs[i])
                if best is None or key < best:
                    best = key
                    idx = i

        if idx is not None:
            dx = crumbs[idx] - x[w]
            speed = A_SPEED if w == 0 else B_SPEED
            if abs(dx) <= speed:
                x[w] = crumbs[idx]
            else:
                x[w] += speed if dx > 0 else -speed
            if not eaten[idx] and abs(crumbs[idx] - x[w]) <= 8:
                eaten[idx] = True
                score[w] += 1
                eaten_at[idx] = f

        if (f - start) % 4 == 0:
            trails[w].append(x[w])
            trail_frames[w].append(f)
            if len(trails[w]) > 20:
                trails[w].pop(0)
                trail_frames[w].pop(0)

        pos[0].append(x[0])
        pos[1].append(x[1])

    return score, eaten_at, trails, trail_frames, pos


def build_svg(seed, crumbs, score, eaten_at, trails, trail_frames, pos):
    a_pos = pos[0] + [SOCKET_X]
    b_pos = pos[1] + [SOCKET_X]
    sun = [-20 + 7 * f for f in range(120)] + [-20]

    a_op = [WALKER_A_OPACITY if f < 60 else UNLIT_OPACITY for f in range(120)] + [WALKER_A_OPACITY]
    b_op = [UNLIT_OPACITY if f < 60 else WALKER_B_OPACITY for f in range(120)] + [UNLIT_OPACITY]
    a_glow = [WALKER_A_GLOW_OPACITY if f < 60 else WALKER_A_GLOW_UNLIT for f in range(120)] + [WALKER_A_GLOW_OPACITY]
    b_glow = [WALKER_B_GLOW_UNLIT if f < 60 else WALKER_B_GLOW_OPACITY for f in range(120)] + [WALKER_B_GLOW_UNLIT]

    crumb_vals = []
    for app in eaten_at:
        if app is None:
            crumb_vals.append([1.0] * 121)
        else:
            crumb_vals.append([1.0 if f < app else 0.0 for f in range(120)] + [1.0])

    tally_keytimes = ";".join(
        f"{t:.10f}" for t in [0, 110 / 120, 116 / 120, 119 / 120, 1]
    )

    p = []
    p.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}">'
    )
    p.append(
        "<title>Handover: one socket, two lights taking turns on a strip, and a tally with no winner.</title>"
    )
    p.append("<desc>Handover is a picture of a rule, not a measurement of us.</desc>")
    p.append(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{BACKGROUND}"/>')
    p.append(
        f'<rect x="0" y="{STRIP_Y_TOP}" width="{WIDTH}" '
        f'height="{STRIP_Y_BOTTOM - STRIP_Y_TOP}" fill="{STRIP}"/>'
    )
    p.append(
        f'<circle cx="-20" r="12" cy="{SUN_Y}" fill="{CRUMB}" opacity="0.8">'
        f'{anim("cx", sun)}</circle>'
    )

    for i, c in enumerate(crumbs):
        p.append(
            f'<circle cx="{c}" cy="{CRUMB_Y}" r="3" fill="{CRUMB}" opacity="1">'
            f'{anim("opacity", crumb_vals[i])}</circle>'
        )

    for w, op in ((0, TRAIL_A_OPACITY), (1, TRAIL_B_OPACITY)):
        for tick, app in zip(trails[w], trail_frames[w]):
            vals = [op if f >= app else 0.0 for f in range(120)] + [0.0]
            p.append(
                f'<rect x="{tick - 1}" y="{WALKER_Y - 4}" width="2" height="8" '
                f'fill="{TRAIL_TICK}" opacity="0">{anim("opacity", vals)}</rect>'
            )

    p.append(
        f'<circle cx="{SOCKET_X}" cy="{WALKER_Y}" r="18" fill="none" '
        f'stroke="{SOCKET_RIM}" stroke-width="3" opacity="0.9"/>'
    )
    p.append(
        f'<circle cx="{SOCKET_X}" r="{WALKER_A_GLOW_RADIUS}" cy="{WALKER_Y}" '
        f'fill="{WALKER_A}" opacity="{WALKER_A_GLOW_OPACITY}">{anim("cx", a_pos)}{anim("opacity", a_glow)}</circle>'
    )
    p.append(
        f'<circle cx="{SOCKET_X}" r="{WALKER_A_RADIUS}" cy="{WALKER_Y}" fill="{WALKER_A}">'
        f'{anim("cx", a_pos)}{anim("opacity", a_op)}</circle>'
    )
    p.append(
        f'<circle cx="{SOCKET_X}" r="{WALKER_B_GLOW_RADIUS}" cy="{WALKER_Y}" '
        f'fill="{WALKER_B}" opacity="{WALKER_B_GLOW_OPACITY}">{anim("cx", b_pos)}{anim("opacity", b_glow)}</circle>'
    )
    p.append(
        f'<circle cx="{SOCKET_X}" r="{WALKER_B_RADIUS}" cy="{WALKER_Y}" fill="{WALKER_B}">'
        f'{anim("cx", b_pos)}{anim("opacity", b_op)}</circle>'
    )
    p.append(
        f'<g opacity="0">{anim("opacity", [0, 0, 1, 0, 0], "linear", tally_keytimes)}'
        f'<text x="{SOCKET_X}" y="104" text-anchor="middle" fill="{TALLY_TEXT_COLOR}" '
        f'font-family="{TALLY_FONT_FAMILY}" font-size="{TALLY_FONT_SIZE}">'
        f'{TALLY_A_TEMPLATE.format(n=score[0])}</text>'
        f'<text x="{SOCKET_X}" y="118" text-anchor="middle" fill="{TALLY_TEXT_COLOR}" '
        f'font-family="{TALLY_FONT_FAMILY}" font-size="{TALLY_FONT_SIZE}">'
        f'{TALLY_B_TEMPLATE.format(n=score[1])}</text></g>'
    )
    p.append("</svg>")
    return "\n".join(p)


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python handover.py FOLDER [YYYY-MM-DD]")
    folder = Path(sys.argv[1])
    seed = date.fromisoformat(sys.argv[2]).isoformat() if len(sys.argv) > 2 else date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    crumbs = crumbs_from_seed(seed)
    score, eaten_at, trails, trail_frames, pos = simulate(crumbs)
    svg = build_svg(seed, crumbs, score, eaten_at, trails, trail_frames, pos)
    (folder / "handover.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
