#!/usr/bin/env python3
"""Read a sheet into clean rows, handling the things that break naive reads.

Three of them, all common in real spreadsheets:

  1. **Merged cells.** Only the top-left cell of a merged range holds the value;
     every other cell reads as None. A report with merged category headers
     therefore comes out full of blanks. This fills them forward.
  2. **The header is not row 1.** Real files start with a title, a blank row,
     maybe a logo. This finds the first row that looks like a header (mostly
     text, mostly non-empty) instead of assuming row 1.
  3. **Trailing junk.** `max_row` counts rows that once held formatting, so a
     sheet with 12 rows of data can report 1048576. Rows that are entirely
     empty are dropped.

Outputs CSV (default) or JSON.

Usage:
    python extract_xlsx.py book.xlsx                       # first sheet, CSV
    python extract_xlsx.py book.xlsx --sheet Revenue --json
    python extract_xlsx.py book.xlsx --header-row 3        # force the header
"""
import csv
import json
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import openpyxl


def unmerge_values(ws):
    """Grid of values with merged ranges filled from their top-left cell."""
    grid = [[c.value for c in row] for row in ws.iter_rows()]
    for rng in ws.merged_cells.ranges:
        top = ws.cell(row=rng.min_row, column=rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                if r - 1 < len(grid) and c - 1 < len(grid[r - 1]):
                    grid[r - 1][c - 1] = top
    return grid


def guess_header(grid, limit=15):
    """First row that looks like a header: mostly filled, mostly text."""
    best, best_score = 0, -1.0
    for i, row in enumerate(grid[:limit]):
        filled = [v for v in row if v is not None and str(v).strip()]
        if len(filled) < 2:
            continue
        texty = sum(1 for v in filled if isinstance(v, str))
        score = len(filled) + texty / max(len(filled), 1)
        if score > best_score:
            best, best_score = i, score
    return best


def main(path, sheet=None, as_json=False, header_row=None):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb[wb.sheetnames[0]]

    raw = unmerge_values(ws)
    # Drop rows that are completely empty — max_row over-reports badly. Keep
    # each row's ORIGINAL 1-based number: reporting a position in the compacted
    # list would send the user to the wrong row of their file, and --header-row
    # takes the real one.
    kept = [
        (n, r) for n, r in enumerate(raw, 1)
        if any(v is not None and str(v).strip() for v in r)
    ]
    if not kept:
        print("sheet is empty", file=sys.stderr)
        return

    if header_row:
        hi = next((i for i, (n, _) in enumerate(kept) if n == header_row), None)
        if hi is None:
            print(f"row {header_row} is empty or out of range", file=sys.stderr)
            return
    else:
        hi = guess_header([r for _, r in kept])

    grid = [r for _, r in kept]
    headers = [
        (str(v).strip() if v is not None else f"col{i+1}")
        for i, v in enumerate(grid[hi])
    ]
    rows = grid[hi + 1:]
    header_file_row = kept[hi][0]

    # Trim trailing empty columns.
    width = max((i + 1 for i, h in enumerate(headers) if h and not h.startswith("col")),
                default=len(headers))
    headers = headers[:width]
    rows = [r[:width] for r in rows]

    if header_row is None:
        print(f"# header detected on row {header_file_row}: {headers}", file=sys.stderr)

    if as_json:
        out = [
            {h: (v if not hasattr(v, "isoformat") else v.isoformat())
             for h, v in zip(headers, r)}
            for r in rows
        ]
        print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    else:
        w = csv.writer(sys.stdout, lineterminator="\n")
        w.writerow(headers)
        for r in rows:
            w.writerow(["" if v is None else v for v in r])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    a = sys.argv
    main(
        a[1],
        a[a.index("--sheet") + 1] if "--sheet" in a else None,
        "--json" in a,
        int(a[a.index("--header-row") + 1]) if "--header-row" in a else None,
    )
