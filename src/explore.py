"""Exploratory analysis of all posts: summary numbers and figures.

Uses the de-identified table and only non-text columns; no caption text is read or written.
Every number quoted in the documents comes from results/exploration_summary.json.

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
SUMMARY = ROOT / "results" / "exploration_summary.json"
SPLIT = ROOT / "configs" / "split.json"
ENGAGEMENT_TICKS = [0, 3, 10, 30, 100, 300, 1000]


def shown(path):
    """A path relative to the project folder when inside it, for printing."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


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


WIDE_TICKS = [0, 3, 10, 30, 100, 300, 1000, 3000, 10000]
MEDIA_ORDER = ["Neither", "Photos", "Video"]
ALBUM_ORDER = ["1 photo", "2-9 photos", "10 or more"]


def media_type(posts):
    """Neither, Photos or Video, as defined in docs/hypotheses.md (video takes precedence)."""
    kind = pd.Series("Neither", index=posts.index)
    kind[posts["has_image"]] = "Photos"
    kind[posts["has_video"]] = "Video"
    return kind


def album_size(posts):
    """Album size band of photo posts without video; missing for other posts."""
    count = posts["image_count"].where(posts["has_image"] & ~posts["has_video"])
    return pd.cut(count, bins=[0, 1, 9, np.inf], labels=ALBUM_ORDER)


def describe(values, rng):
    """Count, median with bootstrap interval, mean and quartiles of engagement values."""
    values = np.asarray(values, dtype=float)
    low, high = bootstrap_ci(values, rng)
    q = np.percentile(values, [5, 25, 75, 95])
    return {"posts": len(values), "median": float(np.median(values)), "median_95ci": [low, high],
            "mean": round(float(values.mean()), 1), "p5": float(q[0]), "q1": float(q[1]),
            "q3": float(q[2]), "p95": float(q[3])}


def log1p_x(ax, ticks=WIDE_TICKS):
    ax.set_xscale("function", functions=(np.log1p, np.expm1))
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:,}" for t in ticks])
    ax.set_xlim(0, ticks[-1])
    ax.grid(axis="x")
    ax.grid(axis="y", visible=False)


def distribution_figure(posts, stats):
    fig, ax = ps.figure()
    values = posts["total_engagement"].to_numpy()
    # equal widths of 0.4 on the log(1 + x) scale, starting at 0.5: zero has its own bin and
    # every other bin contains at least one whole count
    width = 0.4
    edges = np.concatenate([[0], np.expm1(np.arange(np.log1p(0.5), np.log1p(values.max()) + width, width))])
    ax.hist(values, bins=edges, color=ps.SERIES[0], edgecolor=ps.SURFACE, linewidth=1)
    log1p_x(ax)
    ax.grid(axis="x", visible=False)
    ax.grid(axis="y", visible=True)
    top = ax.get_ylim()[1]
    for value, label, align in [(stats["median"], f"Median {stats['median']:.0f}", "right"),
                                (stats["mean"], f"Mean {stats['mean']:.0f}", "left")]:
        ax.axvline(value, color=ps.INK_SECONDARY, linewidth=0.8)
        offset = -4 if align == "right" else 4
        ax.annotate(label, (value, top * 0.97), xytext=(offset, 0), textcoords="offset points",
                    ha=align, va="top", color=ps.INK, fontsize=8)
    ax.set_xlabel("Total engagement per post (log scale)")
    ax.set_ylabel("Posts")
    ps.title(ax, "Engagement is strongly skewed",
             f"{len(values):,} posts; a few posts collect far more engagement than the typical one")
    ps.note(fig, f"{stats['zero']} posts have no engagement; {stats['over_1000']} have more than 1,000. "
                 "Bins are equal widths on the log(1 + engagement) scale.")
    return ps.save(fig, "engagement_distribution")


def box_rows(ax, rows, colors):
    """Horizontal boxes (quartiles, whiskers 5th-95th percentile) with labeled medians."""
    stats = []
    for label, d in rows:
        stats.append({"label": f"{label}\n{d['posts']:,} posts", "med": d["median"], "q1": d["q1"],
                      "q3": d["q3"], "whislo": d["p5"], "whishi": d["p95"], "fliers": []})
    positions = list(range(len(rows), 0, -1))
    parts = ax.bxp(stats, positions=positions, orientation="horizontal", widths=0.38,
                   patch_artist=True, showfliers=False, manage_ticks=False)
    for box, median, color in zip(parts["boxes"], parts["medians"], colors):
        box.set_facecolor(color)
        box.set_alpha(0.25)
        box.set_edgecolor(color)
        median.set_color(color)
        median.set_linewidth(2.2)
    for i, color in enumerate(colors):
        for artist in parts["whiskers"][2 * i:2 * i + 2] + parts["caps"][2 * i:2 * i + 2]:
            artist.set_color(color)
            artist.set_linewidth(1)
    for pos, (_, d) in zip(positions, rows):
        low, high = d["median_95ci"]
        ax.annotate(f"median {d['median']:g} (95% CI {low:.0f}-{high:.0f})", (d["p95"], pos),
                    xytext=(6, 0), textcoords="offset points", va="center", color=ps.INK, fontsize=8)
    ax.set_yticks(positions)
    ax.set_yticklabels([s["label"] for s in stats])
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(0.4, len(rows) + 0.6)


