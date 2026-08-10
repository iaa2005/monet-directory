# pdf reference

Open this when SKILL.md points here.

## Which library for which job

| Job | Use | Note |
| --- | --- | --- |
| Read text, merge, split, rotate, forms | `pypdf` | pure Python, works everywhere |
| Tables, word positions, layout | `pdfplumber` | slower, much more precise |
| Render a page to an image, edit content | `pymupdf` (`fitz`) | native — may be absent in Pyodide |
| Create from scratch | `fpdf2` or LaTeX | see SKILL.md |

Check availability before relying on one:

```python
import importlib
have = {m: importlib.util.find_spec(m) is not None
        for m in ('pypdf', 'pdfplumber', 'fitz', 'fpdf')}
print(have)
```

## Writing text onto a flat PDF (no form fields)

There is no "add text" API in pypdf. Draw the text on a blank page and merge it
underneath/over the original — this is how stamps, watermarks and filled flat
forms are done.

```python
from io import BytesIO
import pypdf
from reportlab.pdfgen import canvas          # or fpdf2, see below

base = pypdf.PdfReader('form.pdf')
page = base.pages[0]
w, h = float(page.mediabox.width), float(page.mediabox.height)

buf = BytesIO()
c = canvas.Canvas(buf, pagesize=(w, h))
c.setFont('Helvetica', 11)
c.drawString(140, h - 120, 'Aleksandr')       # PDF origin is BOTTOM-left
c.save()
buf.seek(0)

overlay = pypdf.PdfReader(buf).pages[0]
page.merge_page(overlay)

out = pypdf.PdfWriter()
out.add_page(page)
out.write('stamped.pdf')
```

The coordinate origin is the **bottom-left** corner, in points (72 per inch).
A y-coordinate measured from the top must be converted: `y_pdf = height - y_top`.

**If reportlab is missing** (it often is — check first), pymupdf does the same
job in three lines and uses a **top-left** origin, so no conversion is needed:

```python
import fitz
doc = fitz.open('form.pdf')
doc[0].insert_text((140, 120), 'Aleksandr', fontsize=11)   # y from the TOP
doc.save('stamped.pdf')
```

Mind the origin difference: reportlab measures y from the bottom, pymupdf and
pdfplumber from the top. Mixing them up puts the text off the page, which is the
most common reason an overlay "does nothing".

For Cyrillic with reportlab, register a Unicode TTF first:

```python
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('DejaVu', 'DejaVuSans.ttf'))
c.setFont('DejaVu', 11)
```

## Finding where to put it

Guessing coordinates wastes turns. Locate the anchor text instead:

```python
import pdfplumber
with pdfplumber.open('form.pdf') as pdf:
    p = pdf.pages[0]
    for w in p.extract_words():
        if w['text'].startswith('Name'):
            print(w)   # {'text','x0','x1','top','bottom',...}
```

`top` is measured from the TOP in pdfplumber, while reportlab draws from the
bottom — convert with `y_pdf = page.height - word['top']`.

## Tables

```python
import pdfplumber
with pdfplumber.open('report.pdf') as pdf:
    for t in pdf.pages[0].extract_tables():
        for row in t:
            print(row)
```

When a table has no ruling lines, the default strategy finds nothing. Switch to
text alignment:

```python
settings = {'vertical_strategy': 'text', 'horizontal_strategy': 'text'}
tables = page.extract_tables(settings)
```

Always print the parsed rows before computing on them. Silently shifted columns
produce a confident wrong answer, which is worse than a crash.

## Watermarks

```python
w = pypdf.PdfWriter(clone_from='in.pdf')
stamp = pypdf.PdfReader('watermark.pdf').pages[0]
for page in w.pages:
    page.merge_page(stamp)          # over the content
    # page.merge_transformed_page(stamp, ...) to position/scale it
w.write('out.pdf')
```

A watermark merged this way is **not** security — anyone can remove it. Say so
if the user's intent is protection.

## Rendering pages to images

For visual checks, OCR input, or embedding a page in a document:

```python
import fitz
doc = fitz.open('in.pdf')
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=150)
    pix.save(f'page{i}.png')
```

150 dpi is enough to read; 300 for OCR. This needs pymupdf, which is native —
in Pyodide it is usually unavailable, so check first and say so rather than
failing mysteriously.

## Metadata

```python
w = pypdf.PdfWriter(clone_from='in.pdf')
w.add_metadata({'/Title': 'Quarterly report', '/Author': 'Monet'})
w.write('out.pdf')
```

Metadata often carries the original author, software and timestamps. Before
sending a document onward, check what is in there:

```python
print(pypdf.PdfReader('in.pdf').metadata)
```

## Page boxes and rotation

```python
page.mediabox            # the physical page
page.cropbox             # what a viewer displays
page.rotate(90)          # multiples of 90 only
```

Rotation is a display attribute, not a transform of the content: text extracted
from a rotated page comes out in the ORIGINAL orientation, and coordinates
still refer to the unrotated page. This surprises people writing overlays.

## Encryption and permissions

```python
w.encrypt(user_password='open-me', owner_password='edit-me',
          permissions_flags=pypdf.constants.UserAccessPermissions.PRINT)
```

Opening an encrypted file for reading:

```python
r = pypdf.PdfReader('locked.pdf')
if r.is_encrypted:
    r.decrypt('')        # an empty user password is common
```

Never guess or brute-force a password, never invent one for the user, and never
write a password into the chat or a file.

## Compression

```python
w = pypdf.PdfWriter(clone_from='big.pdf')
for page in w.pages:
    page.compress_content_streams()      # CPU-heavy, lossless
w.write('smaller.pdf')
```

Most of the size in a scanned PDF is images; content-stream compression barely
touches it. Re-encoding the images is the real lever and needs pymupdf.
