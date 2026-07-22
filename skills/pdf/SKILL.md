---
name: pdf
description: Use when reading, creating, merging, splitting or filling PDFs — extracting text or tables, combining files, rotating or watermarking pages, filling forms, or producing a PDF report.
---

## Which engine am I in?

Read the first line of the RunPython tool description:

- **PYODIDE** — Python in WebAssembly. Pure-Python packages install on import;
  no subprocess, no system binaries.
- **LOCAL SUBPROCESS** — the user's real Python. Everything works, including
  system tools — check with `shutil.which(...)` before relying on one.
- **PODMAN CONTAINER** — isolated container with python3, nodejs and tectonic.

Files persist between RunPython calls in the same chat, so build in steps and
inspect as you go rather than writing one long script.

## Creating a PDF

- **PYODIDE** — use `fpdf2` (installs on import). Its core fonts are Latin-1
  only: for Cyrillic or any non-Latin text you MUST embed a Unicode TTF, or the
  text silently turns into garbage.

```python
from fpdf import FPDF
pdf = FPDF()
pdf.add_font('DejaVu', '', 'DejaVuSans.ttf')   # ship/download the TTF first
pdf.set_font('DejaVu', size=12)
pdf.add_page()
pdf.multi_cell(0, 8, 'Отчёт за квартал')
pdf.output('report.pdf')
```

- **LOCAL SUBPROCESS** — check for LaTeX first (`shutil.which('pdflatex')`,
  `'xelatex'`, `'tectonic'`). If present, write `.tex` and run it TWICE (the
  second pass resolves references and the table of contents). If absent, fall
  back to fpdf2 and say that LaTeX was not found.
- **PODMAN** — `subprocess.run(['tectonic', 'report.tex'])`; tectonic fetches
  missing TeX packages itself on first run.

When the user wants something editable, also produce the `.tex` as an artifact —
the app previews it with highlighting.

## Extracting text

```python
import pypdf
r = pypdf.PdfReader('input.pdf')
print(len(r.pages))
text = '\n'.join(p.extract_text() or '' for p in r.pages)
```

If `extract_text()` returns empty or near-empty, the PDF is a SCAN — the pages
are images. No text layer exists to extract. Say so and offer OCR rather than
returning an empty result as if the document were blank.

## Tables

`extract_text()` flattens tables into ragged lines. For real tables use
`pdfplumber` (`page.extract_tables()`) where available. Always show the user a
sample of what you parsed before computing on it — silent column misalignment
is the classic failure here.

## Merging, splitting, rotating

```python
w = pypdf.PdfWriter()
for f in ['a.pdf', 'b.pdf']:
    w.append(f)
w.write('merged.pdf')

r = pypdf.PdfReader('in.pdf')
w = pypdf.PdfWriter()
for p in r.pages[2:5]:
    w.add_page(p)
w.write('pages3-5.pdf')

page.rotate(90)
```

## Forms

```python
r = pypdf.PdfReader('form.pdf')
print(r.get_fields().keys())          # inspect BEFORE filling
w = pypdf.PdfWriter(clone_from='form.pdf')
w.update_page_form_field_values(w.pages[0], {'name': 'Aleksandr'})
w.set_need_appearances_writer(True)   # or fields render blank in some viewers
w.write('filled.pdf')
```

## Encryption

`w.encrypt(user_password=...)` protects a file. Never invent a password or put
one in a place the user did not ask for — and never write a password into the
chat.

## Verify before claiming success

A file that exists is not a file that is correct. After writing one, reopen it
and check the content, not just the size:

```python
import os
p = 'report.pdf'
assert os.path.exists(p) and os.path.getsize(p) > 1000, 'file missing or trivial'
print('OK', os.path.getsize(p), 'bytes')
```

If generation failed, report the real error. Never quietly deliver a different
format than the one asked for — say what happened and offer the fallback.
