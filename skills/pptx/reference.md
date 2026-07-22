# pptx reference

Open this when SKILL.md points here.

## Masters, layouts, slides

Three levels, and formatting inherits down: **master** → **layout** → **slide**.
A change on the master reaches every slide that has not overridden it, which is
why editing the master is the right way to restyle a deck and setting fonts on
each shape is the wrong one.

```python
for m in prs.slide_masters:
    print('master:', m.name)
    for l in m.slide_layouts:
        print('   layout:', l.name)
```

A template can have several masters (a light and a dark set, or one per
section). `prs.slide_layouts` only lists the layouts of the FIRST master — reach
the others through `prs.slide_masters[n].slide_layouts`.

## Placeholders

```python
for ph in slide.placeholders:
    pf = ph.placeholder_format
    print(pf.idx, pf.type, ph.name)
```

`idx` is the stable handle within a layout; `type` says what it is for. Common
idx values in the stock template: `0` title, `1` body/content, `10` date, `11`
footer, `12` slide number.

A placeholder you never fill still exists and shows its prompt text ("Click to
add text") in edit view — though not when presenting. Remove it if the slide
genuinely does not use it:

```python
ph = slide.placeholders[1]
ph._element.getparent().remove(ph._element)
```

## Text frames, paragraphs, runs

Same model as Word: a text frame holds paragraphs, a paragraph holds runs, and
formatting lives on the run.

```python
tf = slide.placeholders[1].text_frame
tf.text = 'First bullet'                  # replaces everything
p = tf.add_paragraph()
p.text = 'Second'
p.level = 1                               # 0..4, indentation level
r = p.add_run()
r.text = ' emphasised'
r.font.bold = True
r.font.size = Pt(18)
```

`tf.text = ...` wipes existing runs and their formatting — the same trap as in
docx. To keep formatting, edit runs.

Autofit is not recalculated by the library:

```python
from pptx.enum.text import MSO_AUTO_SIZE
tf.word_wrap = True
tf.auto_size = MSO_AUTO_SIZE.NONE
```

Setting `TEXT_TO_FIT_SHAPE` records the intent but does not resize anything
until PowerPoint opens the file, so text that is too long simply overflows and
you cannot detect it from code. Keep bullets short instead of relying on it.

## Tables

```python
from pptx.util import Inches, Pt
shape = slide.shapes.add_table(rows=3, cols=3,
                               left=Inches(1), top=Inches(1.5),
                               width=Inches(8), height=Inches(2))
t = shape.table
t.columns[0].width = Inches(4)
t.cell(0, 0).text = 'Region'
t.cell(0, 0).text_frame.paragraphs[0].runs[0].font.bold = True
t.cell(0, 0).merge(t.cell(0, 1))
```

Table height is a minimum — PowerPoint grows rows to fit their content, so the
table can end up taller than you asked and run off the slide. Check the row
count against the space you have.

## Pictures

```python
pic = slide.shapes.add_picture('chart.png', Inches(1), Inches(1.5), width=Inches(8))
```

Give width **or** height and the other scales proportionally; giving both
distorts. To fill a picture placeholder instead of free-placing:

```python
ph = next(p for p in slide.placeholders if p.placeholder_format.type == 18)  # PICTURE
ph.insert_picture('chart.png')       # crops to the placeholder's aspect ratio
```

## Colours and theme

```python
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR

shape.fill.solid()
shape.fill.fore_color.rgb = RGBColor(0x44, 0x72, 0xC4)      # fixed colour
shape.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1  # follows the theme
shape.line.color.rgb = RGBColor(0xD0, 0xD0, 0xD0)
shape.shadow.inherit = False
```

Prefer `theme_color` in a corporate template: a fixed RGB stops following the
brand the moment the theme changes, which is exactly what using their template
was meant to avoid.

## Speaker notes

```python
slide.notes_slide.notes_text_frame.text = 'Mention the west outlier.'
```

Accessing `notes_slide` CREATES it if absent. To test whether notes exist
without adding an empty notes slide, check `slide.has_notes_slide` first.

## Slide size

```python
from pptx.util import Inches
prs.slide_width = Inches(13.333)     # 16:9
prs.slide_height = Inches(7.5)
```

Set this before adding slides — existing content does not reflow, it just sits
in the old position on a differently-sized canvas.

## Reordering and deleting slides

python-pptx has no API for either; both need XML surgery.

```python
def move_slide(prs, old_index, new_index):
    sldIdLst = prs.slides._sldIdLst
    ids = list(sldIdLst)
    sldIdLst.remove(ids[old_index])
    sldIdLst.insert(new_index, ids[old_index])

def delete_slide(prs, index):
    sldIdLst = prs.slides._sldIdLst
    rId = sldIdLst[index].rId
    prs.part.drop_rel(rId)
    del sldIdLst[index]
```

These touch private attributes and can break on a library upgrade. Prefer
building the deck in the right order.

## Grouped shapes

A flat loop over `slide.shapes` does not see inside a group, so text in grouped
shapes is missed when extracting:

```python
from pptx.enum.shapes import MSO_SHAPE_TYPE

def walk(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(sh.shapes)
        else:
            yield sh
```

## What python-pptx cannot do

- Transitions and animations
- Editing the data of an existing native chart (adding a new one works)
- Recalculating autofit or knowing rendered text size
- Exporting to PDF or images — that needs PowerPoint or LibreOffice
  (`soffice --headless --convert-to pdf deck.pptx`), which exists only in the
  subprocess and container engines, never in Pyodide
