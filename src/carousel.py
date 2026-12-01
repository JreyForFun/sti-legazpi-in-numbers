"""Draws the LinkedIn carousel: 4:5 cards with one finding each, as PNG previews and one PDF.

Each card has a headline that states the finding, a subtitle with the numbers, one chart, a
takeaway line and a short method note. Every number in the text comes from
results/paper_numbers.json through a {Key} placeholder; chart values come from the results files
or the feature table. Placeholders may carry a format: {Key|date} (29 November 2026),
{Key|month} (October 2023), {Key|unsigned} (330%).

The fonts are Merriweather Bold and Nunito Sans (SIL Open Font License), expected as static
files in tools/fonts/ (see README.md).

Usage:
    python src/carousel.py
"""

import json
import re

import matplotlib

matplotlib.use("Agg")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.textpath import TextToPath  # noqa: E402

from data import ROOT  # noqa: E402

OUTPUT = ROOT / "figures" / "carousel"
NUMBERS = ROOT / "results" / "paper_numbers.json"
FONTS = ROOT / "tools" / "fonts"
SOURCE = "github.com/JreyForFun/sti-legazpi-in-numbers"

# canvas in pixels; at 72 dpi one point is one pixel, so sizes below are pixel sizes
W, H = 1080, 1350
DPI = 72
PNG_DPI = 144
MARGIN = 72
TEXT_WIDTH = W - 2 * MARGIN

BACKGROUND = "#0C3B7D"  # STI blue, deepened
HEADLINE = "#FFF4DC"
SUBTITLE = "#E4E5E6"
NOTE = "#B9C3D6"
ACCENT = "#F9C22E"
MUTED = "#93ACD6"
RULE = "#6F8DC0"

