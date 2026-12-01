"""Draws the LinkedIn carousel: 4:5 cards with one finding each, as PNG previews and one PDF.

Every number on a card comes from results/paper_numbers.json (or, for chart data, from the
results files) through a {Key} placeholder, so the cards follow the paper. Placeholders may carry
a format: {Key|date} (29 November 2026), {Key|month} (October 2023), {Key|unsigned} (330%).

Usage:
    python src/carousel.py
"""

import json
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from matplotlib.textpath import TextToPath  # noqa: E402

from data import ROOT  # noqa: E402

OUTPUT = ROOT / "figures" / "carousel"
NUMBERS = ROOT / "results" / "paper_numbers.json"
TOTAL_CARDS = 10

# canvas in pixels; at 72 dpi one point is one pixel, so font sizes below are pixel sizes
W, H = 1080, 1350
DPI = 72
PNG_DPI = 144  # previews at twice the size
MARGIN = 80
TEXT_WIDTH = W - 2 * MARGIN

# STI blue surface with one yellow accent; contrast on the surface: white 8.3, INK_2 6.2,
# INK_3 4.5, ACCENT 5.7 (text); MUTED 3.4 (marks only)
SURFACE = "#0F4C9B"
INK = "#FFFFFF"
INK_2 = "#D3E0F4"
INK_3 = "#A9C1E6"
ACCENT = "#FFD200"
MUTED = "#7FA8E0"
TRACK = "#2E64AE"
RULE = "#4A7BBE"
FONT = "Segoe UI"

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
_measure = TextToPath()


def numbers():
    return json.loads(NUMBERS.read_text(encoding="utf-8"))["numbers"]


def value(key):
    """A number from the paper as a float (for drawing bars)."""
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


def font(size, weight="normal"):
    return FontProperties(family=FONT, weight=weight, size=size)


def width(text, size, weight="normal"):
    return _measure.get_text_width_height_descent(text, font(size, weight), ismath=False)[0]


