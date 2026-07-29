#!/usr/bin/env python3
"""Fill a fillable PDF form and keep the values VISIBLE.

The failure everyone hits: you set the field values, the file saves without
error, and the PDF opens blank. Two causes, both handled here.

  1. `NeedAppearances` — a filled field stores a value, but what is DRAWN is a
     separate appearance stream. Without this flag, viewers that don't
     regenerate appearances (Chrome, many mobile viewers) show nothing.
  2. Values written to the page's annotations but not to the AcroForm root
     (or the reverse) — some viewers read one, some the other.

Usage:
    python fill_form.py in.pdf out.pdf --set name="Aleksandr" --set city="Moscow"
    python fill_form.py in.pdf out.pdf --json values.json
    python fill_form.py in.pdf --list          # just show the field names
"""
import json
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pypdf
from pypdf.generic import NameObject, TextStringObject, BooleanObject


def list_fields(path):
    r = pypdf.PdfReader(path)
    fields = r.get_fields() or {}
    if not fields:
        print("no form fields — this PDF is not a fillable form.")
        print("To place text on a flat PDF you must draw it at coordinates;")
        print("see reference.md (annotations / overlay).")
        return
    for name, f in fields.items():
        print(f"{name!r}  type={f.get('/FT')}  current={f.get('/V')!r}")


def fill(src, dst, values):
    reader = pypdf.PdfReader(src)
    fields = reader.get_fields() or {}
    if not fields:
        raise SystemExit("this PDF has no form fields — nothing to fill")

    unknown = [k for k in values if k not in fields]
    if unknown:
        raise SystemExit(
            f"unknown field(s): {unknown}\navailable: {sorted(fields)}"
        )

    # A form's fields carry a font (usually Helvetica). Its encoding is
    # Latin-1, so Cyrillic, Greek or CJK values are stored correctly but DRAWN
    # as garbage. The file looks filled to code and wrong to a human, which is
    # the worst combination — warn loudly rather than let it pass.
    non_latin = {
        k: v for k, v in values.items()
        if any(ord(ch) > 255 for ch in str(v))
    }
    if non_latin:
        print("! WARNING: these values contain characters the form's font")
        print("  probably cannot render (Latin-1 only):")
        for k, v in non_latin.items():
            print(f"    {k} = {v!r}")
        print("  The values ARE stored and readable by software, but may appear")
        print("  as boxes or mojibake when a person opens the PDF. To be safe,")
        print("  check the result visually, or overlay text with a Unicode font")
        print("  instead of using form fields (see reference.md).")

    writer = pypdf.PdfWriter(clone_from=src)

    # Tell viewers to regenerate appearances — without this the file is filled
    # but looks empty in several common readers.
    writer.set_need_appearances_writer(True)

    for page in writer.pages:
        writer.update_page_form_field_values(page, values)

    # Also write to the AcroForm root, for viewers that read there.
    root = writer._root_object
    if "/AcroForm" in root:
        root["/AcroForm"][NameObject("/NeedAppearances")] = BooleanObject(True)

    with open(dst, "wb") as f:
        writer.write(f)

    # Verify: read it back and confirm the values are actually stored.
    check = pypdf.PdfReader(dst).get_fields() or {}
    missing = [k for k, v in values.items() if str(check.get(k, {}).get("/V", "")) != str(v)]
    if missing:
        print(f"! written, but these did not read back: {missing}")
    else:
        print(f"filled {len(values)} field(s), verified on re-read -> {dst}")


def main(argv):
    if "--list" in argv:
        list_fields(argv[1])
        return
    src, dst = argv[1], argv[2]
    values = {}
    if "--json" in argv:
        with open(argv[argv.index("--json") + 1], encoding="utf-8") as f:
            values = json.load(f)
    i = 0
    while i < len(argv):
        if argv[i] == "--set":
            k, _, v = argv[i + 1].partition("=")
            values[k] = v
            i += 1
        i += 1
    if not values:
        raise SystemExit("no values given (use --set k=v or --json file)")
    fill(src, dst, values)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv)
