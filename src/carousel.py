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

import paper_numbers  # noqa: E402
from data import ROOT  # noqa: E402

OUTPUT = ROOT / "figures" / "carousel"
NUMBERS = ROOT / "results" / "paper_numbers.json"
FONTS = ROOT / "tools" / "fonts"
SOURCE = "github.com/JreyForFun/sti-legazpi-in-numbers"
PAPER_DOI = "10.5281/zenodo.24713849"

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
        return text.lstrip("+-")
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


def wrap(text, face, size, max_width=TEXT_WIDTH - 16):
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
        self.templates = [headline, subtitle, takeaway, note]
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
            if length <= thickness:  # too short for a bar: a dot as wide as the bar
                self.ax.plot([(x0 + x1) / 2], [(y0 + y1) / 2], "o", color=color, markersize=thickness,
                             markeredgewidth=0)
                return
            x0, y0, x1, y1 = x0 + dx, y0 + dy, x1 - dx, y1 - dy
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

    def dumbbell(self, rows, legend, ticks, limits, axis_label, label_width=150):
        """One row per group (label, sublabel, muted value, accent value) on a log axis."""
        self.legend([("dot", ACCENT, legend[0]), ("dot", MUTED, legend[1])], self.top)
        left, right = MARGIN + label_width, W - MARGIN - 60
        low, high = limits

        def x_of(v):
            return left + (right - left) * (np.log(v) - np.log(low)) / (np.log(high) - np.log(low))
        space = self.bottom - 60 - self.top - 80
        row_step = min(140, space / len(rows))
        top = self.top + 80 + (space - len(rows) * row_step) / 3
        for i, (label, sublabel, muted, accent) in enumerate(rows):
            y = top + i * row_step + 20
            self.text(left - 40, y, label, "sans-bold", 28, HEADLINE, ha="right", va="center_baseline")
            self.text(left - 40, y + 30, sublabel, "sans", 18, NOTE, ha="right", va="center_baseline")
            self.line(x_of(muted), y, x_of(accent), y, RULE, 4)
            self.dot(x_of(muted), y, MUTED)
            self.dot(x_of(accent), y, ACCENT)
            outward = 1 if accent >= muted else -1
            self.text(x_of(muted) - 20 * outward, y, short(muted), "sans-bold", 24, SUBTITLE,
                      ha="right" if outward > 0 else "left", va="center_baseline")
            self.text(x_of(accent) + 20 * outward, y, short(accent), "sans-bold", 24, HEADLINE,
                      ha="left" if outward > 0 else "right", va="center_baseline")
        axis_y = top + len(rows) * row_step - 10
        self.line(left, axis_y, right, axis_y, RULE, 1.5, cap="butt")
        for tick in ticks:
            self.line(x_of(tick), axis_y, x_of(tick), axis_y + 8, RULE, 1.5, cap="butt")
            self.text(x_of(tick), axis_y + 14, str(tick), "sans", 17, NOTE, ha="center")
        self.text((left + right) / 2, axis_y + 40, axis_label, "sans", 18, NOTE, ha="center")

    def effects(self, rows, limits, ticks, label_width=330):
        """Regression effects (label, percent, interval, highlighted) as dots with 95% intervals on a
        ratio scale, with the no-difference line and the effect printed at the right."""
        left, right = MARGIN + label_width, W - MARGIN - 130
        low, high = (np.log(1 + p / 100) for p in limits)

        def x_of(p):
            return left + (right - left) * (np.log(1 + p / 100) - low) / (high - low)
        space = self.bottom - 70 - self.top - 50
        row_step = min(92, space / len(rows))
        top = self.top + 50 + (space - len(rows) * row_step) / 3
        zero = x_of(0)
        axis_y = top + len(rows) * row_step
        self.line(zero, top - 16, zero, axis_y - 20, RULE, 2, cap="butt")
        self.text(zero, top - 26, "no difference", "sans-bold", 20, SUBTITLE, ha="center", va="bottom")
        for i, (label, percent, interval, highlighted) in enumerate(rows):
            y = top + i * row_step + 24
            color = ACCENT if highlighted else MUTED
            self.text(left - 36, y, label, "sans", 25, HEADLINE if highlighted else SUBTITLE, ha="right",
                      va="center_baseline")
            self.line(x_of(interval[0]), y, x_of(interval[1]), y, color, 4)
            self.dot(x_of(percent), y, color, 18)
            shown = paper_numbers.pct(percent, signed=True).replace("-", "−")
            self.text(W - MARGIN, y, shown, "sans-bold", 25, HEADLINE if highlighted else SUBTITLE, ha="right",
                      va="center_baseline")
        for tick in ticks:
            label = "0" if tick == 0 else paper_numbers.pct(tick, signed=True).replace("-", "−")
            self.line(x_of(tick), axis_y - 6, x_of(tick), axis_y + 2, RULE, 1.5, cap="butt")
            self.text(x_of(tick), axis_y + 10, label, "sans", 17, NOTE, ha="center")
        self.text((left + right) / 2, axis_y + 36, "difference in engagement, other things equal", "sans", 18, NOTE,
                  ha="center")

    def intervals(self, rows, limits, ticks, axis_label, label_width=330):
        """Values (label, value, interval, highlighted) as dots with 95% intervals on a linear axis."""
        left, right = MARGIN + label_width, W - MARGIN - 110
        low, high = limits

        def x_of(v):
            return left + (right - left) * (v - low) / (high - low)
        space = self.bottom - 70 - self.top
        row_step = min(110, space / len(rows))
        top = self.top + (space - len(rows) * row_step) / 3
        for i, (label, center, interval, highlighted) in enumerate(rows):
            y = top + i * row_step + 30
            color = ACCENT if highlighted else MUTED
            self.text(left - 36, y, label, "sans-bold" if highlighted else "sans", 25,
                      HEADLINE if highlighted else SUBTITLE, ha="right", va="center_baseline")
            self.line(x_of(interval[0]), y, x_of(interval[1]), y, color, 4)
            self.dot(x_of(center), y, color, 18)
            self.text(W - MARGIN, y, f"{center:.3f}", "sans-bold", 25, HEADLINE if highlighted else SUBTITLE,
                      ha="right", va="center_baseline")
        axis_y = top + len(rows) * row_step + 4
        self.line(left, axis_y, right, axis_y, RULE, 1.5, cap="butt")
        for tick in ticks:
            self.line(x_of(tick), axis_y, x_of(tick), axis_y + 8, RULE, 1.5, cap="butt")
            self.text(x_of(tick), axis_y + 14, f"{tick:g}", "sans", 17, NOTE, ha="center")
        self.text((left + right) / 2, axis_y + 40, axis_label, "sans", 18, NOTE, ha="center")

    def layout_problems(self):
        """Texts outside the margins and pairs of texts that overlap."""
        renderer = self.fig.canvas.get_renderer()
        boxes = []
        for artist in self.ax.texts:
            box = artist.get_window_extent(renderer)
            boxes.append((artist.get_text(), box.x0, H - box.y1, box.x1, H - box.y0))  # y from the top
        problems = [f"outside the margins: {t!r}" for t, x0, y0, x1, y1 in boxes
                    if x0 < MARGIN - 4 or x1 > W - MARGIN + 4 or y0 < 40 or y1 > H - 40]
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                # text boxes include the line's ascent and descent, so neighbouring lines touch;
                # an overlap counts when the boxes share more than a third of the smaller height
                overlap_x = min(a[3], b[3]) - max(a[1], b[1])
                overlap_y = min(a[4], b[4]) - max(a[2], b[2])
                if overlap_x > 2 and overlap_y > min(a[4] - a[2], b[4] - b[2]) / 3:
                    problems.append(f"overlap: {a[0]!r} and {b[0]!r}")
        return problems

    def save(self, pdf):
        assert self.bottom > self.top + 200, f"card {self.number}: no room for the chart"
        self.fig.canvas.draw()
        self.problems = self.layout_problems()
        OUTPUT.mkdir(parents=True, exist_ok=True)
        path = OUTPUT / f"card_{self.number:02d}.png"
        self.fig.savefig(path, dpi=PNG_DPI, facecolor=BACKGROUND, metadata={"Software": None})
        pdf.savefig(self.fig, facecolor=BACKGROUND)
        plt.close(self.fig)
        return path


