#!/usr/bin/env python3
"""Render a chart with the defaults that make it readable, from a CSV.

matplotlib's defaults are for exploration, not for a report: unsorted bars, a
legend the eye has to travel to, chartjunk spines, a colour cycle that collapses
under colour blindness, and — on a horizontal bar chart — a value axis that does
not start at zero.

This applies the rules the skill states, so they are actually applied rather
than merely written down:
  - bar axes start at zero (a truncated bar axis misrepresents the difference)
  - bars sorted by value unless the category order carries meaning (--keep-order)
  - top/right spines removed, y-grid only
  - direct labels on bars instead of a legend
  - a colour-blind-safe default palette
  - a font with Cyrillic glyphs

Usage:
    python make_chart.py data.csv --x region --y revenue --kind bar -o out.png
    python make_chart.py data.csv --x month --y sales --kind line --keep-order
    python make_chart.py data.csv --x price --y units --kind scatter
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import csv

import matplotlib
matplotlib.use("Agg")           # no display in any sandbox engine
import matplotlib.pyplot as plt

# Okabe–Ito: designed to stay distinguishable under all common colour-blindness
# types. Verify any change with check_palette.py.
PALETTE = ["#0072B2", "#E69F00", "#009E73", "#CC79A7",
           "#56B4E9", "#D55E00", "#F0E442", "#000000"]


def load(path, xcol, ycol):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("no rows in the file")
    for c in (xcol, ycol):
        if c not in rows[0]:
            raise SystemExit(f"column {c!r} not found. Available: {list(rows[0])}")
    xs, ys, skipped = [], [], 0
    for r in rows:
        raw = (r[ycol] or "").strip().replace(" ", "").replace(" ", "").replace(",", ".")
        try:
            ys.append(float(raw))
            xs.append(r[xcol])
        except ValueError:
            skipped += 1
    if skipped:
        print(f"  ! {skipped} row(s) had a non-numeric {ycol!r} and were skipped")
    if not ys:
        raise SystemExit(f"no numeric values in {ycol!r}")
    return xs, ys


def aggregate(xs, ys):
    """Sum duplicates — a raw export usually has many rows per category."""
    out = {}
    for x, y in zip(xs, ys):
        out[x] = out.get(x, 0) + y
    return list(out.keys()), list(out.values())


def main(path, xcol, ycol, kind, out, title, ylabel, keep_order):
    xs, ys = load(path, xcol, ycol)

    if kind in ("bar", "barh"):
        xs, ys = aggregate(xs, ys)
        if not keep_order:
            pairs = sorted(zip(xs, ys), key=lambda p: p[1], reverse=True)
            xs, ys = [p[0] for p in pairs], [p[1] for p in pairs]

    matplotlib.rcParams["font.family"] = "DejaVu Sans"   # has Cyrillic
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)

    if kind == "bar":
        bars = ax.bar(xs, ys, color=PALETTE[0])
        ax.set_ylim(0, max(ys) * 1.15)          # bar axes MUST start at zero
        for b, v in zip(bars, ys):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,.0f}".replace(",", " "),
                    ha="center", va="bottom", fontsize=9)
        ax.grid(axis="y", alpha=.3)
    elif kind == "barh":
        bars = ax.barh(xs, ys, color=PALETTE[0])
        ax.set_xlim(0, max(ys) * 1.15)
        ax.invert_yaxis()                        # largest at the top
        for b, v in zip(bars, ys):
            ax.text(v, b.get_y() + b.get_height() / 2, f" {v:,.0f}".replace(",", " "),
                    va="center", fontsize=9)
        ax.grid(axis="x", alpha=.3)
    elif kind == "line":
        ax.plot(xs, ys, color=PALETTE[0], linewidth=2, marker="o", markersize=4)
        ax.grid(axis="y", alpha=.3)
        if len(xs) > 12:
            ax.set_xticks(ax.get_xticks()[::max(1, len(xs) // 10)])
    elif kind == "scatter":
        # Both axes must be numeric here. Failing with a bare ValueError sends
        # the reader hunting through a traceback for what is really a wrong
        # column choice.
        try:
            xnum = [float(str(x).replace(" ", "").replace(",", ".")) for x in xs]
        except ValueError:
            raise SystemExit(
                f"scatter needs a NUMERIC x column, but {xcol!r} contains values "
                f"like {xs[0]!r}.\nUse --kind line for a time series, or --kind bar "
                f"for categories."
            )
        ax.scatter(xnum, ys, color=PALETTE[0], alpha=.7)
        ax.set_xlabel(xcol)
        ax.grid(alpha=.3)
    else:
        raise SystemExit(f"unknown kind {kind!r} (bar, barh, line, scatter)")

    ax.set_title(title or f"{ycol} by {xcol}", loc="left", fontsize=13, pad=12)
    ax.set_ylabel(ylabel or ycol)
    ax.spines[["top", "right"]].set_visible(False)
    if kind in ("bar", "line") and any(len(str(x)) > 8 for x in xs):
        plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

    fig.tight_layout()
    fig.savefig(out)
    print(f"{kind} chart with {len(ys)} point(s) -> {out}")

    # Verify it is a real image, not a 0-byte stub.
    import os
    size = os.path.getsize(out)
    if size < 5000:
        print(f"  ! only {size} bytes — the chart is probably empty")
    else:
        print(f"  {size} bytes. Now LOOK at it: overlapping labels and invisible "
              f"bars are only visible to the eye.")


if __name__ == "__main__":
    a = sys.argv
    if len(a) < 2 or "--x" not in a or "--y" not in a:
        print(__doc__)
        sys.exit(2)
    get = lambda flag, default=None: a[a.index(flag) + 1] if flag in a else default
    main(a[1], get("--x"), get("--y"), get("--kind", "bar"),
         get("-o", "chart.png"), get("--title"), get("--ylabel"),
         "--keep-order" in a)
