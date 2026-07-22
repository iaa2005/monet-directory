---
name: xlsx
description: Use when creating, editing or analysing Excel workbooks (.xlsx) — reports with formulas, multi-sheet models, formatted tables, charts, or reading data out of a spreadsheet.
---

`openpyxl` works in every engine and installs on import. For heavy analysis
read with pandas, but write final formatting with openpyxl.

## Which engine am I in?

Read the first line of the RunPython tool description:

- **PYODIDE** — Python in WebAssembly. Pure-Python packages install on import;
  no subprocess, no system binaries.
- **LOCAL SUBPROCESS** — the user's real Python. Everything works, including
  system tools — check with `shutil.which(...)` before relying on one.
- **PODMAN CONTAINER** — isolated container with python3, nodejs and tectonic.

Files persist between RunPython calls in the same chat, so build in steps and
inspect as you go rather than writing one long script.

## Reading

```python
import openpyxl
wb = openpyxl.load_workbook('data.xlsx', data_only=True)
print(wb.sheetnames)
ws = wb['Sheet1']
print(ws.dimensions, ws.max_row, ws.max_column)
for row in ws.iter_rows(min_row=1, max_row=5, values_only=True):
    print(row)
```

`data_only=True` returns the last VALUE Excel calculated; `data_only=False`
returns the FORMULA. A file written by a script and never opened in Excel has no
cached values — `data_only=True` then yields `None` for every formula cell. This
surprises people constantly; check which one you need.

## Writing

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = Workbook()
ws = wb.active
ws.title = 'Revenue'

headers = ['Region', 'Q3', 'Q4', 'Growth']
ws.append(headers)
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor='4472C4')
    c.alignment = Alignment(horizontal='center')

ws.append(['North', 23771, 25104, '=C2/B2-1'])
ws['D2'].number_format = '0.0%'
for col, w in zip('ABCD', (14, 12, 12, 10)):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'A2'
wb.save('report.xlsx')
```

Write formulas as strings starting with `=`. openpyxl does NOT evaluate them —
the value appears when Excel opens the file. If the user needs the number
itself, compute it in Python and write the number.

## Number formats matter

A date written as a string sorts alphabetically and breaks filters. Write real
`datetime` objects and set `number_format`. Money: `'#,##0.00'`. Percent:
`'0.0%'` — and store `0.12`, not `12`, or Excel shows 1200%.

## Charts

```python
from openpyxl.chart import BarChart, Reference
ch = BarChart()
ch.title = 'Revenue by region'
data = Reference(ws, min_col=2, max_col=3, min_row=1, max_row=ws.max_row)
cats = Reference(ws, min_col=1, min_row=2, max_row=ws.max_row)
ch.add_data(data, titles_from_data=True)
ch.set_categories(cats)
ws.add_chart(ch, 'F2')
```

## Large data

Above ~50k rows use `Workbook(write_only=True)` and append rows — the normal
mode holds every cell in memory. To READ a big file use
`load_workbook(read_only=True)`.

## Limits

Pivot tables, macros and conditional-formatting rules beyond the basics are not
round-tripped: opening and re-saving a workbook that contains them can drop
them. If the source has pivots or VBA, say so before editing it in place.

## Verify before claiming success

A file that exists is not a file that is correct. After writing one, reopen it
and check the content, not just the size:

```python
import os
p = 'report.xlsx'
assert os.path.exists(p) and os.path.getsize(p) > 1000, 'file missing or trivial'
print('OK', os.path.getsize(p), 'bytes')
```

If generation failed, report the real error. Never quietly deliver a different
format than the one asked for — say what happened and offer the fallback.