def card_posts():
    card = Card(1, "What makes an STI College Legazpi post take off?",
                "I read all {NPosts} posts on the school's Facebook page, from {FirstPost|month} to "
                "{LastPost|month}.",
                "In a typical month the page posts {PostsMonthMedian} times, but anywhere from {PostsMonthMin} "
                "to {PostsMonthMax}.",
                "Engagement in these cards means reactions, comments and shares, counted on {Snapshot|date}.")
    monthly = results("exploration_summary")["monthly"]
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
            card.text(max(x, MARGIN + width(m["month"][:4], "sans-bold", 17) / 2), baseline + 36, m["month"][:4],
                      "sans-bold", 17, SUBTITLE, ha="center")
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
    features = load_features()
    medians = features.groupby(["year", "is_shared"])["total_engagement"].median().unstack()
    sizes = features.groupby("year").size()
    rows = [(str(year), f"{sizes[year]:,} posts", medians.loc[year, True], medians.loc[year, False])
            for year in medians.index]
    card.dumbbell(rows, ("original posts", "shared posts"), (5, 10, 20, 50, 100, 200), (3, 300),
                  "median engagement per post (log scale)")
    return card


def card_media():
    card = Card(3, "Photos carry the page",
                "{NPhotoPosts} of the {NPosts} posts had photos. A typical photo post got {MedianPhotos} "
                "reactions, comments and shares; one with no photo or video got {MedianNoMedia}.",
                "Other things equal, photo posts got {HTwoEffect|unsigned} more engagement than posts with "
                "neither.",
                "Medians per post. {NNoMediaUnavailable} of the {NNoMedia} posts without media show content "
                "that is no longer available; without them the photo effect is {HTwoWithoutUnavailable}.")
    summary = results("exploration_summary")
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


