"""Exploratory analysis of all posts (Phase 2): summary numbers and figures.

Uses the de-identified table and only non-text columns; no caption text is read or written.
Every number quoted in the documents comes from results/phase2_summary.json.

Usage:
    python src/explore.py
"""

import json

import matplotlib.dates as mdates
import numpy as np
import pandas as pd

import plot_style as ps
from data import ROOT, SNAPSHOT, load_clean
from stats import bootstrap_ci

SEED = 20261129
SUMMARY = ROOT / "results" / "phase2_summary.json"
SPLIT = ROOT / "configs" / "split.json"
ENGAGEMENT_TICKS = [0, 3, 10, 30, 100, 300, 1000]


def monthly_table(posts):
    """Posts, originals, shares and engagement quartiles per calendar month."""
    month = posts["posted_at"].dt.to_period("M")
    grouped = posts.groupby(month)
    table = pd.DataFrame({
        "posts": grouped.size(),
        "original": grouped["is_shared"].apply(lambda s: int((~s).sum())),
        "shared": grouped["is_shared"].sum().astype(int),
        "median": grouped["total_engagement"].median(),
        "q1": grouped["total_engagement"].quantile(0.25),
        "q3": grouped["total_engagement"].quantile(0.75),
    })
    table.index = table.index.to_timestamp()
    return table


def log1p_axis(ax):
    """y-axis on the log(1 + engagement) scale, labeled in engagement counts."""
    ax.set_yscale("function", functions=(np.log1p, np.expm1))
    ax.set_yticks(ENGAGEMENT_TICKS)
    ax.set_yticklabels([f"{t:,}" for t in ENGAGEMENT_TICKS])


def month_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.xaxis.set_minor_locator(mdates.MonthLocator())
    ax.tick_params(axis="x", which="minor", length=2)


def posts_per_month_figure(table):
    fig, ax = ps.figure()
    width = 22  # days; leaves a gap between neighboring months
    ax.bar(table.index, table["original"], width=width, color=ps.SERIES[0], label="Original",
           align="edge", edgecolor=ps.SURFACE, linewidth=1)
    ax.bar(table.index, table["shared"], width=width, bottom=table["original"], color=ps.SERIES[1],
           label="Shared", align="edge", edgecolor=ps.SURFACE, linewidth=1)
    peak = table["posts"].idxmax()
    ax.annotate(f"{table.loc[peak, 'posts']} posts", (peak + pd.Timedelta(days=11), table.loc[peak, "posts"]),
                xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                color=ps.INK, fontsize=8)
    month_axis(ax)
    ax.set_ylabel("Posts per month")
    ax.set_xlim(table.index.min() - pd.Timedelta(days=10), table.index.max() + pd.Timedelta(days=40))
    ax.legend(loc="upper left", ncols=2, handlelength=1, handleheight=1)
    ps.title(ax, "Posts per month", f"{int(table['posts'].sum()):,} posts, October 2023 to November 2026")
    ps.note(fig, "Source: public Facebook page of STI College Legazpi. November 2026 covers posts to the 27th.")
    return ps.save(fig, "posts_per_month")


def engagement_over_time_figure(table, test_start):
    fig, ax = ps.figure()
    color = ps.SERIES[0]
    mid = table.index + pd.Timedelta(days=14)  # each value summarizes its whole month
    ax.fill_between(mid, table["q1"], table["q3"], color=color, alpha=ps.WASH_ALPHA,
                    linewidth=0, label="Middle half of posts (25th to 75th percentile)")
    ax.plot(mid, table["median"], color=color, label="Median")
    log1p_axis(ax)
    month_axis(ax)
    start = pd.Timestamp(test_start)
    ax.axvline(start, color=ps.AXIS, linewidth=0.8)
    ax.text(start + pd.Timedelta(days=8), 700, "Test period for\nthe prediction model", color=ps.INK_SECONDARY,
            fontsize=7.5, va="top")
    ax.set_ylabel("Total engagement per post")
    ax.set_ylim(0, 1000)
    ax.set_xlim(table.index.min() - pd.Timedelta(days=10), table.index.max() + pd.Timedelta(days=40))
    ax.legend(loc="upper left", handlelength=1.5)
    ps.title(ax, "Engagement per post by month",
             "Reactions + comments + shares, as of 29 November 2026 (log scale)")
    ps.note(fig, "Each month's line and band summarize the posts published in that month "
                 f"({table['posts'].min()} to {table['posts'].max()} per month).")
    return ps.save(fig, "engagement_over_time")


def by_year(posts, rng):
    """Median engagement per calendar year with bootstrap intervals."""
    result = {}
    for year, group in posts.groupby(posts["posted_at"].dt.year):
        values = group["total_engagement"].to_numpy()
        low, high = bootstrap_ci(values, rng)
        result[str(year)] = {"posts": len(values), "median": float(np.median(values)),
                             "median_95ci": [low, high]}
    return result


def main():
    ps.apply()
    posts = load_clean()
    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    rng = np.random.default_rng(SEED)
    table = monthly_table(posts)

    figures = [posts_per_month_figure(table), engagement_over_time_figure(table, split["test_start"])]
    busiest, quietest = table["posts"].idxmax(), table["posts"].idxmin()
    summary = {
        "description": "Phase 2 exploration of all posts; written by src/explore.py.",
        "posts": len(posts),
        "snapshot": SNAPSHOT.date().isoformat(),
        "seed": SEED,
        "posts_per_month": {
            "months": len(table),
            "median": float(table["posts"].median()),
            "busiest": [f"{busiest:%Y-%m}", int(table.loc[busiest, "posts"])],
            "quietest": [f"{quietest:%Y-%m}", int(table.loc[quietest, "posts"])],
            "share_shared": round(float(posts["is_shared"].mean()), 4),
        },
        "engagement_by_year": by_year(posts, rng),
        "monthly": [{"month": f"{m:%Y-%m}", "posts": int(r["posts"]), "original": int(r["original"]),
                     "shared": int(r["shared"]), "median": float(r["median"]), "q1": float(r["q1"]),
                     "q3": float(r["q3"])} for m, r in table.iterrows()],
    }
    SUMMARY.parent.mkdir(exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {SUMMARY.relative_to(ROOT).as_posix()}")
    for path in figures:
        print(f"Saved {path.relative_to(ROOT).as_posix()}")
    print("Median engagement by year:")
    for year, row in summary["engagement_by_year"].items():
        print(f"  {year}: {row['median']:.0f} (95% CI {row['median_95ci'][0]:.0f}-{row['median_95ci'][1]:.0f}), "
              f"{row['posts']} posts")


if __name__ == "__main__":
    main()
