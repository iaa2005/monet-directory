#!/usr/bin/env python3
"""Print the structure of a .docx before you change anything.

Editing a document blind is how formatting gets destroyed: paragraph indices
shift as soon as you insert, table text is invisible to doc.paragraphs, and a
"heading" may be plain text that was merely bolded. This shows what is actually
there — styles, tables, sections, headers/footers and images — so the edit that
follows is aimed at the right object.

Usage:
    python inspect_docx.py report.docx
    python inspect_docx.py report.docx --runs      # show run splits too
"""
import sys
# Windows consoles default to a legacy codepage: printing Cyrillic (or
# redirecting to a file) raises UnicodeEncodeError without this.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
from docx.enum.text import WD_BREAK


def describe_runs(par):
    """Runs matter: text is often split across several, which is why a naive
    string replace on paragraph.text silently drops formatting."""
    out = []
    for r in par.runs:
        marks = "".join(
            m
            for m, on in (("b", r.bold), ("i", r.italic), ("u", r.underline))
            if on
        )
        out.append(f"[{r.text!r}{'/' + marks if marks else ''}]")
    return " ".join(out) if out else "(no runs — field or empty)"


def main(path, show_runs=False):
    doc = Document(path)

    print(f"=== {path} ===")
    print(f"sections: {len(doc.sections)}  paragraphs: {len(doc.paragraphs)}  "
          f"tables: {len(doc.tables)}  inline shapes: {len(doc.inline_shapes)}")

    used = {}
    for p in doc.paragraphs:
        used[p.style.name] = used.get(p.style.name, 0) + 1
    print("\n-- styles in use --")
    for name, n in sorted(used.items(), key=lambda kv: -kv[1]):
        print(f"  {n:4d}  {name}")

    print("\n-- paragraphs --")
    for i, p in enumerate(doc.paragraphs):
        if not p.text.strip() and not show_runs:
            continue
        flag = "H" if p.style.name.startswith("Heading") or p.style.name == "Title" else " "
        print(f"  {i:4d} {flag} {p.style.name:<18} {p.text[:70]!r}")
        if show_runs:
            print(f"          runs: {describe_runs(p)}")

    if doc.tables:
        print("\n-- tables --")
        for ti, t in enumerate(doc.tables):
            print(f"  table {ti}: {len(t.rows)}x{len(t.columns)}  style={t.style.name if t.style else None}")
            for row in t.rows[:3]:
                print("     ", [c.text[:22] for c in row.cells])
            if len(t.rows) > 3:
                print(f"      … {len(t.rows) - 3} more rows")

    print("\n-- headers / footers --")
    for si, s in enumerate(doc.sections):
        h = " | ".join(p.text for p in s.header.paragraphs if p.text.strip())
        f = " | ".join(p.text for p in s.footer.paragraphs if p.text.strip())
        print(f"  section {si}: header={h or '(empty)'!r}  footer={f or '(empty)'!r}")

    # A TOC is a field, not text: python-docx cannot recompute it.
    xml = doc.element.xml
    if "TOC" in xml or "w:fldSimple" in xml:
        print("\n! this document contains FIELDS (table of contents, page numbers,")
        print("  cross-references). python-docx cannot recompute them — after any")
        print("  edit the user must open it in Word and press Ctrl+A, F9.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], "--runs" in sys.argv)