def card_albums():
    card = Card(4, "Only the biggest albums stand out",
                "Engagement barely changes from one photo to nineteen. Albums of twenty or more are the "
                "exception.",
                "Other things equal, albums of 10 or more photos got {HThreeEffect|unsigned} more engagement "
                "than single photos.",
                "Medians of photo posts by number of photos. The effect did not carry over to reaching the top "
                "quarter of engagement (odds ratio {HThreeLogisticOR}, 95% interval {HThreeLogisticORCI}).")
    photos = load_features().query("image_count > 0")
    bands = [("1 photo", 1, 1), ("2", 2, 2), ("3 to 4", 3, 4), ("5 to 9", 5, 9), ("10 to 19", 10, 19),
             ("20 or more", 20, None)]
    rows = []
    for label, low, high in bands:
        group = photos[(photos.image_count >= low) & ((photos.image_count <= high) if high else True)]
        rows.append((label, len(group), group["total_engagement"].median()))
    largest = max(r[2] for r in rows)
    baseline = card.bottom - 70
    top = card.top + 70
    step = TEXT_WIDTH / len(rows)
    for i, (label, size, median) in enumerate(rows):
        x = MARGIN + (i + 0.5) * step
        height = (baseline - top) * median / largest
        card.line(x, baseline, x, baseline - height, ACCENT if high_band(label) else MUTED, 24)
        card.text(x, baseline - height - 14, short(median), "sans-bold", 28, HEADLINE, ha="center", va="bottom")
        card.text(x, baseline + 16, label, "sans-bold" if high_band(label) else "sans", 22,
                  HEADLINE if high_band(label) else SUBTITLE, ha="center")
        card.text(x, baseline + 46, f"{size:,} posts", "sans", 17, NOTE, ha="center")
    return card


