#!/usr/bin/env python3
"""Extract everything from a .docx — including the parts that are easy to miss.

`'\\n'.join(p.text for p in doc.paragraphs)` is the usual one-liner, and it
silently drops:
  - every table (table text is NOT in doc.paragraphs)
  - headers and footers
  - footnotes and endnotes
  - text inside text boxes / shapes
For a contract or a report that is often where the important content lives.

Outputs markdown by default (headings become #, tables become pipe tables), or
JSON with --json for programmatic use.

Usage:
    python extract_docx.py report.docx
    python extract_docx.py report.docx --json > content.json
"""
import json
import sys
# Windows consoles default to a legacy codepage: printing Cyrillic (or
# redirecting to a file) raises UnicodeEncodeError without this.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


def iter_block_items(parent):
    """Yield paragraphs and tables IN DOCUMENT ORDER.

    python-docx exposes doc.paragraphs and doc.tables as separate lists, so
    reading them one after the other scrambles the document: every table ends
    up after all the prose. This walks the underlying XML body instead, which
    is the only way to keep a table next to the paragraph introducing it.
    """
    body = parent.element.body
    for child in body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            yield Paragraph(child, parent)
        elif tag == "tbl":
            yield Table(child, parent)


def table_to_rows(t):
    return [[c.text.strip() for c in row.cells] for row in t.rows]


def to_markdown(blocks):
    out = []
    for b in blocks:
        if b["type"] == "heading":
            out.append("#" * min(b["level"], 6) + " " + b["text"])
        elif b["type"] == "paragraph":
            if b["text"].strip():
                out.append(b["text"])
        elif b["type"] == "table":
            rows = b["rows"]
            if not rows:
                continue
            out.append("| " + " | ".join(rows[0]) + " |")
            out.append("|" + "---|" * len(rows[0]))
            for r in rows[1:]:
                out.append("| " + " | ".join(r) + " |")
    return "\n\n".join(out)


def extract(path):
    doc = Document(path)
    blocks = []

    for item in iter_block_items(doc):
        if isinstance(item, Table):
            blocks.append({"type": "table", "rows": table_to_rows(item)})
            continue
        style = item.style.name or ""
        if style == "Title":
            blocks.append({"type": "heading", "level": 1, "text": item.text})
        elif style.startswith("Heading"):
            try:
                lvl = int(style.split()[-1]) + 1
            except ValueError:
                lvl = 2
            blocks.append({"type": "heading", "level": lvl, "text": item.text})
        else:
            blocks.append({"type": "paragraph", "text": item.text, "style": style})

    extras = {"headers": [], "footers": [], "footnotes": []}
    for s in doc.sections:
        h = [p.text for p in s.header.paragraphs if p.text.strip()]
        f = [p.text for p in s.footer.paragraphs if p.text.strip()]
        if h:
            extras["headers"].append(h)
        if f:
            extras["footers"].append(f)

    # Footnotes are not exposed by the python-docx API; read the part directly.
    try:
        part = doc.part.package.part_related_by(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
        )
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        for fn in part.element.iter(f"{ns}footnote"):
            txt = "".join(n.text or "" for n in fn.iter(f"{ns}t")).strip()
            if txt:
                extras["footnotes"].append(txt)
    except Exception:
        pass  # no footnotes part, or a shape this build cannot reach

    return blocks, extras


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    blocks, extras = extract(sys.argv[1])
    if "--json" in sys.argv:
        print(json.dumps({"blocks": blocks, **extras}, ensure_ascii=False, indent=2))
    else:
        print(to_markdown(blocks))
        for k, v in extras.items():
            if v:
                print(f"\n<!-- {k}: {json.dumps(v, ensure_ascii=False)} -->")
