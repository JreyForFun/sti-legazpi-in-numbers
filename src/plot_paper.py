"""Print-size figures for the paper, drawn from the results files only (no data are read).

Writes vector PDFs to paper/figures/ at the text width, without titles (the captions are in the
paper): posting volume and engagement over time, engagement by post group, the RQ1 effects, the
RQ2 test evaluation, and engagement by category (H6).

Usage:
    python src/plot_paper.py
"""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import explore
import plot_style as ps
from data import ROOT

FIGURES = ROOT / "paper" / "figures"
RESULTS = ROOT / "results"
WIDTH = 6.3  # inches, the text width of the paper
CATEGORIES = ["Achievement", "Event", "Enrollment and admissions", "Advisory", "Greeting and observance",
              "Feature and engagement", "Other"]


def setup():
    ps.apply()
    plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                         "legend.fontsize": 7.5, "pdf.fonttype": 42, "savefig.pad_inches": 0.04})


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def panel(ax, letter):
    ax.text(-0.01, 1.04, f"({letter})", transform=ax.transAxes, fontweight="semibold", color=ps.INK,
            fontsize=8.5, ha="right", va="bottom")


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}.pdf"
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)
    return path


def time_figure(summary, test_start):
    monthly = pd.DataFrame(summary["monthly"])
    monthly.index = pd.to_datetime(monthly["month"])
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(WIDTH, 4.4), sharex=True, gridspec_kw={"hspace": 0.3})
    top.bar(monthly.index, monthly["original"], width=22, align="edge", color=ps.SERIES[0], label="Original",
            edgecolor=ps.SURFACE, linewidth=0.8)
    top.bar(monthly.index, monthly["shared"], width=22, align="edge", bottom=monthly["original"], color=ps.SERIES[1],
            label="Shared", edgecolor=ps.SURFACE, linewidth=0.8)
    top.set_ylabel("Posts per month")
    top.legend(loc="upper left", ncols=2, handlelength=1, handleheight=1)
    mid = monthly.index + pd.Timedelta(days=14)
    bottom.fill_between(mid, monthly["q1"], monthly["q3"], color=ps.SERIES[0], alpha=ps.WASH_ALPHA, linewidth=0,
                        label="25th to 75th percentile")
    bottom.plot(mid, monthly["median"], color=ps.SERIES[0], label="Median")
    explore.log1p_axis(bottom)
    bottom.set_ylim(0, 1000)
    start = pd.Timestamp(test_start)
    bottom.axvline(start, color=ps.AXIS, linewidth=0.8)
    bottom.text(start + pd.Timedelta(days=8), 700, "Test period", color=ps.INK_SECONDARY, fontsize=7, va="top")
    bottom.set_ylabel("Total engagement per post")
    bottom.legend(loc="upper left", ncols=2, handlelength=1.5)
    explore.month_axis(bottom)
    bottom.set_xlim(monthly.index.min() - pd.Timedelta(days=10), monthly.index.max() + pd.Timedelta(days=40))
    panel(top, "a")
    panel(bottom, "b")
    return save(fig, "time")


def groups_figure(summary):
    fig, axes = plt.subplots(3, 1, figsize=(WIDTH, 5.0), sharex=True,
                             gridspec_kw={"height_ratios": [2, 3, 3], "hspace": 0.35})
    explore.box_rows(axes[0], [("Original", summary["original_vs_shared"]["original"]),
                               ("Shared", summary["original_vs_shared"]["shared"])], [ps.SERIES[0], ps.SERIES[1]])
    media = summary["media_type"]
    explore.box_rows(axes[1], [("No image or video", media["Neither"]), ("Photos", media["Photos"]),
                               ("Video", media["Video"])], [ps.SERIES[0]] * 3)
    albums = summary["album_size"]
    explore.box_rows(axes[2], [("1 image", albums["1 photo"]), ("2-9 images", albums["2-9 photos"]),
                               ("10 or more images", albums["10 or more"])], [ps.SERIES[0]] * 3)
    for ax, letter in zip(axes, "abc"):
        explore.log1p_x(ax)
        panel(ax, letter)
    axes[-1].set_xlabel("Total engagement per post (log scale)")
    return save(fig, "groups")


