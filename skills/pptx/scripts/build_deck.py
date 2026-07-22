#!/usr/bin/env python3
"""Build a deck from markdown, using a template's own layouts.

Writing slides shape-by-shape is slow and produces decks that break when the
theme changes. This takes an outline and fills the template's PLACEHOLDERS, so
the result inherits the user's fonts, colours and masters.

Input format — one slide per `#` heading:

    # Quarterly results
    Subtitle line for the title slide

    ## Revenue
    - North leads at 23 771
    - Growth 12% YoY
      - nested one level
    > Speaker note: mention the west outlier
    ![](chart.png)

Rules:
  `#`  -> title slide (first one) or section header
  `##` -> content slide; following `-` bullets fill the body placeholder
  `>`  -> speaker notes
  `![](file.png)` -> picture on that slide
  indentation of a bullet sets its level

Usage:
    python build_deck.py outline.md deck.pptx
    python build_deck.py outline.md deck.pptx --template corporate.pptx
    python build_deck.py --example            # print a sample outline
"""
import os
import re
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pptx import Presentation
from pptx.util import Inches, Pt

EXAMPLE = """# Quarterly results
Prepared for the board

## Revenue
- North leads at 23 771
- Growth 12% YoY
  - driven by Q4
> Mention the west outlier before the next slide

## Regional split
![](chart.png)
"""


def pick_layout(prs, *names):
    """Find a layout by name, falling back through alternatives then index.

    Layout indices differ between templates, so name-matching first is what
    makes this work against a corporate deck instead of only the default one.
    """
    by_name = {l.name.lower(): l for l in prs.slide_layouts}
    for n in names:
        if n.lower() in by_name:
            return by_name[n.lower()]
    # Fall back on the first layout that has a title and a body placeholder.
    for l in prs.slide_layouts:
        types = {p.placeholder_format.type for p in l.placeholders}
        if len(l.placeholders) >= 2:
            return l
    return prs.slide_layouts[0]


def parse(text):
    slides, cur = [], None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        m = re.match(r"^(#{1,2})\s+(.*)$", line)
        if m:
            cur = {"level": len(m.group(1)), "title": m.group(2).strip(),
                   "bullets": [], "notes": [], "images": [], "subtitle": []}
            slides.append(cur)
            continue
        if cur is None:
            continue
        img = re.match(r"^!\[[^\]]*\]\(([^)]+)\)", line.strip())
        if img:
            cur["images"].append(img.group(1))
            continue
        if line.strip().startswith(">"):
            cur["notes"].append(line.strip()[1:].strip())
            continue
        b = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if b:
            level = len(b.group(1)) // 2
            cur["bullets"].append((level, b.group(2).strip()))
            continue
        cur["subtitle"].append(line.strip())
    return slides


def build(outline, out, template=None):
    prs = Presentation(template) if template else Presentation()

    title_layout = pick_layout(prs, "Title Slide", "Title")
    content_layout = pick_layout(prs, "Title and Content", "Content", "Title and body")
    section_layout = pick_layout(prs, "Section Header", "Section")

    for i, s in enumerate(outline):
        first = i == 0 and s["level"] == 1
        layout = title_layout if first else (section_layout if s["level"] == 1 else content_layout)
        slide = prs.slides.add_slide(layout)

        if slide.shapes.title is not None:
            slide.shapes.title.text = s["title"]
        else:
            print(f"  ! layout {layout.name!r} has no title placeholder; "
                  f"slide {i} title dropped")

        # Body: the first placeholder that is not the title.
        body = None
        for ph in slide.placeholders:
            if slide.shapes.title is not None and ph._element is slide.shapes.title._element:
                continue
            if ph.placeholder_format.idx in (10, 11, 12):   # date/footer/number
                continue
            body = ph
            break

        lines = s["bullets"] or [(0, t) for t in s["subtitle"]]
        if lines and body is not None and body.has_text_frame:
            tf = body.text_frame
            tf.text = lines[0][1]
            tf.paragraphs[0].level = lines[0][0]
            for level, txt in lines[1:]:
                p = tf.add_paragraph()
                p.text = txt
                p.level = min(level, 4)
        elif lines and body is None:
            print(f"  ! layout {layout.name!r} has no body placeholder; "
                  f"{len(lines)} line(s) on slide {i} dropped")

        for img in s["images"]:
            if not os.path.exists(img):
                print(f"  ! image not found, skipped: {img}")
                continue
            slide.shapes.add_picture(img, Inches(1), Inches(2), width=Inches(8))

        if s["notes"]:
            slide.notes_slide.notes_text_frame.text = "\n".join(s["notes"])

    prs.save(out)
    print(f"{len(outline)} slide(s) -> {out}")


def main(argv):
    if "--example" in argv:
        print(EXAMPLE)
        return
    src, out = argv[1], argv[2]
    template = argv[argv.index("--template") + 1] if "--template" in argv else None
    with open(src, encoding="utf-8") as f:
        outline = parse(f.read())
    if not outline:
        raise SystemExit("no slides found — headings must start with # or ##")
    build(outline, out, template)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    main(sys.argv)