def high_band(label):
    return label == "20 or more"


def card_names():
    card = Card(5, "Naming people helps",
                "{NNamesPresent} of the {NPosts} posts name a person, for example a student or a teacher. "
                "Those names are masked in the data.",
                "Other things equal, posts that name a person got {HFourEffect|unsigned} more engagement.",
                "Medians per post. Names were found in the captions and replaced by a mask before the analysis; "
                "the 95% interval of the effect is {HFourCI}.")
    features = load_features()
    groups = [("All posts", features), ("Original posts", features[~features.is_shared]),
              ("Shared posts", features[features.is_shared]), ("Photo posts", features[features.media_type == "photos"])]
    rows = []
    for label, group in groups:
        named = group[group.names_present]
        rows.append((label, f"{len(named):,} name a person", group.loc[~group.names_present, "total_engagement"].median(),
                     named["total_engagement"].median()))
    card.dumbbell(rows, ("names a person", "no name"), (5, 10, 20, 50, 100), (4, 120),
                  "median engagement per post (log scale)", label_width=260)
    return card


def card_timing():
    card = Card(6, "When the page posts barely matters",
                "Posts on other days and at other hours did about as well as posts on Monday mornings, "
                "and class periods about as well as breaks.",
                "No day, time of day or school period stood out once the other features were held fixed.",
                "Regression effects with 95% intervals, compared with Monday, 9 AM to noon, and school breaks; "
                "every interval crosses zero. Only the school-period test was set in advance.")
    rq1 = results("rq1_results")["effects"]
    ex = results("rq1_sensitivity")["exploratory"]
    rows = [(f"{day}", ex[f"{day} vs Monday"]["percent"], ex[f"{day} vs Monday"]["percent_95ci"], False)
            for day in ("Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")]
    rows += [(label, ex[key]["percent"], ex[key]["percent_95ci"], False)
             for label, key in (("Midnight to 9 AM", "00-08 vs 09-12"), ("1 PM to 6 PM", "13-17 vs 09-12"),
                                ("6 PM to midnight", "18-23 vs 09-12"))]
    rows.append(("Class period", rq1["H5"]["percent"], rq1["H5"]["percent_95ci"], False))
    card.effects(rows, (-30, 75), (-20, 0, 20, 50))
    return card


def card_everything():
    card = Card(7, "What goes with more engagement",
                "One model, all features at once. Who made the post and whether it has photos matter far more "
                "than anything else.",
                "Original posts and photos are the two big levers; crediting STI's national page goes with "
                "{CreditedEffect|unsigned} less.",
                "One regression of {NPosts} posts that also holds posting month fixed; dots are effects with 95% "
                "intervals, and the faded row could be chance. The first four were set before the analysis.")
    rq1 = results("rq1_results")["effects"]
    ex = results("rq1_sensitivity")["exploratory"]

    def row(label, effect):
        low, high = effect["percent_95ci"]
        return (label, effect["percent"], effect["percent_95ci"], low > 0 or high < 0)
    rows = [row("Original, not shared", rq1["H1"]), row("Photos", rq1["H2"]), row("10+ photos, not 1", rq1["H3"]),
            row("Names a person", rq1["H4"]), row("Very short caption", ex["language too_short vs English"]),
            row("Class period", rq1["H5"]), row("Video, not photos", ex["video vs photo posts"]),
            row("Credits STI's national page", ex["credited to STI's national page vs not"])]
    card.effects(rows, (-93, 520), (-90, -50, 0, 300), label_width=340)
    return card


def interval(key):
    low, high = numbers()[key].split(" to ")
    return float(low), float(high)


