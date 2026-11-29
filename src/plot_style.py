"""Shared chart style for all figures: colors, fonts, marks and saving.

Colors follow a fixed categorical order (validated for color-vision deficiency): slot 1 blue,
slot 2 orange, slot 3 aqua. Text and axes use neutral inks, never the series colors. Gridlines
are solid hairlines; there is never a second y-axis.

Usage:
    import plot_style as ps
    ps.apply()
    fig, ax = ps.figure()
    ...
    ps.save(fig, "posts_per_month")
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from data import ROOT  # noqa: E402

FIGURES = ROOT / "figures"

SERIES = ["#257de0", "#f47230", "#00b894"]  # categorical slots 1-3, in this order
SURFACE = "#ffffff"
INK = "#191919"          # titles, labels, values
INK_SECONDARY = "#666666"  # axis ticks and titles, legend, notes
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
WASH_ALPHA = 0.12        # area fills: the series hue as a light wash
SEQUENTIAL = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]  # blue, light to dark
EMPTY_CELL = "#efefef"   # heatmap cells without enough data
LINE_WIDTH = 1.6
WIDTH, HEIGHT = 7.0, 3.6   # inches; fits a single text column at full width
DPI = 200


def apply():
    """Set the shared matplotlib defaults."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 9,
        "axes.titlesize": 11,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.labelsize": 9,
        "axes.labelcolor": INK_SECONDARY,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "axes.facecolor": SURFACE,
        "axes.prop_cycle": matplotlib.cycler(color=SERIES),
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "grid.linestyle": "-",
        "xtick.color": AXIS,
        "ytick.color": AXIS,
        "xtick.labelcolor": INK_SECONDARY,
        "ytick.labelcolor": INK_SECONDARY,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "ytick.left": False,
        "legend.frameon": False,
        "legend.fontsize": 8,
        "legend.labelcolor": INK_SECONDARY,
        "lines.linewidth": LINE_WIDTH,
        "lines.solid_capstyle": "round",
        "lines.solid_joinstyle": "round",
        "figure.facecolor": SURFACE,
        "figure.dpi": 100,
        "savefig.dpi": DPI,
        "savefig.facecolor": SURFACE,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.12,
    })


def figure(width=WIDTH, height=HEIGHT, **kwargs):
    """A new figure and axes in the shared size."""
    return plt.subplots(figsize=(width, height), **kwargs)


def title(ax, text, subtitle=None):
    """Left-aligned title with an optional secondary-ink subtitle line below it."""
    ax.set_title(text, pad=22 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=INK_SECONDARY, fontsize=8.5,
                va="bottom", ha="left")


def note(fig, text):
    """A source or method note under everything else in the figure, in secondary ink."""
    renderer = fig.canvas.get_renderer()
    bottom = fig.get_tightbbox(renderer).y0 / fig.get_figheight()  # lowest drawn element
    fig.text(0.01, bottom - 0.08 / fig.get_figheight(), text, color=INK_SECONDARY, fontsize=7.5,
             ha="left", va="top")


def save(fig, name):
    """Save to figures/<name>.png and close the figure; returns the path."""
    FIGURES.mkdir(exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path
