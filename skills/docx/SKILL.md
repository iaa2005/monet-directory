---
name: docx
description: Use when creating, editing or extracting from Word documents (.docx) — reports, letters, contracts, templates, or pulling text and tables out of one.
---

`python-docx` works in every engine and installs on import.

## Which engine am I in?

Read the first line of the RunPython tool description:

- **PYODIDE** — Python in WebAssembly. Pure-Python packages install on import;
  no subprocess, no system binaries.
- **LOCAL SUBPROCESS** — the user's real Python. Everything works, including
  system tools — check with `shutil.which(...)` before relying on one.
- **PODMAN CONTAINER** — isolated container with python3, nodejs and tectonic.

Files persist between RunPython calls in the same chat, so build in steps and
inspect as you go rather than writing one long script.

## Creating a document

Build structure with real styles, never with manual formatting. A heading made
by bolding large text is invisible to the navigation pane, to a table of
contents and to a screen reader.

```python
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()
doc.add_heading('Quarterly report', level=0)   # title
doc.add_heading('Revenue', level=1)
p = doc.add_paragraph('Revenue grew ')
p.add_run('12%').bold = True
p.add_run(' year over year.')

t = doc.add_table(rows=1, cols=3)
t.style = 'Light Grid Accent 1'
for c, h in zip(t.rows[0].cells, ['Region', 'Q3', 'Q4']):
    c.text = h
for row in [('North', '23 771', '25 104')]:
    cells = t.add_row().cells
    for c, v in zip(cells, row):
        c.text = v

doc.save('report.docx')
```

## Editing an existing document

Read it first and print the structure before changing anything — paragraph
indices shift as soon as you insert.

```python
doc = Document('input.docx')
for i, p in enumerate(doc.paragraphs[:40]):
    print(i, repr(p.style.name), p.text[:70])
```

To replace text while keeping formatting, edit the RUN, not the paragraph:
setting `paragraph.text` destroys every run and with it all inline formatting.

```python
for p in doc.paragraphs:
    for r in p.runs:
        if 'OLD' in r.text:
            r.text = r.text.replace('OLD', 'NEW')
```

## Extracting content

```python
doc = Document('input.docx')
text = '\n'.join(p.text for p in doc.paragraphs if p.text.strip())
tables = [[[c.text for c in row.cells] for row in t.rows] for t in doc.tables]
```

Text inside tables is NOT in `doc.paragraphs` — read `doc.tables` separately or
you will silently lose it. Headers and footers live in `section.header` /
`section.footer`.

## Limits — say these instead of pretending

- A table of contents field cannot be recomputed by python-docx. You can insert
  the field, but it renders as empty until the user opens the file and updates
  it (Ctrl+A, F9 in Word). Tell them that.
- Tracked changes and comments are not exposed by the library.
- Page numbers and page breaks are decided by Word's layout engine, not by you —
  you cannot know the final page count.

## Images

```python
doc.add_picture('chart.png', width=Cm(15))
```

The file must be in the working directory — generate it in a previous
RunPython call, it persists.

## Verify before claiming success

A file that exists is not a file that is correct. After writing one, reopen it
and check the content, not just the size:

```python
import os
p = 'out.docx'
assert os.path.exists(p) and os.path.getsize(p) > 1000, 'file missing or trivial'
print('OK', os.path.getsize(p), 'bytes')
```

If generation failed, report the real error. Never quietly deliver a different
format than the one asked for — say what happened and offer the fallback.
