#!/usr/bin/env python3
"""Show a deck's layouts, placeholders and slides before you build on it.

The trap: layout indices are NOT stable. `prs.slide_layouts[1]` is
"Title and Content" in the default template and something else entirely in a
corporate one — so code written against the default silently produces broken
slides in the user's template. The same applies to placeholder indices.

Run this against the template you are actually using, then address layouts and
placeholders by the names it prints.

Usage:
    python inspect_pptx.py template.pptx
    python inspect_pptx.py deck.pptx --slides      # also dump slide contents
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pptx import Presentation
from pptx.util import Emu


def main(path, show_slides=False):
    prs = Presentation(path)

    print(f"=== {path} ===")
    print(f"slide size: {Emu(prs.slide_width).inches:.2f}x"
          f"{Emu(prs.slide_height).inches:.2f} in "
          f"({'16:9' if abs(prs.slide_width / prs.slide_height - 16/9) < .05 else 'other'})")
    print(f"slides: {len(prs.slides)}  masters: {len(prs.slide_masters)}")

    print("\n-- layouts (address these by NAME, not index) --")
    for i, l in enumerate(prs.slide_layouts):
        phs = []
        for ph in l.placeholders:
            # Use the library's own enum name: a hand-written mapping of these
            # numbers disagrees with it and mislabels titles as body text.
            pf = ph.placeholder_format
            phs.append(f"idx={pf.idx} {pf.type} {ph.name!r}")
        print(f"  [{i}] {l.name!r}")
        print(f"       placeholders: {', '.join(phs) if phs else '(none — blank)'}")

    if show_slides:
        print("\n-- slides --")
        for i, s in enumerate(prs.slides):
            print(f"  slide {i} (layout {s.slide_layout.name!r})")
            for sh in s.shapes:
                kind = sh.shape_type
                name = sh.name
                if sh.has_text_frame and sh.text_frame.text.strip():
                    txt = sh.text_frame.text.replace("\n", " / ")[:60]
                    print(f"      {name!r} [{kind}]: {txt!r}")
                else:
                    print(f"      {name!r} [{kind}]")
            if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
                print(f"      notes: {s.notes_slide.notes_text_frame.text[:60]!r}")

    print("\nTo use a layout safely:")
    print("  layout = next(l for l in prs.slide_layouts if l.name == 'Title and Content')")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], "--slides" in sys.argv)
