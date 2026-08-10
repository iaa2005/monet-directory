# xlsx reference

Open this when SKILL.md points here.

## Number formats

The format string decides whether a file is usable, not how it looks. A number
stored as text sorts alphabetically, breaks filters, and silently excludes
itself from `SUM`.

| Want | `number_format` | Store |
| --- | --- | --- |
| Money | `'#,##0.00'` | `1234.5` |
| Money with currency | `'#,##0.00 ₽'` | `1234.5` |
| Percent | `'0.0%'` | `0.125` — **not** `12.5` |
| Thousands | `'# ##0'` (space) | `1234` |
| Date | `'dd.mm.yyyy'` | `datetime.date(2026, 5, 1)` |
| Date + time | `'dd.mm.yyyy hh:mm'` | `datetime.datetime(...)` |
| Duration over 24h | `'[h]:mm'` | `timedelta` as days float |
| Negative in red | `'#,##0.00;[Red]-#,##0.00'` | `-5.0` |
| Hide zeros | `'#,##0.00;-#,##0.00;""'` | `0` |

The percent trap catches people constantly: Excel multiplies by 100 for
display, so writing `12.5` with `'0.0%'` shows **1250.0%**.

```python
from datetime import date
ws['A2'] = date(2026, 5, 1)
ws['A2'].number_format = 'dd.mm.yyyy'
```

## Conditional formatting

```python
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule
from openpyxl.styles import PatternFill, Font

ws.conditional_formatting.add(
    'D2:D100',
    CellIsRule(operator='lessThan', formula=['0'],
               fill=PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid'),
               font=Font(color='9C0006')))

ws.conditional_formatting.add(
    'B2:B100',
    ColorScaleRule(start_type='min', start_color='FFF8696B',
                   mid_type='percentile', mid_value=50, mid_color='FFFFEB84',
                   end_type='max', end_color='FF63BE7B'))

ws.conditional_formatting.add('C2:C100', DataBarRule(start_type='min', end_type='max', color='638EC6'))
```

The range is a string and it is NOT validated — a typo means the rule silently
applies nowhere. Check it against `ws.max_row` after writing.

## Data validation (dropdowns)

```python
from openpyxl.worksheet.datavalidation import DataValidation

dv = DataValidation(type='list', formula1='"North,South,East,West"', allow_blank=True)
dv.error = 'Pick a region from the list'
dv.errorTitle = 'Invalid region'
ws.add_data_validation(dv)
dv.add('A2:A100')
```

An inline list must be a quoted, comma-separated string — and Excel caps that
string at 255 characters. For longer lists put the values in a range and use
`formula1='=Lists!$A$1:$A$50'`.

## Formulas across sheets

```python
ws['B2'] = "='Raw data'!B2 * 1.2"
```

Quote a sheet name containing a space. openpyxl does not evaluate anything —
the cell shows the value only after Excel opens the file. If the user needs the
number, compute it in Python (see the `data-analysis` skill) and write the
result, optionally keeping the formula in a neighbouring column for audit.

## Freezing, grouping, printing

```python
ws.freeze_panes = 'B2'              # freezes row 1 AND column A
ws.auto_filter.ref = ws.dimensions  # header filter dropdowns
ws.column_dimensions.group('D', 'F', hidden=True)

ws.print_area = 'A1:F50'
ws.page_setup.orientation = 'landscape'
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = '1:1'         # repeat the header on every printed page
```

`freeze_panes` freezes everything ABOVE and LEFT of the given cell — `'A2'` is
the common case (header row only).

## Column width and row height

```python
ws.column_dimensions['A'].width = 18     # ~characters, not pixels
ws.row_dimensions[1].height = 24
```

There is no autofit. Approximate it from the content:

```python
for col in ws.columns:
    letter = col[0].column_letter
    longest = max((len(str(c.value)) for c in col if c.value is not None), default=0)
    ws.column_dimensions[letter].width = min(max(longest + 2, 8), 60)
```

## Styling a header row

```python
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

thin = Side(style='thin', color='D0D0D0')
for c in ws[1]:
    c.font = Font(bold=True, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor='4472C4')
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    c.border = Border(bottom=thin)
```

Styles are per cell. Assigning to `ws['A1':'D1']` does not work — loop.

## Multiple sheets

```python
ws2 = wb.create_sheet('Raw data')
wb.move_sheet('Raw data', offset=-1)
del wb['Sheet']                  # remove the default empty one
wb.active = wb.sheetnames.index('Revenue')
```

## Images

```python
from openpyxl.drawing.image import Image
img = Image('chart.png')
img.width, img.height = 640, 360      # pixels
ws.add_image(img, 'F2')
```

The file must still exist when `wb.save()` runs — openpyxl reads it at save
time, not when you call `add_image`.

## Reading big files

```python
wb = openpyxl.load_workbook('big.xlsx', read_only=True, data_only=True)
for row in wb['Data'].iter_rows(values_only=True):
    ...
```

In read-only mode cells have no styles and `ws.max_row` may be `None` until the
sheet is traversed. Writing large output uses the mirror mode:

```python
wb = openpyxl.Workbook(write_only=True)
ws = wb.create_sheet('Data')
ws.append(['a', 'b'])          # rows only, no random access
```

## What is NOT round-tripped

Opening and re-saving a workbook can silently drop: pivot tables, charts made
by Excel (as opposed to ones you add), macros (`.xlsm` VBA), slicers, comments
in some versions, and complex conditional-formatting rules.

If the source has any of these, do not edit it in place. Say so, and either
write a new file or ask the user to apply the change themselves.
