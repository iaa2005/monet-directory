#!/usr/bin/env python3
"""Show what a workbook actually contains before you read or edit it.

The trap this exists for: openpyxl gives you EITHER formulas or values, never
both, and which one you get is a constructor argument.

    load_workbook(path)                  -> '=C2/B2-1'   (the formula)
    load_workbook(path, data_only=True)  -> 0.056        (Excel's cached value)

And the cached value only exists if Excel itself opened and saved the file. A
workbook produced by a script has NO cached values, so `data_only=True` returns
None for every formula cell — which silently turns a report into a column of
blanks. This script reports both, so you can see which mode you need.

Usage:
    python inspect_xlsx.py book.xlsx
    python inspect_xlsx.py book.xlsx --sheet Revenue --rows 20
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import openpyxl
from openpyxl.utils import get_column_letter


def preview(ws, limit):
    for r, row in enumerate(ws.iter_rows(max_row=limit, values_only=True), 1):
        cells = ["" if v is None else str(v)[:18] for v in row[:8]]
        print(f"    {r:3d} | " + " | ".join(cells))


def main(path, sheet=None, rows=8):
    wb_f = openpyxl.load_workbook(path)                  # formulas
    try:
        wb_v = openpyxl.load_workbook(path, data_only=True)  # cached values
    except Exception:
        wb_v = None

    print(f"=== {path} ===")
    print(f"sheets: {wb_f.sheetnames}")

    names = [sheet] if sheet else wb_f.sheetnames
    for name in names:
        ws = wb_f[name]
        print(f"\n-- sheet {name!r} --")
        print(f"  dimensions: {ws.dimensions}  rows: {ws.max_row}  cols: {ws.max_column}")
        if ws.freeze_panes:
            print(f"  freeze panes: {ws.freeze_panes}")
        if ws.merged_cells.ranges:
            print(f"  merged ranges: {[str(r) for r in ws.merged_cells.ranges][:8]}")
            print("    (a merged range keeps its value in the TOP-LEFT cell;")
            print("     every other cell in the range reads as None)")

        formulas = []
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    formulas.append((c.coordinate, c.value))
        if formulas:
            print(f"  formula cells: {len(formulas)}")
            for coord, f in formulas[:6]:
                cached = None
                if wb_v is not None:
                    cached = wb_v[name][coord].value
                mark = "  <- NO cached value" if cached is None else ""
                print(f"    {coord}: {f[:40]!r} -> cached={cached!r}{mark}")
            if any(wb_v is None or wb_v[name][c].value is None for c, _ in formulas[:6]):
                print("    ! This file has formulas with no cached results, so")
                print("      data_only=True yields None. Either compute the numbers")
                print("      in Python, or have the user open and save it in Excel.")

        # Column types tell you whether a "number" column is really text.
        print("  column types (first 50 rows):")
        for ci in range(1, min(ws.max_column, 8) + 1):
            kinds = set()
            for ri in range(1, min(ws.max_row, 50) + 1):
                v = ws.cell(row=ri, column=ci).value
                if v is not None:
                    kinds.add(type(v).__name__)
            head = ws.cell(row=1, column=ci).value
            print(f"    {get_column_letter(ci)} {str(head)[:18]!r:22} {sorted(kinds)}")

        print("  preview:")
        preview(ws, rows)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    a = sys.argv
    sheet = a[a.index("--sheet") + 1] if "--sheet" in a else None
    rows = int(a[a.index("--rows") + 1]) if "--rows" in a else 8
    main(a[1], sheet, rows)
