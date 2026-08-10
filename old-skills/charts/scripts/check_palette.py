#!/usr/bin/env python3
"""Check a chart palette for the two things you cannot judge by eye.

  1. **Contrast against the background** — a series that is legible on white at
     100% zoom can vanish in a projected slide or a dark theme.
  2. **Colour-blind separability** — roughly 8% of men cannot distinguish red
     from green. A palette that looks varied to you can collapse into two
     indistinguishable colours for them, and then the chart carries no
     information at all.

Simulates deuteranopia, protanopia and tritanopia (Viénot–Brettel–Mollon
matrices) and reports any pair that becomes too close to tell apart.

Usage:
    python check_palette.py "#4472C4" "#ED7D31" "#A5A5A5"
    python check_palette.py --tab10                 # matplotlib's default
    python check_palette.py "#4472C4" "#ED7D31" --bg "#1a1a1a"
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TOO_CLOSE = 1.0   # weighted-RGB distance below this is hard to tell apart
COLLAPSE = 0.7    # keeping <70% of the normal-vision separation is a collapse

TAB10 = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd",
         "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"]

# Colour-blindness simulation matrices in linear RGB.
CVD = {
    "deuteranopia": ((0.625, 0.375, 0.0), (0.7, 0.3, 0.0), (0.0, 0.3, 0.7)),
    "protanopia":   ((0.567, 0.433, 0.0), (0.558, 0.442, 0.0), (0.0, 0.242, 0.758)),
    "tritanopia":   ((0.95, 0.05, 0.0), (0.0, 0.433, 0.567), (0.0, 0.475, 0.525)),
}


def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = (to_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def simulate(rgb, kind):
    m = CVD[kind]
    lin = [to_linear(c) for c in rgb]
    out = []
    for row in m:
        v = sum(x * y for x, y in zip(row, lin))
        v = max(0.0, min(1.0, v))
        # back to sRGB
        out.append(1.055 * v ** (1 / 2.4) - 0.055 if v > 0.0031308 else 12.92 * v)
    return tuple(max(0.0, min(1.0, c)) for c in out)


def distance(a, b):
    """Perceptual-ish distance: weighted RGB. Good enough to flag collisions."""
    rm = (a[0] + b[0]) / 2
    dr, dg, db = (a[0] - b[0]), (a[1] - b[1]), (a[2] - b[2])
    return ((2 + rm) * dr * dr + 4 * dg * dg + (3 - rm) * db * db) ** 0.5


def main(colours, bg="#ffffff"):
    rgbs = [hex_to_rgb(c) for c in colours]
    bg_rgb = hex_to_rgb(bg)

    print(f"palette: {' '.join(colours)}   background: {bg}")

    print("\n-- contrast against the background --")
    for c, rgb in zip(colours, rgbs):
        r = contrast(rgb, bg_rgb)
        # 3:1 is the WCAG threshold for graphical objects carrying meaning.
        verdict = "ok" if r >= 3 else ("thin" if r >= 2 else "TOO LOW")
        print(f"  {c}  {r:5.2f}:1   {verdict}")
    weak = [c for c, rgb in zip(colours, rgbs) if contrast(rgb, bg_rgb) < 3]
    if weak:
        print(f"  ! {weak} fall below 3:1 — a bar or line in these is hard to")
        print("    see. Darken them, or reserve them for large filled areas.")

    print("\n-- separability between series (normal vision) --")
    problems = []
    for i in range(len(rgbs)):
        for j in range(i + 1, len(rgbs)):
            d = distance(rgbs[i], rgbs[j])
            if d < TOO_CLOSE:
                problems.append((colours[i], colours[j], d))
    print("  (none)" if not problems else "")
    for a, b, d in problems:
        print(f"  ! {a} and {b} are close (d={d:.2f}) even to normal vision")

    print("\n-- separability under colour blindness --")
    any_bad = False
    for kind in CVD:
        sims = [simulate(rgb, kind) for rgb in rgbs]
        bad = []
        for i in range(len(sims)):
            for j in range(i + 1, len(sims)):
                d = distance(sims[i], sims[j])
                base = distance(rgbs[i], rgbs[j]) or 1e-9
                # Two signals, either is enough: the pair is close in absolute
                # terms, or it COLLAPSED relative to how separable it was to
                # normal vision. Thresholds calibrated against known cases —
                # red/green falls 1.42 -> 0.87 under deuteranopia, while
                # blue/orange holds at 1.40 -> 1.36.
                if d < TOO_CLOSE or d / base < COLLAPSE:
                    bad.append((colours[i], colours[j], d))
        if bad:
            any_bad = True
            print(f"  {kind}:")
            for a, b, d in bad:
                print(f"    ! {a} and {b} collapse together (d={d:.2f})")
        else:
            print(f"  {kind}: ok")

    if any_bad:
        print("\n  Fix by not relying on hue alone: vary lightness as well as")
        print("  colour, direct-label the series, or use patterns/markers.")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    bg = "#ffffff"
    if "--bg" in args:
        i = args.index("--bg")
        bg = args[i + 1]
        del args[i:i + 2]
    if "--tab10" in args:
        args = TAB10
    if not args:
        print(__doc__)
        sys.exit(2)
    main(args, bg)
