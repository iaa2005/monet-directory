# docx reference

Open this when SKILL.md points here. Everything below is verified against
python-docx; where the library cannot do something, that is stated instead of
worked around with a fragile hack.

## Built-in style names

Passing a style name that does not exist raises `KeyError`, and the names differ
between templates. List what the document actually has before using one:

```python
for s in doc.styles:
    print(s.type, s.name)
```

Common paragraph styles in the default template: `Normal`, `Title`, `Subtitle`,
`Heading 1`…`Heading 9`, `Quote`, `Intense Quote`, `List Bullet`,
`List Number`, `Caption`, `No Spacing`.

Common table styles: `Table Grid`, `Light Shading`, `Light List`, `Light Grid`,
`Medium Shading 1`, and their `Accent 1`…`Accent 6` variants
(`Light Grid Accent 1`). A template from the user usually has its own — always
list them.

## Lists

There is no "make this a list" API; lists are styles:

```python
doc.add_paragraph('First', style='List Bullet')
doc.add_paragraph('Second', style='List Number')
```

Nesting is controlled by the paragraph indent, not by a level property:

```python
from docx.shared import Cm
p = doc.add_paragraph('Sub-item', style='List Bullet')
p.paragraph_format.left_indent = Cm(1.5)
```

Numbering restarts are a numbering-definition feature that python-docx does not
expose. If a document needs restarting numbered lists, build it from a template
that already contains them.

## Sections and page setup

```python
from docx.shared import Cm
from docx.enum.section import WD_ORIENT, WD_SECTION

s = doc.sections[0]
s.page_width, s.page_height = Cm(21), Cm(29.7)      # A4 portrait
s.left_margin = s.right_margin = Cm(2)
s.top_margin = s.bottom_margin = Cm(1.5)

land = doc.add_section(WD_SECTION.NEW_PAGE)
land.orientation = WD_ORIENT.LANDSCAPE
land.page_width, land.page_height = Cm(29.7), Cm(21)   # swap them YOURSELF
```

Setting `orientation` alone does **not** rotate the page — Word reads the
width/height. Swap both or the section stays portrait.

## Headers and footers

```python
h = doc.sections[0].header
h.paragraphs[0].text = 'Company — Quarterly report'

doc.sections[0].different_first_page_header_footer = True
doc.sections[0].first_page_header.paragraphs[0].text = ''
```

By default a new section inherits the previous one's header
(`header.is_linked_to_previous`). Set it to `False` before giving a section its
own.

Page numbers are a field. python-docx has no API for them; inserting one means
writing raw XML:

```python
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def add_page_number(paragraph):
    run = paragraph.add_run()
    for el, attr in (('w:fldChar', {'w:fldCharType': 'begin'}),
                     ('w:instrText', {'xml:space': 'preserve'}),
                     ('w:fldChar', {'w:fldCharType': 'end'})):
        e = OxmlElement(el)
        for k, v in attr.items():
            e.set(qn(k), v)
        if el == 'w:instrText':
            e.text = 'PAGE'
        run._r.append(e)
```

It renders once Word opens the file — you cannot know the number yourself.

## Tables

```python
t = doc.add_table(rows=2, cols=3)
t.style = 'Table Grid'
t.autofit = False
for row in t.rows:
    row.cells[0].width = Cm(6)      # set width on CELLS, not the column
```

Column width is stored per cell. Setting `table.columns[0].width` alone is
frequently ignored by Word; set every cell in the column.

Merging:

```python
a = t.cell(0, 0)
b = t.cell(0, 2)
a.merge(b)          # the merged cell keeps a's text; b's text is discarded
```

Cell shading needs raw XML:

```python
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def shade(cell, hex_colour):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), hex_colour)   # 'D9E2F3', no leading '#'
    tcPr.append(shd)
```

Vertical alignment:

```python
from docx.enum.table import WD_ALIGN_VERTICAL
cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
```

## Fonts and colour

```python
from docx.shared import Pt, RGBColor

r = p.add_run('text')
r.font.size = Pt(11)
r.font.name = 'Calibri'
r.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
```

For Cyrillic (and any non-Latin script) the East Asian font attribute must be
set too, or Word substitutes a different face:

```python
from docx.oxml.ns import qn
r.font.name = 'Times New Roman'
r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
```

To change the whole document, edit the `Normal` style once rather than every
run:

```python
doc.styles['Normal'].font.name = 'Calibri'
doc.styles['Normal'].font.size = Pt(11)
```

## Paragraph formatting

```python
from docx.enum.text import WD_ALIGN_PARAGRAPH
pf = p.paragraph_format
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.space_after = Pt(6)
pf.line_spacing = 1.15
pf.keep_with_next = True        # keeps a heading with its paragraph
pf.page_break_before = True
```

## Images

```python
from docx.shared import Cm
doc.add_picture('chart.png', width=Cm(15))     # height scales proportionally
```

Give width **or** height, not both, unless distorting is intended. The file must
be in the working directory. To centre an image, centre the paragraph it
created: `doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER`.

## Hyperlinks

No API; raw XML again:

```python
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), r_id)
    run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    style = OxmlElement('w:rStyle')
    style.set(qn('w:val'), 'Hyperlink')
    rPr.append(style)
    run.append(rPr)
    t = OxmlElement('w:t')
    t.text = text
    run.append(t)
    link.append(run)
    paragraph._p.append(link)
```

## Table of contents

Insert the field; it renders empty until Word updates it:

```python
def add_toc(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement('w:fldChar'); begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve')
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    sep = OxmlElement('w:fldChar'); sep.set(qn('w:fldCharType'), 'separate')
    end = OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'), 'end')
    for e in (begin, instr, sep, end):
        run._r.append(e)
```

Always tell the user: open the file and press Ctrl+A then F9.

## Reading values python-docx does not surface

Core properties are available:

```python
cp = doc.core_properties
print(cp.author, cp.created, cp.modified, cp.title)
```

Comments, tracked changes and embedded objects are not. A .docx is a zip — for
those, read the XML directly:

```python
import zipfile
with zipfile.ZipFile('report.docx') as z:
    print(z.namelist())
    xml = z.read('word/comments.xml').decode('utf-8')   # if present
```

Do not attempt to WRITE those parts back by hand unless there is no
alternative — an invalid part makes Word refuse to open the file.