def card_prediction():
    card = Card(8, "Engagement is hard to predict",
                "I trained models on the posts before {TestStart|month} and tested them once, at the end, on "
                "the newest {NTest}.",
                "The best model reached an R² of {TestRsqForest}; knowing only whether a post was shared "
                "already reached {TestRsqBaseline}.",
                "Mean absolute error of log engagement with 95% intervals; lower is better. The forest leaned "
                "mostly on whether, and from where, a post was shared, and every model expected more engagement "
                "than the newest posts got.")
    rows = [("Same guess for every post", "TestMAEMedian", False), ("Follow the time trend", "TestMAETrend", False),
            ("Original or shared only", "TestMAEBaseline", False), ("Random forest, all features", "TestMAEForest", True)]
    card.intervals([(label, value(key), interval(f"{key}CI"), highlighted) for label, key, highlighted in rows],
                   (0.7, 1.3), (0.8, 0.9, 1.0, 1.1, 1.2), "average prediction error on the newest posts",
                   label_width=360)
    return card


def card_categories():
    card = Card(9, "Advisories beat enrollment ads",
                "I labeled {NLabeled} posts by hand and trained a classifier to sort the rest. A plain keyword "
                "list did just as well.",
                "Advisories drew a median of {MedianCatAdvisory} reactions, comments and shares; enrollment "
                "posts drew {MedianCatEnrollment}.",
                "Medians of the {NCategorized} posts with a category, most of them predicted (macro-F1 "
                "{MacroFOneClassifier}; keywords {MacroFOneKeywords}). Achievements and events did not engage "
                "more than advisories and greetings ({HSixEffect}, 95% interval {HSixCI}).")
    categories = [("Advisories", "Advisory"), ("Events", "Event"), ("Greetings", "Greeting"),
                  ("Achievements", "Achievement"), ("Features and fun posts", "Feature"),
                  ("Enrollment and admissions", "Enrollment"), ("Other", "Other")]
    rows = sorted(categories[:-1], key=lambda c: -value(f"MedianCat{c[1]}")) + categories[-1:]
    label_right = MARGIN + 380
    span = W - MARGIN - 80 - label_right
    largest = max(value(f"MedianCat{key}") for _, key in rows)
    row_step = min(100, (card.bottom - card.top) / len(rows))
    top = card.top + 10
    for i, (label, key) in enumerate(rows):
        y = top + i * row_step + 24
        highlighted = key == "Advisory"
        card.text(label_right - 28, y - 4, label, "sans-bold" if highlighted else "sans", 26,
                  HEADLINE if highlighted else SUBTITLE, ha="right", va="center_baseline")
        card.text(label_right - 28, y + 24, fill(f"{{Share{key}}} of posts"), "sans", 18, NOTE, ha="right",
                  va="center_baseline")
        length = span * value(f"MedianCat{key}") / largest
        card.line(label_right, y, label_right + length, y, ACCENT if highlighted else MUTED, 14)
        card.text(label_right + length + 16, y, numbers()[f"MedianCat{key}"], "sans-bold", 26, HEADLINE,
                  va="center_baseline")
    return card