def forest(ax, rows, ticks, xlim, label):
    """Dot-and-interval rows: (name, estimate %, [low %, high %], highlighted, text)."""
    for i, (name, est, (low, high), strong, text) in enumerate(rows):
        pos = len(rows) - i
        color = ps.SERIES[0] if strong else ps.INK_SECONDARY
        ax.plot([1 + low / 100, 1 + high / 100], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
        ax.plot(1 + est / 100, pos, "o", color=color, markersize=6, markeredgecolor=ps.SURFACE, markeredgewidth=1.2)
        ax.annotate(text, (1 + high / 100, pos), xytext=(6, 0), textcoords="offset points", va="center",
                    color=ps.INK, fontsize=7.5)
    ax.axvline(1, color=ps.AXIS, linewidth=0.8)
    ax.set_xscale("log")
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{(t - 1) * 100:+,.0f}%" if t != 1 else "0%" for t in ticks])
    ax.minorticks_off()
    ax.set_xlim(*xlim)
    ax.set_yticks([len(rows) - i for i in range(len(rows))])
    ax.set_yticklabels([r[0] for r in rows])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x")
    ax.set_xlabel(label)


def rq1_figure(rq1):
    rows = []
    for h, e in rq1["effects"].items():
        confirmatory = "supported" in e
        verdict = ("supported" if e["supported"] else "not supported") if confirmatory else "exploratory"
        rows.append((f"{h}  {e['label']}", e["percent"], e["percent_95ci"], confirmatory,
                     f"{e['percent']:+.0f}%, {verdict}"))
    fig, ax = plt.subplots(figsize=(WIDTH - 1.1, 2.4))  # the labels on the left add about 1.1 inches
    forest(ax, rows, [0.5, 0.75, 1, 1.5, 2, 3, 4], (0.45, 6.5), "Adjusted difference in (1 + engagement), log scale")
    return save(fig, "rq1_effects")


def rq2_figure(test):
    fig, (left, right) = plt.subplots(1, 2, figsize=(WIDTH, 2.4), gridspec_kw={"wspace": 0.75})
    names = {"B1 training median": "Training median", "B2 weekday median": "Weekday median",
             "B3 original or shared median": "Original or shared (selected)", "B4 linear trend": "Trend",
             "M2 random forest depth=8 leaf=5": "Random forest (addition)",
             "B1 training base rate": "Base rate", "B2 weekday rate": "Weekday rate",
             "B3 original or shared rate": "Original or shared", "B4 logistic trend": "Trend",
             "M1 logistic C=10": "Logistic (selected)", "M2 random forest depth=None leaf=1": "Random forest (addition)"}
    selected = {"B3 original or shared median", "M1 logistic C=10"}
    addition = {"M2 random forest depth=8 leaf=5", "M2 random forest depth=None leaf=1"}
    for ax, block, metric, label in [(left, test["regression"], "mae", "Test MAE, log scale (lower is better)"),
                                     (right, test["classification"], "auc", "Test ROC AUC (higher is better)")]:
        keys = list(block)
        for i, key in enumerate(keys):
            pos = len(keys) - i
            r = block[key]
            color = ps.SERIES[0] if key in selected else ps.SERIES[1] if key in addition else ps.AXIS
            low, high = r["test_95ci"][metric]
            ax.plot([low, high], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
            ax.plot(r["test"][metric], pos, "o", color=color, markersize=5.5, markeredgecolor=ps.SURFACE,
                    markeredgewidth=1.2)
        ax.set_yticks([len(keys) - i for i in range(len(keys))])
        ax.set_yticklabels([names[k] for k in keys])
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x")
        ax.set_xlabel(label)
    panel(left, "a")
    panel(right, "b")
    return save(fig, "rq2_test")


def categories_figure(h6):
    fig, ax = plt.subplots(figsize=(WIDTH, 3.2))
    rows = [(c, h6["engagement_by_category"][c]) for c in CATEGORIES]
    colors = [ps.SERIES[0] if c in ("Achievement", "Event") else
              ps.SERIES[1] if c in ("Advisory", "Greeting and observance") else ps.AXIS for c in CATEGORIES]
    explore.box_rows(ax, rows, colors)
    explore.log1p_x(ax)
    ax.set_xlabel("Total engagement per post (log scale)")
    return save(fig, "categories")


def draw_all():
    """Draws the five paper figures from the results files and returns their paths."""
    setup()
    summary = load("exploration_summary")
    test_start = json.loads((ROOT / "configs" / "split.json").read_text(encoding="utf-8"))["test_start"]
    return [time_figure(summary, test_start), groups_figure(summary), rq1_figure(load("rq1_results")),
            rq2_figure(load("rq2_test")), categories_figure(load("rq3_h6"))]


def main():
    for path in draw_all():
        print(f"Saved {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