def wrap(text, size, weight="normal", max_width=TEXT_WIDTH):
    """Greedy line breaking by measured width."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, size, weight) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line] if line else lines


class Card:
    """One card: a full-canvas axes in pixel coordinates (y grows downwards) and a text cursor."""

    def __init__(self, number):
        self.number = number
        self.fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=SURFACE)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(H, 0)
        self.ax.axis("off")
        self.ax.set_facecolor(SURFACE)
        self.y = 0
        self.texts = []  # every string drawn, for the checks
        self.header()

    def text(self, x, y, s, size, color=INK, weight="normal", ha="left", va="top"):
        self.texts.append(s)
        self.ax.text(x, y, s, fontproperties=font(size, weight), color=color, ha=ha, va=va)

    def header(self):
        self.text(MARGIN, 64, "STI LEGAZPI IN NUMBERS", 22, ACCENT, "bold")
        self.text(W - MARGIN, 64, f"{self.number} / {TOTAL_CARDS}", 22, INK_3, "semibold", ha="right")
        gap = 8
        segment = (TEXT_WIDTH - gap * (TOTAL_CARDS - 1)) / TOTAL_CARDS
        for i in range(TOTAL_CARDS):
            color = ACCENT if i < self.number else TRACK
            self.ax.add_patch(FancyBboxPatch((MARGIN + i * (segment + gap), 104), segment, 6,
                                             boxstyle="round,pad=0,rounding_size=3", color=color, linewidth=0))
        self.y = 170

    def paragraph(self, template, size, color=INK, weight="normal", gap=0, leading=1.18, max_width=TEXT_WIDTH):
        """Wrapped text at the cursor; returns the lines drawn."""
        self.y += gap
        lines = wrap(fill(template), size, weight, max_width)
        for line in lines:
            self.text(MARGIN, self.y, line, size, color, weight)
            self.y += size * leading
        return lines

    def hero(self, template, label, gap=36):
        """The card's one big number in the accent, with its label below."""
        size = 150
        baseline = self.y + gap + 0.72 * size  # cap height of the font
        self.text(MARGIN - 6, baseline, fill(template), size, ACCENT, "bold", va="baseline")
        self.y = baseline + 44
        self.paragraph(label, 32, INK_2, leading=1.25)

    def note(self, template, size=20):
        """A method or source note, set from the bottom margin upwards."""
        lines = wrap(fill(template), size)
        y = H - 72 - size * 1.35 * len(lines)
        for line in lines:
            self.text(MARGIN, y, line, size, INK_3)
            y += size * 1.35
        return H - 72 - size * 1.35 * len(lines)

    def bar(self, x, y, length, thickness, color, vertical=False, radius=8):
        """A bar square at the baseline and rounded at the data end, drawn as one shape."""
        if length <= 0:
            return
        r = min(radius, length, thickness / 2)
        L, T = length, thickness
        if vertical:  # grows upwards from the baseline y
            points = [(x, y), (x, y - L + r), (x, y - L), (x + r, y - L), (x + T - r, y - L), (x + T, y - L),
                      (x + T, y - L + r), (x + T, y), (x, y)]
        else:  # grows rightwards from x; y is the top edge
            points = [(x, y), (x + L - r, y), (x + L, y), (x + L, y + r), (x + L, y + T - r), (x + L, y + T),
                      (x + L - r, y + T), (x, y + T), (x, y)]
        codes = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CURVE3, Path.CURVE3,
                 Path.LINETO, Path.CLOSEPOLY]
        self.ax.add_patch(PathPatch(Path(points, codes), facecolor=color, edgecolor="none"))

    def comparison(self, title, rows, top, bottom_limit):
        """Horizontal bars, one per row (label, number key, highlighted), label above each bar and
        the value at its end; centred vertically between top and bottom_limit."""
        thickness = 64
        height = 60 + len(rows) * (40 + thickness + 34) - 34
        top = max(top, top + (bottom_limit - top - height) / 2)
        self.text(MARGIN, top, fill(title), 26, INK_2, "semibold")
        y = top + 60
        largest = max(value(key) for _, key, _ in rows)
        span = TEXT_WIDTH - 110
        for label, key, highlighted in rows:
            self.text(MARGIN, y, fill(label), 26, INK if highlighted else INK_2)
            y += 40
            length = span * value(key) / largest
            self.bar(MARGIN, y, length, thickness, ACCENT if highlighted else MUTED)
            self.text(MARGIN + length + 16, y + thickness / 2, numbers()[key], 34, INK, "bold", va="center_baseline")
            y += thickness + 34
        assert y <= bottom_limit, f"card {self.number}: chart runs into the note"

    def save(self, pdf):
        OUTPUT.mkdir(parents=True, exist_ok=True)
        path = OUTPUT / f"card_{self.number:02d}.png"
        self.fig.savefig(path, dpi=PNG_DPI, facecolor=SURFACE, metadata={"Software": None})
        pdf.savefig(self.fig, facecolor=SURFACE)
        plt.close(self.fig)
        return path