def card_concentration():
    card = Card(10, "A few posts carry the page",
                "Sorted from most to least engaging, the top tenth of the posts collected {TopTenthShare} of "
                "all reactions, comments and shares.",
                "One post alone collected {MaxEngagement}. The typical post collected {MedianEngagement}.",
                "That is why these cards compare medians. The paper, the code and the de-identified data are at "
                "github.com/JreyForFun/sti-legazpi-in-numbers.")
    engagement = np.sort(load_features()["total_engagement"].to_numpy())[::-1]
    shares = [part.sum() / engagement.sum() for part in np.array_split(engagement, 10)]
    assert paper_numbers.share(shares[0]) == numbers()["TopTenthShare"]
    baseline = card.bottom - 80
    top = card.top + 60
    step = TEXT_WIDTH / len(shares)
    ordinals = ["Top", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th"]
    for i, part in enumerate(shares):
        x = MARGIN + (i + 0.5) * step
        height = (baseline - top) * part / shares[0]
        card.line(x, baseline, x, baseline - max(height, 1), ACCENT if i == 0 else MUTED, 26)
        height = max(height, 26)
        card.text(x, baseline - height - 14, paper_numbers.share(part), "sans-bold", 24 if i else 30, HEADLINE,
                  ha="center", va="bottom")
        card.text(x, baseline + 16, ordinals[i], "sans-bold" if i == 0 else "sans", 20,
                  HEADLINE if i == 0 else SUBTITLE, ha="center")
    card.text(W / 2, baseline + 48, "tenths of the posts, from most to least engaging", "sans", 18, NOTE, ha="center")
    return card


def load_features():
    return pd.read_csv(ROOT / "data" / "processed" / "features.csv")


CARDS = [card_posts, card_original, card_media, card_albums, card_names, card_timing, card_everything,
         card_prediction, card_categories, card_concentration]
POST = ROOT / "tools" / "linkedin_post.md"  # kept locally, not in the repository
POST_TEMPLATE = """What makes a post on a college Facebook page take off? I read every post the STI College Legazpi page published from {FirstPost|month} to {LastPost|month} to find out.

That's {NPosts} posts over {NMonths} months, with their reactions, comments and shares counted on {Snapshot|date}.

The {Cards} cards show what came out. Here's how each part works:

- A script collected every post from the page's public timeline in a web browser, month by month. Before any analysis, the names of students and other people in the captions were masked.
- I wrote down five hypotheses before looking at the data, so the results couldn't steer the questions.
- A regression looks at many things at once (original or shared, photos, album size, names, posting time, school period and the month) and gives each its own effect. Original posts got {HOneEffect|unsigned} more engagement than shared ones, and photo posts {HTwoEffect|unsigned} more than posts without a photo or video. Posts that name a person got {HFourEffect|unsigned} more, and albums of ten or more photos {HThreeEffect|unsigned} more.
- Every dot on the charts has a line through it. The line is the 95% interval, the range where the true effect most likely sits. A line that crosses "no difference" could be chance, and that's the case for every day and time of posting.
- Most charts use medians, because a few posts take most of the engagement. The top tenth of posts got {TopTenthShare} of it, and one post got {MaxEngagement} while the typical post got {MedianEngagement}.
- Models trained on the older posts were tested once, at the end, on the newest {NTest}. A random forest did best (R² {TestRsqForest}), but knowing only whether a post was shared already got to {TestRsqBaseline}.
- I labeled {NLabeled} posts by category by hand. A classifier and a plain keyword list sorted the rest equally well (macro-F1 {MacroFOneClassifier} and {MacroFOneKeywords}). Advisories got a median of {MedianCatAdvisory} reactions, comments and shares; enrollment posts got {MedianCatEnrollment}.

For anyone who runs a school page, the pattern is simple: the page's own posts with photos are where the engagement is, and what gets posted matters far more than when. These are patterns in one page's data, not experiments, so treat them as a starting point.

The paper is at https://doi.org/{PaperDOI}, and the code and the de-identified data are at \
https://github.com/JreyForFun/sti-legazpi-in-numbers
"""


def post_text():
    """The LinkedIn post, with every number filled in from the paper."""
    return fill(POST_TEMPLATE.replace("{Cards}", str(len(CARDS))).replace("{PaperDOI}", PAPER_DOI))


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
    POST.parent.mkdir(parents=True, exist_ok=True)
    POST.write_text("<!-- Generated by src/carousel.py from results/paper_numbers.json; do not edit. -->\n\n"
                    + post_text(), encoding="utf-8")
    return cards, paths + [OUTPUT / "carousel.pdf", POST]


def main():
    cards, paths = draw_all()
    for path in paths:
        print(f"Saved {path.relative_to(ROOT).as_posix()}")
    for card in cards:
        for problem in card.problems:
            print(f"Card {card.number}: {problem}")


if __name__ == "__main__":
    main()
