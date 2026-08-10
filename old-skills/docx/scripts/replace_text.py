#!/usr/bin/env python3
"""Replace text in a .docx while keeping the formatting.

Why this is not a one-liner: Word splits a paragraph into "runs", and it splits
them for reasons invisible in the text — a spell-check pass, a tracked edit, a
cursor position while typing. The word you are searching for is frequently cut
across several runs:

    ["Invoice ", "num", "ber ", "INV-", "001"]

So `run.text.replace(...)` finds nothing, and `paragraph.text = ...` "works" by
deleting every run and with it all bold, italics, colours, links and fonts in
that paragraph.

This walks the runs, finds matches that span run boundaries, writes the
replacement into the FIRST run of the match (inheriting its formatting) and
clears the rest — so the paragraph keeps every other run intact.

Covers the places people forget: table cells (not in doc.paragraphs), headers
and footers.

Usage:
    python replace_text.py in.docx out.docx "OLD" "NEW"
    python replace_text.py in.docx out.docx --map replacements.json
"""
import json
import sys
from docx import Document


def replace_in_paragraph(par, old, new):
    """Returns the number of replacements made in this paragraph."""
    if old not in par.text:
        return 0

    runs = par.runs
    if not runs:
        return 0

    # Map every character position in the paragraph to (run index, offset).
    positions = []
    for ri, r in enumerate(runs):
        for off in range(len(r.text)):
            positions.append((ri, off))
    text = "".join(r.text for r in runs)

    count = 0
    # Work right-to-left: replacing shifts everything after the match.
    start = text.rfind(old)
    while start != -1:
        end = start + len(old) - 1
        first_run, first_off = positions[start]
        last_run, last_off = positions[end]

        if first_run == last_run:
            r = runs[first_run]
            r.text = r.text[:first_off] + new + r.text[last_off + 1:]
        else:
            # Head of the first run + the replacement, tail of the last run,
            # everything between cleared. The replacement inherits the first
            # run's formatting, which is what a human would expect.
            runs[first_run].text = runs[first_run].text[:first_off] + new
            for ri in range(first_run + 1, last_run):
                runs[ri].text = ""
            runs[last_run].text = runs[last_run].text[last_off + 1:]

        count += 1
        # Rebuild the index — run contents changed.
        positions = []
        for ri, r in enumerate(runs):
            for off in range(len(r.text)):
                positions.append((ri, off))
        text = "".join(r.text for r in runs)
        start = text.rfind(old)

    return count


def replace_everywhere(doc, old, new):
    n = 0
    for p in doc.paragraphs:
        n += replace_in_paragraph(p, old, new)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    n += replace_in_paragraph(p, old, new)
    for s in doc.sections:
        for part in (s.header, s.footer):
            for p in part.paragraphs:
                n += replace_in_paragraph(p, old, new)
    return n


def main(argv):
    src, dst = argv[1], argv[2]
    doc = Document(src)

    if "--map" in argv:
        with open(argv[argv.index("--map") + 1], encoding="utf-8") as f:
            pairs = json.load(f).items()
    else:
        pairs = [(argv[3], argv[4])]

    total = 0
    for old, new in pairs:
        n = replace_everywhere(doc, old, new)
        print(f"{old!r} -> {new!r}: {n}")
        total += n

    if total == 0:
        print("nothing replaced — check the exact text (a non-breaking space or "
              "a soft hyphen inside the phrase will stop a match)")
    doc.save(dst)
    print(f"saved {dst}")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(2)
    main(sys.argv)
