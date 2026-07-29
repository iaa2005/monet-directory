#!/usr/bin/env python3
"""Profile a dataset before analysing it, so the answer is not built on sand.

Every wrong analysis starts the same way: an aggregate computed over a column
that isn't what it looks like. This prints the things that decide whether a
number can be trusted —

  - dtypes, with a warning when a numeric-looking column is stored as text
    (one stray "n/a" and every sum is wrong or raises)
  - missing values per column
  - duplicate rows
  - constant columns (no information, often a broken export)
  - high-cardinality text columns (an id, not a category)
  - outliers by IQR, which in real data are usually data-entry errors

Usage:
    python profile_data.py sales.csv
    python profile_data.py book.xlsx --sheet Revenue
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd


def load(path, sheet=None):
    if path.lower().endswith((".xlsx", ".xlsm")):
        return pd.read_excel(path, sheet_name=sheet or 0)
    if path.lower().endswith(".json"):
        return pd.read_json(path)
    # Let pandas sniff the separator: European exports often use ';'
    return pd.read_csv(path, sep=None, engine="python")


def main(path, sheet=None):
    df = load(path, sheet)
    print(f"=== {path} ===")
    print(f"rows: {len(df)}  columns: {len(df.columns)}")

    print("\n-- columns --")
    for c in df.columns:
        s = df[c]
        nulls = s.isna().sum()
        uniq = s.nunique(dropna=True)
        print(f"  {str(c)[:24]:26} {str(s.dtype):10} "
              f"nulls={nulls:<6} unique={uniq}")

    # A column of numbers stored as text is the most common silent breakage.
    print("\n-- type warnings --")
    warned = False
    def is_texty(series):
        # pandas >= 3 gives string columns dtype 'str', older ones 'object'.
        # Testing == object alone silently disables this whole check.
        return pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)

    for c in df.columns:
        s = df[c]
        if is_texty(s):
            sample = s.dropna().astype(str).head(200)
            if len(sample) == 0:
                continue
            numericish = pd.to_numeric(sample, errors="coerce").notna().mean()
            if numericish > 0.8:
                bad = sample[pd.to_numeric(sample, errors="coerce").isna()]
                print(f"  ! {c!r} looks numeric but is TEXT "
                      f"({numericish:.0%} parse). Offenders: {list(bad.unique()[:5])}")
                print(f"    fix: df[{c!r}] = pd.to_numeric(df[{c!r}], errors='coerce')")
                warned = True
            elif pd.to_datetime(sample, errors="coerce", format="mixed").notna().mean() > 0.8:
                print(f"  ! {c!r} looks like dates but is TEXT — "
                      f"pd.to_datetime(..., errors='coerce')")
                warned = True
    if not warned:
        print("  (none)")

    dupes = df.duplicated().sum()
    const = [c for c in df.columns if df[c].nunique(dropna=False) <= 1]
    idlike = [c for c in df.columns
              if is_texty(df[c]) and df[c].nunique() > 0.9 * len(df) > 0]
    print("\n-- structure --")
    print(f"  duplicate rows: {dupes}")
    print(f"  constant columns: {const or '(none)'}")
    print(f"  id-like text columns (not categories): {idlike or '(none)'}")

    num = df.select_dtypes("number")
    if len(num.columns):
        print("\n-- numeric summary --")
        print(num.describe().to_string())

        print("\n-- outliers (IQR x3) --")
        found = False
        for c in num.columns:
            s = df[c].dropna()
            if len(s) < 8:
                continue
            q1, q3 = s.quantile([.25, .75])
            iqr = q3 - q1
            if iqr == 0:
                continue
            odd = s[(s < q1 - 3 * iqr) | (s > q3 + 3 * iqr)]
            if len(odd):
                found = True
                print(f"  {c}: {len(odd)} value(s) far outside the range "
                      f"[{q1 - 3*iqr:.4g}, {q3 + 3*iqr:.4g}]")
                for i, v in odd.head(5).items():
                    print(f"    row {i}: {v!r}")
                print("    An outlier of this size is usually a data-entry error "
                      "(a misplaced decimal),")
                print("    not a discovery. Show the row, give both the raw and "
                      "corrected figure, and let")
                print("    the user decide — do not silently drop or 'fix' it.")
        if not found:
            print("  (none)")

    print("\n-- head --")
    print(df.head(5).to_string())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    a = sys.argv
    main(a[1], a[a.index("--sheet") + 1] if "--sheet" in a else None)
