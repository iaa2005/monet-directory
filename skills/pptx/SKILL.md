---
name: pptx
description: Use when building or editing PowerPoint decks (.pptx) — slides, pitch decks, report presentations, speaker notes, or extracting text from an existing deck.
---

`python-pptx` works in every engine and installs on import.

## Which engine am I in?

Read the first line of the RunPython tool description:

- **PYODIDE** — Python in WebAssembly. Pure-Python packages install on import;
  no subprocess, no system binaries.
- **LOCAL SUBPROCESS** — the user's real Python. Everything works, including
  system tools — check with `shutil.which(...)` before relying on one.
- **PODMAN CONTAINER** — isolated container with python3, nodejs and tectonic.

Files persist between RunPython calls in the same chat, so build in steps and
inspect as you go rather than writing one long script.

## Layouts — use them

Every deck has layouts; placing text boxes by hand produces slides that look
wrong the moment the theme changes and are unreadable to accessibility tools.

```python
from pptx import Presentation
from pptx.util import Inches, Pt

prs = Presentation()               # or Presentation('template.pptx')
for i, l in enumerate(prs.slide_layouts):
    print(i, l.name)               # ALWAYS print these first
```

Standard layouts in the default template: 0 title, 1 title+content, 5 title
only, 6 blank.

```python
s = prs.slides.add_slide(prs.slide_layouts[1])
s.shapes.title.text = 'Revenue'
body = s.placeholders[1].text_frame
body.text = 'North leads at 23 771'
p = body.add_paragraph()
p.text = 'Growth 12% YoY'
p.level = 1
prs.save('deck.pptx')
```

## Using the user's template

If they supply a .pptx, open THAT file as the presentation rather than starting
from the default — this is what keeps their fonts, colours and master slides.
Never rebuild their branding by hand.

## Images and charts

```python
s.shapes.add_picture('chart.png', Inches(1), Inches(1.5), width=Inches(8))
```

Generate the chart image in an earlier RunPython call (see the `charts` skill);
files persist in the working directory.

## Speaker notes

```python
s.notes_slide.notes_text_frame.text = 'Mention the west outlier here.'
```

## Design rules that matter on a slide

One idea per slide. A slide is not a document — if the text needs a paragraph,
it belongs in the notes. Body text no smaller than 18pt; anything below is
unreadable from the back of a room. Prefer a chart to a table; prefer a table to
a list of numbers in prose.

## Extracting

```python
for i, s in enumerate(prs.slides):
    for sh in s.shapes:
        if sh.has_text_frame:
            print(i, sh.text_frame.text[:80])
```

## Limits

Slide transitions and animations are not supported by python-pptx. Charts
created as native PowerPoint objects can be added, but editing an existing
native chart's data is limited — for full control, render an image instead.

## Verify before claiming success

A file that exists is not a file that is correct. After writing one, reopen it
and check the content, not just the size:

```python
import os
p = 'deck.pptx'
assert os.path.exists(p) and os.path.getsize(p) > 1000, 'file missing or trivial'
print('OK', os.path.getsize(p), 'bytes')
```

If generation failed, report the real error. Never quietly deliver a different
format than the one asked for — say what happened and offer the fallback.