def card_cover(pdf):
    card = Card(1)
    card.y = 250
    card.paragraph("What makes a college Facebook post take off?", 84, INK, "bold", leading=1.08)
    card.paragraph("A look at all {NPosts} posts published by the Facebook page of STI College Legazpi, "
                   "{FirstPost|month} to {LastPost|month}.", 34, INK_2, gap=36, leading=1.3)
    tiles = [("{NPosts}", "posts"), ("{NMonths}", "months"), ("{MedianEngagement}", "median engagement per post")]
    tile_width = TEXT_WIDTH / 3
    top = card.y + 130
    for i, (number, label) in enumerate(tiles):
        x = MARGIN + i * tile_width
        lines = wrap(label, 24, max_width=tile_width - 48)
        card.ax.add_patch(Rectangle((x, top), 4, 86 + 30 * len(lines), color=ACCENT, linewidth=0))
        card.text(x + 24, top - 10, fill(number), 64, INK, "semibold")
        for j, line in enumerate(lines):
            card.text(x + 24, top + 80 + j * 30, line, 24, INK_2)
    note_top = card.note("Engagement = reactions + comments + shares, read on {Snapshot|date}.")
    author = re.findall(r'(?:given|family)-names: "([^"]*)"', (ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    card.ax.plot([MARGIN, W - MARGIN], [note_top - 28] * 2, color=RULE, linewidth=1.5)
    card.text(MARGIN, note_top - 92, " ".join(author), 26, INK, "semibold")
    card.text(W - MARGIN, note_top - 92, "Swipe for the findings  →", 26, ACCENT, "bold", ha="right")
    return card


def card_volume(pdf):
    card = Card(2)
    card.paragraph("About {PostsMonthMedian} posts in a typical month", 64, INK, "bold", leading=1.1)
    card.paragraph("From {PostsMonthMin} to {PostsMonthMax} posts a month, {NPosts} in all; {ShareShared} were "
                   "shared from other pages.", 32, INK_2, gap=24, leading=1.28)
    note_top = card.note("Posts per calendar month, {FirstPost|month} to {LastPost|month} (the last month up to "
                         "the day of collection).")
    summary = json.loads((ROOT / "results" / "phase2_summary.json").read_text(encoding="utf-8"))
    monthly = summary["monthly"]
    counts = [m["posts"] for m in monthly]
    assert max(counts) == value("PostsMonthMax") and min(counts) == value("PostsMonthMin")
    baseline = note_top - 110
    key_top = card.y + 56  # key for the typical-month line, above the bars
    card.ax.plot([MARGIN, MARGIN + 44], [key_top + 17] * 2, color=ACCENT, linewidth=3, solid_capstyle="round")
    card.text(MARGIN + 60, key_top, fill("Typical month: {PostsMonthMedian} posts"), 26, ACCENT, "bold")
    card.y = key_top + 60
    chart_height = baseline - card.y - 60
    scale = chart_height / max(counts)
    step = TEXT_WIDTH / len(counts)
    thickness = step - 6
    for i, count in enumerate(counts):
        card.bar(MARGIN + i * step + 3, baseline, count * scale, thickness, MUTED, vertical=True, radius=4)
    busiest = counts.index(max(counts))
    card.text(MARGIN + busiest * step + step / 2, baseline - max(counts) * scale - 10,
              numbers()["PostsMonthMax"], 26, INK, "bold", ha="center", va="bottom")
    typical = value("PostsMonthMedian") * scale
    card.ax.plot([MARGIN, W - MARGIN], [baseline - typical] * 2, color=ACCENT, linewidth=3, solid_capstyle="round")
    card.ax.plot([MARGIN, W - MARGIN], [baseline, baseline], color=RULE, linewidth=1.5)
    for i, m in enumerate(monthly):
        if m["month"].endswith("-01"):
            card.ax.plot([MARGIN + i * step + 1] * 2, [baseline, baseline + 12], color=RULE, linewidth=1.5)
            card.text(MARGIN + i * step + 1, baseline + 20, m["month"][:4], 24, INK_2)
    return card


def card_original(pdf):
    card = Card(3)
    card.paragraph("The page's own posts beat the posts it shared", 64, INK, "bold", leading=1.1)
    card.hero("{HOneEffect}", "more engagement for original posts than for shared ones, other things equal "
              "(95% interval {HOneCI}).")
    note_top = card.note("Effect from a regression of log engagement on post features and posting month, which "
                         "also accounts for post age; {NPosts} posts. Bars: medians, without adjustment.")
    card.comparison("What a typical post received", [("Original posts", "MedianOriginal", True),
                                                     ("Shared posts", "MedianShared", False)],
                    card.y + 56, note_top - 30)
    return card


CARDS = [card_cover, card_volume, card_original]


def draw_all():
    """Draws every card; returns the cards (with the texts drawn) and the paths written."""
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "sans-serif", "font.sans-serif": [FONT]})
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cards, paths = [], []
    with PdfPages(OUTPUT / "carousel.pdf", metadata={"CreationDate": None, "ModDate": None}) as pdf:
        for make in CARDS:
            card = make(pdf)
            paths.append(card.save(pdf))
            cards.append(card)
    return cards, paths + [OUTPUT / "carousel.pdf"]


def main():
    _, paths = draw_all()
    for path in paths:
        print(f"Saved {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
