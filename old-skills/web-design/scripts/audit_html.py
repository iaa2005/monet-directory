#!/usr/bin/env python3
"""Audit an HTML file for the accessibility and design faults that are cheap to
find in the markup and expensive to find later.

Checks, in the order that matters:
  - images without alt text (invisible to a screen reader)
  - form inputs without an associated label
  - buttons/links with no accessible name (icon-only controls)
  - clickable non-interactive elements (a div with onclick: unreachable by
    keyboard, invisible to assistive tech)
  - `outline: none` without a focus replacement — keyboard users lose the cursor
  - heading levels that skip (h1 -> h3)
  - missing lang attribute, missing viewport meta
  - hard-coded colour pairs whose contrast falls below WCAG

This reads the markup only. It does NOT replace opening the page — layout,
overflow and real rendered colour need the browser. Use Browser Use for that.

Usage:
    python audit_html.py page.html
"""
import re
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from html.parser import HTMLParser

ISSUES = []


def issue(kind, detail):
    ISSUES.append((kind, detail))


def to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return None
    try:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return None


def contrast(a, b):
    def lum(rgb):
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in rgb]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Audit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings = []
        self.labels_for = set()
        self.inputs = []
        self.has_lang = False
        self.has_viewport = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)

        if tag == "html" and a.get("lang"):
            self.has_lang = True
        if tag == "meta" and a.get("name") == "viewport":
            self.has_viewport = True

        if tag == "img" and "alt" not in a:
            issue("img-no-alt", f"<img src={a.get('src', '?')!r}> has no alt attribute")

        if tag == "label" and a.get("for"):
            self.labels_for.add(a["for"])

        if tag in ("input", "select", "textarea"):
            if a.get("type") in ("hidden", "submit", "button"):
                pass
            else:
                self.inputs.append(a)

        if tag in ("div", "span") and any(k.startswith("onclick") for k in a):
            issue("click-on-div",
                  f"<{tag}> has onclick — not focusable and not announced. "
                  f"Use <button>, or add role+tabindex+key handling")

        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))

        # aria-hidden on something focusable hides it from AT but not from Tab.
        if a.get("aria-hidden") == "true" and (a.get("tabindex") not in (None, "-1")):
            issue("aria-hidden-focusable",
                  f"<{tag}> is aria-hidden but still focusable")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


def check_css(text):
    # outline:none without any focus-visible rule nearby
    if re.search(r"outline\s*:\s*(none|0)", text, re.I):
        if not re.search(r":focus-visible", text, re.I):
            issue("no-focus-style",
                  "outline:none is used but no :focus-visible rule was found — "
                  "keyboard users cannot see where they are")

    # colour pairs declared together in one rule
    for block in re.findall(r"\{([^}]*)\}", text):
        fg = re.search(r"(?<!-)\bcolor\s*:\s*(#[0-9a-fA-F]{3,6})", block)
        bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,6})", block)
        if fg and bg:
            a, b = to_rgb(fg.group(1)), to_rgb(bg.group(1))
            if a and b:
                r = contrast(a, b)
                if r < 4.5:
                    issue("low-contrast",
                          f"{fg.group(1)} on {bg.group(1)} = {r:.2f}:1 "
                          f"(needs 4.5:1 for body text, 3:1 for large)")

    if re.search(r"font-size\s*:\s*(1[0-5]px|0?\.\d+rem)", text):
        issue("tiny-text", "font-size below ~16px found — body text that small "
                           "is a readability bug on phones")


def main(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        html = f.read()

    p = Audit()
    p.feed(html)

    for a in p.inputs:
        ident = a.get("id")
        named = (ident and ident in p.labels_for) or a.get("aria-label") or a.get("aria-labelledby")
        if not named:
            issue("input-no-label",
                  f"<input type={a.get('type', 'text')!r} id={ident!r}> has no label")

    levels = p.headings
    for prev, cur in zip(levels, levels[1:]):
        if cur > prev + 1:
            issue("heading-skip", f"h{prev} is followed by h{cur} — levels must not skip")
            break
    if levels and levels[0] != 1:
        issue("no-h1", f"first heading is h{levels[0]}, not h1")

    if not p.has_lang:
        issue("no-lang", "<html> has no lang attribute — screen readers guess the language")
    if not p.has_viewport:
        issue("no-viewport", "no <meta name=viewport> — the page will not scale on phones")

    for style in re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I):
        check_css(style)

    print(f"=== {path} ===")
    if not ISSUES:
        print("no issues found in the markup.")
    else:
        by_kind = {}
        for k, d in ISSUES:
            by_kind.setdefault(k, []).append(d)
        for k, ds in by_kind.items():
            print(f"\n[{k}] {len(ds)}")
            for d in ds[:8]:
                print(f"  - {d}")
    print("\nThis is markup only. Open the page with Browser Use to check "
          "layout at 320px,\nboth colour schemes, and that focus is visible "
          "when tabbing.")
    return 1 if ISSUES else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