def original_shared_figure(groups):
    fig, ax = ps.figure(height=2.6)
    box_rows(ax, [("Original", groups["original"]), ("Shared", groups["shared"])],
             [ps.SERIES[0], ps.SERIES[1]])
    log1p_x(ax)
    ax.set_xlabel("Total engagement per post (log scale)")
    ps.title(ax, "Original and shared posts", "Boxes: middle half of posts; whiskers: 5th to 95th percentile")
    ps.note(fig, "Shared posts include the page's re-shares of its own posts. Descriptive only; "
                 "the comparison is tested by the regression model (hypothesis H1).")
    return ps.save(fig, "original_vs_shared")


def media_figure(media, albums):
    fig, (top, bottom) = ps.figure(height=4.8, nrows=2, sharex=True,
                                    gridspec_kw={"hspace": 0.6})
    color = ps.SERIES[0]
    box_rows(top, [(k, media[k]) for k in MEDIA_ORDER], [color] * 3)
    box_rows(bottom, [(k, albums[k]) for k in ALBUM_ORDER], [color] * 3)
    for ax in (top, bottom):
        log1p_x(ax)
    bottom.set_xlabel("Total engagement per post (log scale)")
    ps.title(top, "Media type", "Boxes: middle half of posts; whiskers: 5th to 95th percentile")
    ps.title(bottom, "Photo posts by number of images")
    ps.note(fig, "Media from the separately collected media file; image counts are approximate. Posts with "
                 "video count as video.\nDescriptive only; the comparisons are tested by the regression "
                 "model (hypotheses H2 and H3).")
    return ps.save(fig, "media_type")


WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TIME_BLOCKS = {"00-08": (0, 9), "09-12": (9, 13), "13-17": (13, 18), "18-23": (18, 24)}
MIN_CELL_POSTS = 5  # cells with fewer posts get no median engagement color


def timing_grid(posts):
    """Post counts and median engagement for each weekday (rows) and hour (columns)."""
    weekday = pd.Categorical(posts["posted_at"].dt.day_name(), categories=WEEKDAYS)
    hour = posts["posted_at"].dt.hour
    grouped = posts.groupby([weekday, hour], observed=False)["total_engagement"]
    counts = grouped.size().unstack().reindex(columns=range(24), fill_value=0).fillna(0).astype(int)
    medians = grouped.median().unstack().reindex(columns=range(24))
    return counts, medians.where(counts >= MIN_CELL_POSTS)


