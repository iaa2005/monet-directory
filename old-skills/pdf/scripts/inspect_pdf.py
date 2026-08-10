#!/usr/bin/env python3
"""Answer the questions that decide how to handle a PDF, before you touch it.

The three that matter:
  1. Is there a text layer, or is this a SCAN? extract_text() on a scan returns
     "" — and code that treats that as "the document is empty" produces a
     confidently wrong answer instead of an honest "this needs OCR".
  2. Does it have fillable form fields, and what are they called?
  3. Is it encrypted, and does it open without a password?

Usage:
    python inspect_pdf.py file.pdf
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pypdf


def main(path):
    r = pypdf.PdfReader(path)

    print(f"=== {path} ===")
    print(f"pages: {len(r.pages)}")
    print(f"encrypted: {r.is_encrypted}")
    if r.is_encrypted:
        # An empty user password is common: the file is "protected" against
        # editing but opens for reading.
        try:
            ok = r.decrypt("")
            print(f"  opens with an empty password: {bool(ok)}")
        except Exception as e:
            print(f"  cannot decrypt: {e}")
            return

    meta = r.metadata or {}
    if meta:
        print("\n-- metadata --")
        for k, v in meta.items():
            print(f"  {k}: {v}")

    print("\n-- text layer --")
    total = 0
    per_page = []
    for i, p in enumerate(r.pages):
        try:
            t = p.extract_text() or ""
        except Exception as e:
            t = ""
            print(f"  page {i}: extraction error: {e}")
        per_page.append(len(t))
        total += len(t)

    print(f"  characters extracted: {total}")

    # "Scan" is not simply "little text" — a short form has little text too.
    # The signature is: almost no text AND the page carries an image.
    def has_image(page):
        try:
            xo = page["/Resources"]["/XObject"]
            return any(xo[k].get("/Subtype") == "/Image" for k in xo)
        except Exception:
            return False

    imaged = [i for i, p in enumerate(r.pages) if has_image(p)]
    starved = [i for i, n in enumerate(per_page) if n < 20]
    scanned = [i for i in starved if i in imaged]

    if scanned:
        print(f"  ! pages {scanned} have an image and almost no text — SCANNED.")
        print("    There is nothing to extract from them. Say so and offer OCR;")
        print("    do not report the document as empty.")
    elif starved:
        print(f"  pages with almost no text (may just be sparse): {starved}")
    if total:
        first = ""
        for p in r.pages:
            first = (p.extract_text() or "").strip()
            if first:
                break
        print(f"  sample: {first[:200].replace(chr(10), ' ')!r}")

    print("\n-- form fields --")
    fields = r.get_fields() or {}
    if not fields:
        print("  none (not a fillable form)")
    else:
        for name, f in fields.items():
            ftype = f.get("/FT")
            val = f.get("/V")
            kids = "flattened" if "/Kids" not in f else "has kids"
            print(f"  {name!r}  type={ftype} value={val!r} ({kids})")
        print(f"  {len(fields)} field(s) — fill with fill_form.py")

    print("\n-- page geometry --")
    for i, p in enumerate(r.pages[:3]):
        box = p.mediabox
        rot = p.get("/Rotate", 0)
        print(f"  page {i}: {float(box.width):.0f}x{float(box.height):.0f}pt rotate={rot}")
    if len(r.pages) > 3:
        print(f"  … {len(r.pages) - 3} more")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1])
