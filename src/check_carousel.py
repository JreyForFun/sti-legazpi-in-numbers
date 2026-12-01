"""Checks of the LinkedIn carousel: reproducible, ten 4:5 cards, every number from the paper, a
clean layout and the post text current.

Usage:
    python src/check_carousel.py
"""

import re
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

import carousel
import check_paper

# numbers in the text templates that define a group or a method, not a result
ALLOWED = ["95%", "10 or more", "9 AM", "macro-F1"]


def typed_numbers(template):
    """Digits in a template outside its {Key} placeholders and the allowed phrases."""
    text = carousel.PLACEHOLDER.sub(" ", template)
    for phrase in ALLOWED:
        text = text.replace(phrase, " ")
    return re.findall(r"\d[\d,.]*", text)


def pdf_page_sizes(path):
    data = path.read_bytes()
    boxes = re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", data)
    return [(float(w), float(h)) for w, h in boxes]


def same_pixels(a, b):
    with Image.open(a) as x, Image.open(b) as y:
        return x.size == y.size and ImageChops.difference(x.convert("RGB"), y.convert("RGB")).getbbox() is None


def planted_overlap_caught():
    card = carousel.Card(99, "Test", "Test", "Test", "Test")
    card.text(300, 600, "planted label", "sans", 30, carousel.HEADLINE)
    card.text(310, 605, "second label", "sans", 30, carousel.HEADLINE)
    card.text(1050, 700, "outside", "sans", 30, carousel.HEADLINE)
    card.fig.canvas.draw()
    problems = card.layout_problems()
    carousel.plt.close(card.fig)
    return any("planted label" in p for p in problems) and any("'outside'" in p for p in problems)


def main():
    committed_pngs = sorted(carousel.OUTPUT.glob("card_*.png"))
    committed_post = carousel.POST.read_text(encoding="utf-8") if carousel.POST.exists() else ""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        saved = carousel.OUTPUT, carousel.POST
        carousel.OUTPUT, carousel.POST = folder, folder / "linkedin_post.md"
        try:
            cards, _ = carousel.draw_all()
        finally:
            carousel.OUTPUT, carousel.POST = saved
        fresh_pngs = sorted(folder.glob("card_*.png"))
        reproducible = ([p.name for p in fresh_pngs] == [p.name for p in committed_pngs]
                        and all(same_pixels(a, b) for a, b in zip(fresh_pngs, committed_pngs)))
        post_current = (folder / "linkedin_post.md").read_text(encoding="utf-8") == committed_post

    pdf = carousel.OUTPUT / "carousel.pdf"
    sizes = pdf_page_sizes(pdf)
    pages = check_paper.pdf_pages(pdf)
    png_sizes = {Image.open(p).size for p in committed_pngs}
    format_ok = (pages == len(cards) == 10 and set(sizes) == {(carousel.W, carousel.H)}
                 and png_sizes == {(2 * carousel.W, 2 * carousel.H)})
    fonts_embedded = b"/FontFile2" in pdf.read_bytes()

    templates = [t for card in cards for t in card.templates] + [carousel.POST_TEMPLATE]
    typed = sorted({n for t in templates for n in typed_numbers(t)})
    keys = {m.group(1) for t in templates for m in carousel.PLACEHOLDER.finditer(t)} - {"Cards", "PaperDOI"}
    unknown = sorted(keys - set(carousel.numbers()))
    problems = [f"card {card.number}: {p}" for card in cards for p in card.problems]
    caught = planted_overlap_caught()

    results = [
        ("Reproducible", reproducible, f"a fresh drawing gives the {len(committed_pngs)} committed cards pixel for pixel"),
        ("Ten 4:5 cards", format_ok and fonts_embedded,
         f"{pages} PDF pages of {carousel.W}x{carousel.H}, fonts embedded; PNG previews at twice the size"),
        ("No typed numbers", not typed, f"{len(keys)} numbers from results/paper_numbers.json" if not typed
         else f"typed in the templates: {typed}"),
        ("Every placeholder known", not unknown, "every {Key} is a paper number" if not unknown else f"unknown: {unknown}"),
        ("Clean layout", not problems and caught,
         "no text outside the margins or overlapping; a planted overlap was caught" if not problems
         else "; ".join(problems[:5])),
        ("Post text current", post_current, "tools/linkedin_post.md (local, not in Git) equals a fresh fill of the template"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