def timing_figure(counts, medians):
    from matplotlib.colors import FuncNorm, LinearSegmentedColormap

    ramp = LinearSegmentedColormap.from_list("blue", ps.SEQUENTIAL)
    fig, (top, bottom) = ps.figure(height=5.4, nrows=2, gridspec_kw={"hspace": 0.75})
    x, y = np.arange(25), np.arange(8)

    shown = counts.astype(float).where(counts > 0)
    mesh_top = top.pcolormesh(x, y, shown.to_numpy(), cmap=ramp, edgecolors=ps.SURFACE, linewidth=1)
    few = medians.isna() & (counts > 0)
    bottom.pcolormesh(x, y, np.where(few, 1.0, np.nan), cmap=LinearSegmentedColormap.from_list(
        "gray", [ps.EMPTY_CELL, ps.EMPTY_CELL]), edgecolors=ps.SURFACE, linewidth=1)
    cells = medians.to_numpy()
    norm = FuncNorm((np.log1p, np.expm1), vmin=float(np.nanmin(cells)), vmax=float(np.nanmax(cells)))
    bar_ticks = [t for t in ENGAGEMENT_TICKS if norm.vmin <= t <= norm.vmax]
    mesh_bottom = bottom.pcolormesh(x, y, medians.to_numpy(), cmap=ramp, norm=norm,
                                    edgecolors=ps.SURFACE, linewidth=1)
    for ax in (top, bottom):
        ax.set_xticks(np.arange(0, 24, 3) + 0.5)
        ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 3)])
        ax.set_yticks(y[:-1] + 0.5)
        ax.set_yticklabels([d[:3] for d in WEEKDAYS])
        ax.invert_yaxis()
        ax.tick_params(length=0)
        ax.grid(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_visible(False)
    bars = [fig.colorbar(mesh_top, ax=top, fraction=0.03, pad=0.02),
            fig.colorbar(mesh_bottom, ax=bottom, fraction=0.03, pad=0.02,
                         ticks=bar_ticks)]
    bars[1].ax.set_yticklabels([f"{t:,}" for t in bar_ticks])
    for bar, label in zip(bars, ["Posts", "Median engagement"]):
        bar.set_label(label, color=ps.INK_SECONDARY)
        bar.ax.tick_params(color=ps.AXIS, labelcolor=ps.INK_SECONDARY, length=2)
        bar.outline.set_visible(False)
    bottom.set_xlabel("Hour of posting (Philippine time)")
    ps.title(top, "When the page posts", f"Posts by weekday and hour; {int(counts.to_numpy().sum()):,} posts")
    ps.title(bottom, "When posts engage",
             f"Median engagement per post (log color scale); gray: fewer than {MIN_CELL_POSTS} posts")
    ps.note(fig, "White cells have no posts. Engagement as of 29 November 2026. Descriptive only.")
    return ps.save(fig, "posting_times")


def timing_summary(posts, rng):
    """Posts and median engagement by weekday and by the time blocks used as model controls."""
    values = posts["total_engagement"]
    weekday = posts["posted_at"].dt.day_name()
    hour = posts["posted_at"].dt.hour
    blocks = pd.Series(pd.NA, index=posts.index, dtype="object")
    for name, (low, high) in TIME_BLOCKS.items():
        blocks[(hour >= low) & (hour < high)] = name
    return {
        "weekday": {d: describe(values[weekday == d], rng) for d in WEEKDAYS},
        "time_block": {b: describe(values[blocks == b], rng) for b in TIME_BLOCKS},
        "posts_by_hour": {int(h): int(n) for h, n in hour.value_counts().sort_index().items()},
    }


def main():
    ps.apply()
    posts = load_clean()
    split = json.loads(SPLIT.read_text(encoding="utf-8"))
    rng = np.random.default_rng(SEED)
    table = monthly_table(posts)

    figures = [posts_per_month_figure(table), engagement_over_time_figure(table, split["test_start"])]
    busiest, quietest = table["posts"].idxmax(), table["posts"].idxmin()
    years = by_year(posts, rng)  # first use of rng: keeps the yearly intervals fixed

    values = posts["total_engagement"]
    quantiles = values.quantile([0.1, 0.25, 0.5, 0.75, 0.9, 0.99])
    totals = posts[["reactions", "comments", "shares"]].sum()
    top_tenth = values.sort_values(ascending=False).head(len(values) // 10)
    distribution = {
        "median": float(values.median()), "mean": round(float(values.mean()), 1),
        "quantiles": {f"p{round(q * 100)}": float(v) for q, v in quantiles.items()},
        "max": int(values.max()), "zero": int((values == 0).sum()),
        "over_1000": int((values > 1000).sum()),
        "share_of_total": {k: round(float(v / totals.sum()), 4) for k, v in totals.items()},
        "top_10pct_share_of_engagement": round(float(top_tenth.sum() / values.sum()), 4),
    }
    groups = {"original": describe(values[~posts["is_shared"]], rng),
              "shared": describe(values[posts["is_shared"]], rng)}
    kind = media_type(posts)
    media = {k: describe(values[kind == k], rng) for k in MEDIA_ORDER}
    band = album_size(posts)
    albums = {k: describe(values[band == k], rng) for k in ALBUM_ORDER}
    timing = timing_summary(posts, rng)
    counts, cell_medians = timing_grid(posts)
    figures += [distribution_figure(posts, distribution), original_shared_figure(groups),
                media_figure(media, albums), timing_figure(counts, cell_medians)]
    top_cell = counts.stack().idxmax()
    timing["busiest_cell"] = [top_cell[0], int(top_cell[1]), int(counts.stack().max())]
    timing["cells_with_posts"] = int((counts > 0).to_numpy().sum())
    timing[f"cells_with_{MIN_CELL_POSTS}_or_more_posts"] = int(cell_medians.notna().to_numpy().sum())
    summary = {
        "description": "Exploration of all posts; written by src/explore.py.",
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
        "engagement_by_year": years,
        "engagement_distribution": distribution,
        "original_vs_shared": groups,
        "media_type": media,
        "album_size": albums,
        "timing": timing,
        "monthly": [{"month": f"{m:%Y-%m}", "posts": int(r["posts"]), "original": int(r["original"]),
                     "shared": int(r["shared"]), "median": float(r["median"]), "q1": float(r["q1"]),
                     "q3": float(r["q3"])} for m, r in table.iterrows()],
    }
    SUMMARY.parent.mkdir(exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {shown(SUMMARY)}")
    for path in figures:
        print(f"Saved {shown(path)}")
    for name, block in [("original/shared", groups), ("media", media), ("album", albums),
                        ("weekday", timing["weekday"]), ("time block", timing["time_block"])]:
        print(f"Median engagement by {name}:")
        for key, d in block.items():
            print(f"  {key}: {d['median']:.0f} (95% CI {d['median_95ci'][0]:.0f}-"
                  f"{d['median_95ci'][1]:.0f}), {d['posts']} posts")
    print("Median engagement by year:")
    for year, row in summary["engagement_by_year"].items():
        print(f"  {year}: {row['median']:.0f} (95% CI {row['median_95ci'][0]:.0f}-{row['median_95ci'][1]:.0f}), "
              f"{row['posts']} posts")


if __name__ == "__main__":
    main()