FACES = {"serif": "Merriweather-Bold.ttf", "sans": "NunitoSans-Regular.ttf", "sans-bold": "NunitoSans-Bold.ttf"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
_measure = TextToPath()


def numbers():
    return json.loads(NUMBERS.read_text(encoding="utf-8"))["numbers"]


def results(name):
    return json.loads((ROOT / "results" / f"{name}.json").read_text(encoding="utf-8"))


def value(key):
    """A number from the paper as a float."""
    return float(numbers()[key].replace(",", "").replace("%", "").replace("+", ""))


def formatted(text, fmt):
    if fmt == "date":
        year, month, day = text.split("-")
        return f"{int(day)} {MONTHS[int(month) - 1]} {year}"
    if fmt == "month":
        year, month = text.split("-")[:2]
        return f"{MONTHS[int(month) - 1]} {year}"
    if fmt == "unsigned":
        return text.lstrip("+")
    return text


PLACEHOLDER = re.compile(r"\{([A-Za-z]+)(?:\|(\w+))?\}")


def fill(template):
    """Replaces every {Key} or {Key|format} with the paper's number."""
    table = numbers()
    return PLACEHOLDER.sub(lambda m: formatted(table[m.group(1)], m.group(2)), template)


def font(face, size):
    path = FONTS / FACES[face]
    if not path.exists():
        raise SystemExit(f"Missing font {path}; see README.md (LinkedIn carousel) for where to get it.")
    return FontProperties(fname=path, size=size)


def width(text, face, size):
    return _measure.get_text_width_height_descent(text, font(face, size), ismath=False)[0]


def wrap(text, face, size, max_width=TEXT_WIDTH):
    """Greedy line breaking by measured width."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, face, size) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


def short(number):
    return f"{number:,.1f}".rstrip("0").rstrip(".")


class Card:
    """One card: a full-canvas axes in pixel coordinates (y grows downwards).

    Text flows from the top (headline, subtitle) and from the bottom (takeaway, note); the chart
    fills the space between, from self.top to self.bottom."""

    def __init__(self, number, headline, subtitle, takeaway, note):
        self.number = number
        self.fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BACKGROUND)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(H, 0)
        self.ax.axis("off")
        self.texts = []  # every string drawn, for the checks
        y = self.block(headline, "serif", 84, HEADLINE, 80, 1.1)
        self.top = self.block(subtitle, "sans", 36, SUBTITLE, y + 26, 1.25) + 56
        note_lines = wrap(fill(note), "sans", 25)
        take_lines = wrap(fill(takeaway), "sans-bold", 38)
        note_top = H - 72 - 32 * len(note_lines)
        take_top = note_top - 22 - 46 * len(take_lines)
        self.block(takeaway, "sans-bold", 38, ACCENT, take_top, 46 / 38)
        self.block(note, "sans", 25, NOTE, note_top, 32 / 25)
        self.text(W - MARGIN, take_top - 34, SOURCE, "sans", 17, NOTE, ha="right")
        self.bottom = take_top - 70

    def text(self, x, y, s, face, size, color, ha="left", va="top"):
        self.texts.append(s)
        self.ax.text(x, y, s, fontproperties=font(face, size), color=color, ha=ha, va=va)

    def block(self, template, face, size, color, top, leading):
        """Wrapped text from top; returns the y below the last line."""
        y = top
        for line in wrap(fill(template), face, size):
            self.text(MARGIN, y, line, face, size, color)
            y += size * leading
        return y

    def line(self, x0, y0, x1, y1, color, thickness, cap="round"):
        """A straight mark; with round caps the visible ends are exactly at the given points."""
        if cap == "round" and (x0, y0) != (x1, y1):
            r = thickness / 2
            length = np.hypot(x1 - x0, y1 - y0)
            dx, dy = (x1 - x0) / length * r, (y1 - y0) / length * r
            if length > thickness:
                x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 - dx, y1 - dy
            else:
                x1, y1 = x0, y0
        self.ax.plot([x0, x1], [y0, y1], color=color, linewidth=thickness, solid_capstyle=cap)

    def dot(self, x, y, color, size=17):
        self.ax.plot([x], [y], "o", color=color, markersize=size, markeredgewidth=3, markeredgecolor=BACKGROUND)

    def legend(self, items, y, x=MARGIN):
        """A row of (kind, color, label) keys; kind is 'dot' or 'line'."""
        for kind, color, label in items:
            if kind == "dot":
                self.dot(x + 8, y + 12, color, 13)
            else:
                self.line(x, y + 12, x + 26, y + 12, color, 3)
            self.text(x + 34, y, label, "sans", 22, SUBTITLE)
            x += 34 + width(label, "sans", 22) + 34

    def save(self, pdf):
        assert self.bottom > self.top + 200, f"card {self.number}: no room for the chart"
        OUTPUT.mkdir(parents=True, exist_ok=True)
        path = OUTPUT / f"card_{self.number:02d}.png"
        self.fig.savefig(path, dpi=PNG_DPI, facecolor=BACKGROUND, metadata={"Software": None})
        pdf.savefig(self.fig, facecolor=BACKGROUND)
        plt.close(self.fig)
        return path


def card_posts():
    card = Card(1, "What makes a college post take off?",
                "I read all {NPosts} posts on the Facebook page of STI College Legazpi, from {FirstPost|month} "
                "to {LastPost|month}.",
                "In a typical month the page posts {PostsMonthMedian} times, but anywhere from {PostsMonthMin} "
                "to {PostsMonthMax}.",
                "Engagement in these cards means reactions, comments and shares, counted on {Snapshot|date}.")
    monthly = results("phase2_summary")["monthly"]
    counts = [m["posts"] for m in monthly]
    assert max(counts) == value("PostsMonthMax") and min(counts) == value("PostsMonthMin")
    busiest = counts.index(max(counts))
    card.legend([("dot", ACCENT, "busiest month"), ("line", NOTE, "typical month")], card.top)
    baseline = card.bottom - 60
    top = card.top + 90
    scale = (baseline - top) / max(counts)
    step = TEXT_WIDTH / len(counts)
    thickness = 13
    typical = baseline - value("PostsMonthMedian") * scale
    card.line(MARGIN, typical, W - MARGIN, typical, NOTE, 1.5, cap="butt")
    for i, count in enumerate(counts):
        x = MARGIN + (i + 0.5) * step
        card.line(x, baseline, x, baseline - count * scale, ACCENT if i == busiest else MUTED, thickness)
    x = MARGIN + (busiest + 0.5) * step
    card.text(x, baseline - max(counts) * scale - 14, f"{max(counts)} in {formatted(monthly[busiest]['month'], 'month')}",
              "sans-bold", 24, HEADLINE, ha="center", va="bottom")
    for i, m in enumerate(monthly):
        x = MARGIN + (i + 0.5) * step
        card.text(x, baseline + 14, MONTHS[int(m["month"][5:]) - 1][0], "sans", 16, NOTE, ha="center")
        if m["month"].endswith("-01") or i == 0:
            card.text(x, baseline + 36, m["month"][:4], "sans-bold", 17, SUBTITLE, ha="center")
    return card


def card_original():
    card = Card(2, "The page's own posts win, every year",
                "A typical original post got {MedianOriginal} reactions, comments and shares. A typical "
                "shared post got {MedianShared}.",
                "Other things equal, original posts got {HOneEffect|unsigned} more engagement than shared "
                "ones.",
                "Medians by year of posting; older posts had longer to collect engagement. The "
                "{HOneEffect|unsigned} is from a regression that holds posting month, media and other features "
                "fixed (95% interval {HOneCI}).")
    features = pd.read_csv(ROOT / "data" / "processed" / "features.csv")
    medians = features.groupby(["year", "is_shared"])["total_engagement"].median().unstack()
    sizes = features.groupby("year").size()
    card.legend([("dot", ACCENT, "original posts"), ("dot", MUTED, "shared posts")], card.top)
    left, right = MARGIN + 150, W - MARGIN - 60
    low, high = 3, 300  # log axis limits
    def x_of(v):
        return left + (right - left) * (np.log(v) - np.log(low)) / (np.log(high) - np.log(low))
    rows = list(medians.index)
    row_step = min(140, (card.bottom - 60 - card.top - 80) / len(rows))
    top = card.top + 80 + (card.bottom - 60 - card.top - 80 - len(rows) * row_step) / 3
    for i, year in enumerate(rows):
        y = top + i * row_step + 20
        card.text(left - 40, y, str(year), "sans-bold", 30, HEADLINE, ha="right", va="center_baseline")
        card.text(left - 40, y + 30, f"{sizes[year]:,} posts", "sans", 18, NOTE, ha="right", va="center_baseline")
        shared, original = medians.loc[year, True], medians.loc[year, False]
        card.line(x_of(shared), y, x_of(original), y, RULE, 4)
        card.dot(x_of(shared), y, MUTED)
        card.dot(x_of(original), y, ACCENT)
        card.text(x_of(shared) - 20, y, short(shared), "sans-bold", 24, SUBTITLE, ha="right", va="center_baseline")
        card.text(x_of(original) + 20, y, short(original), "sans-bold", 24, HEADLINE, va="center_baseline")
    axis_y = top + len(rows) * row_step - 10
    card.line(left, axis_y, right, axis_y, RULE, 1.5, cap="butt")
    for tick in (5, 10, 20, 50, 100, 200):
        card.line(x_of(tick), axis_y, x_of(tick), axis_y + 8, RULE, 1.5, cap="butt")
        card.text(x_of(tick), axis_y + 14, str(tick), "sans", 17, NOTE, ha="center")
    card.text((left + right) / 2, axis_y + 40, "median engagement per post (log scale)", "sans", 18, NOTE, ha="center")
    return card


def card_media():
    card = Card(3, "Photos carry the page",
                "{NPhotoPosts} of the {NPosts} posts had photos. A typical photo post got {MedianPhotos} "
                "reactions, comments and shares; one with no photo or video got {MedianNoMedia}.",
                "Other things equal, photo posts got {HTwoEffect|unsigned} more engagement than posts with "
                "neither.",
                "Medians per post. {NNoMediaUnavailable} of the {NNoMedia} posts without media show content "
                "that is no longer available; without them the photo effect is {HTwoWithoutUnavailable}.")
    summary = results("phase2_summary")
    album, media = summary["album_size"], summary["media_type"]
    rows = [("10 or more photos", album["10 or more"], True), ("2 to 9 photos", album["2-9 photos"], True),
            ("1 photo", album["1 photo"], True), ("Video", media["Video"], False),
            ("No photo or video", media["Neither"], False)]
    label_right = MARGIN + 300
    span = W - MARGIN - 80 - label_right
    largest = max(r[1]["median"] for r in rows)
    top = card.top + 20
    row_step = min(118, (card.bottom - top) / len(rows))
    for i, (label, group, highlighted) in enumerate(rows):
        y = top + i * row_step + 24
        card.text(label_right - 28, y - 4, label, "sans-bold" if highlighted else "sans", 27,
                  HEADLINE if highlighted else SUBTITLE, ha="right", va="center_baseline")
        card.text(label_right - 28, y + 26, f"{group['posts']:,} posts", "sans", 18, NOTE, ha="right",
                  va="center_baseline")
        length = span * group["median"] / largest
        card.line(label_right, y, label_right + length, y, ACCENT if highlighted else MUTED, 14)
        card.text(label_right + length + 16, y, short(group["median"]), "sans-bold", 26, HEADLINE,
                  va="center_baseline")
    return card


CARDS = [card_posts, card_original, card_media]


def draw_all():
    """Draws every card; returns the cards (with the texts drawn) and the paths written."""
    plt.rcParams.update({"pdf.fonttype": 42})
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for old in OUTPUT.glob("card_*.png"):
        old.unlink()
    cards, paths = [], []
    with PdfPages(OUTPUT / "carousel.pdf", metadata={"CreationDate": None, "ModDate": None}) as pdf:
        for make in CARDS:
            card = make()
            paths.append(card.save(pdf))
            cards.append(card)
    return cards, paths + [OUTPUT / "carousel.pdf"]


def main():
    _, paths = draw_all()
    for path in paths:
        print(f"Saved {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
