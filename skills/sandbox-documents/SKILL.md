---
name: sandbox-documents
description: Generate polished documents (PDF, DOCX, XLSX, LaTeX) in the Home sandbox — picks the right toolchain for the active sandbox engine.
author: Monet
---

# Generating documents in the Home sandbox

The RunPython tool description states the ACTIVE sandbox engine. Choose the
toolchain accordingly — do not guess, and never fake an output format by
renaming a file.

## Which engine am I in?

Read the first line of the RunPython tool description:
- "PYODIDE" — Python in WebAssembly (no LaTeX, no subprocess, no pip CLI).
- "LOCAL SUBPROCESS" — the user's real Python on their machine.
- "PODMAN CONTAINER" — isolated container with python3, nodejs and tectonic.

## PDF

- PYODIDE: use **fpdf2** (installs automatically on import). For Cyrillic or
  other non-Latin text, embed a Unicode TTF (e.g. DejaVuSans) — fpdf2's core
  fonts are Latin-1 only.
- LOCAL SUBPROCESS: check for a local LaTeX first:
  \`shutil.which('pdflatex')\` (also try 'xelatex', 'tectonic'). If present:
  write report.tex, run it twice via subprocess, check the .pdf exists.
  If absent: fall back to fpdf2 and TELL the user LaTeX wasn't found.
- PODMAN: write report.tex, run \`subprocess.run(['tectonic', 'report.tex'])\`
  — tectonic downloads missing TeX packages automatically on first use.

## DOCX / XLSX / PPTX

python-docx / openpyxl / python-pptx work in EVERY engine (auto-installed).
Embed images by filename from the working directory (they persist between
runs). Update fields like a table of contents cannot be recomputed by
python-docx — say so instead of pretending.

## LaTeX sources

When the user wants an editable document, produce the .tex file itself as an
artifact too — the app previews .tex with syntax highlighting.

## Verify before claiming success

After generating, ALWAYS check the file exists and is non-trivial:

\`\`\`python
import os
assert os.path.exists('report.pdf') and os.path.getsize('report.pdf') > 1000
print('OK', os.path.getsize('report.pdf'), 'bytes')
\`\`\`

If generation failed, report the real error — do not silently deliver a
different format than requested. Offer the fallback explicitly.

## Deeper, per-format skills

This page picks the toolchain. For the format itself, the sibling skills carry
working scripts and the traps that matter:

- **docx** — inspecting a document before editing, replacing text across runs
  without destroying formatting, extracting tables/headers/footnotes
- **xlsx** — formulas vs cached values, merged cells, headers that are not row 1
- **pptx** — layout indices are not stable between templates
- **pdf** — scan detection, filling forms so the values are actually visible
- **charts** — palette contrast and colour-blind separability
