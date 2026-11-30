"""Builds the feature table (Phase 3): one row per post, with information available when the post
was published, plus the engagement outcomes. No text columns are written.

Inputs are the de-identified table (data/processed/posts_clean.csv), the caption text prepared
for features (data/processed/feature_text.csv) and the breaks inferred from the page's posts
(configs/calendar_periods.json). Counts of earlier posts use strictly earlier
posting times. Writes data/processed/features.csv and the distributions of the features to
results/phase3_summary.json.

Usage:
    python src/features.py
"""

import json
import re

import numpy as np
import pandas as pd

import calendar_periods
import captions
import language
import text_features
from data import PROCESSED, ROOT, load_clean

OUTPUT = PROCESSED / "features.csv"
SUMMARY = ROOT / "results" / "phase3_summary.json"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
TIME_BLOCKS = {"00-08": (0, 9), "09-12": (9, 13), "13-17": (13, 18), "18-23": (18, 24)}
OUTCOMES = ["reactions", "comments", "shares", "total_engagement"]

# Emojis are not a feature: Facebook renders them as images, and the extraction captured emoji
# characters in only 37 of 1,850 raw captions.
HASHTAG = re.compile(r"#\w+")
WORD = re.compile(r"\w+")
UPPER = re.compile(f"[{captions.UPPER}]")
LETTER = re.compile(f"[{captions.UPPER}{captions.LOWER}]")
TOKENS = re.compile(re.escape(captions.MASK) + "|" + re.escape(captions.LINK_TOKEN))


def time_features(posts):
    """Calendar and timing features; counts of earlier posts use strictly earlier times."""
    t = posts["posted_at"]
    hour = t.dt.hour
    block = pd.Series(pd.NA, index=posts.index, dtype="object")
    for name, (low, high) in TIME_BLOCKS.items():
        block[(hour >= low) & (hour < high)] = name
    times = t.to_numpy()
    earlier_week = np.searchsorted(times, times, side="left") - np.searchsorted(
        times, times - np.timedelta64(7, "D"), side="left")
    previous = t.shift(1)
    return pd.DataFrame({
        "posting_month": t.dt.strftime("%Y-%m"),
        "year": t.dt.year,
        "weekday": t.dt.day_name(),
        "is_weekend": t.dt.day_of_week >= 5,
        "hour": hour,
        "time_block": block,
        "days_since_start": (t - t.min()).dt.total_seconds() / 86400,
        "age_days": posts["age_days"],
        "posts_previous_7_days": earlier_week,
        "hours_since_previous_post": (t - previous).dt.total_seconds() / 3600,
    }, index=posts.index)


def source_type(posts):
    """not_shared, own (re-share of the page's own post), sti_legazpi, sti_network or other."""
    source = posts["shared_from"].fillna("")
    kind = pd.Series("other", index=posts.index)
    kind[source.str.contains(r"\bSTI\b")] = "sti_network"
    kind[source.str.contains(r"STI (?:College )?Legazpi")] = "sti_legazpi"
    kind[posts["is_shared"] & (source == "")] = "own"
    kind[~posts["is_shared"]] = "not_shared"
    return kind


def sharing_features(posts, prepared):
    return pd.DataFrame({
        "is_shared": posts["is_shared"],
        "source_type": source_type(posts),
        "credited_page": prepared["credited_page"].notna().to_numpy(),
    }, index=posts.index)


def media_features(posts):
    kind = pd.Series("none", index=posts.index)
    kind[posts["has_image"]] = "photos"
    kind[posts["has_video"]] = "video"
    count = posts["image_count"]
    band = pd.Series("no_photos", index=posts.index)
    photo = kind == "photos"
    band[photo & (count == 1)] = "1"
    band[photo & count.between(2, 9)] = "2-9"
    band[photo & (count >= 10)] = "10+"
    return pd.DataFrame({"media_type": kind, "image_band": band, "image_count": count,
                         "has_video": posts["has_video"]}, index=posts.index)


def caption_features(posts, prepared):
    text = prepared["feature_text"].fillna("").to_numpy()
    plain = [TOKENS.sub(" ", t) for t in text]
    letters = np.array([len(LETTER.findall(t)) for t in plain])
    upper = np.array([len(UPPER.findall(t)) for t in plain])
    return pd.DataFrame({
        "caption_chars": [len(t) for t in text],
        "caption_words": [len(WORD.findall(t)) for t in plain],
        "caption_truncated": posts["caption_truncated"],
        "hashtags": [len(HASHTAG.findall(t)) for t in plain],
        "links": prepared["links"].to_numpy(),
        "names_present": posts["names_masked"] > 0,
        "exclamations": [t.count("!") for t in plain],
        "questions": [t.count("?") for t in plain],
        "capital_share": np.divide(upper, letters, out=np.zeros(len(text)), where=letters > 0).round(4),
        "uses_filipino": pd.array([language.uses_filipino(t) for t in text], dtype="boolean"),
        "filipino_share": pd.array([language.filipino_share(t) for t in text], dtype="Float64").round(4),
        "page_update": posts["page_update"],
        "content_unavailable": posts["caption_unavailable"],
    }, index=posts.index)


def build(posts=None, prepared=None, check_evidence=True):
    """The feature table. Inputs default to the saved de-identified table and prepared text;
    check_evidence=False skips matching the calendar's evidence posts (for subsets of posts)."""
    posts = load_clean() if posts is None else posts.reset_index(drop=True)
    if prepared is None:
        prepared = pd.read_csv(text_features.OUTPUT, keep_default_na=False, na_values=[""])
    prepared = prepared.reset_index(drop=True)
    if list(prepared["post_id"]) != list(posts["post_id"]):
        raise ValueError(f"{text_features.OUTPUT.name} does not match the posts; rerun src/text_features.py")
    if not posts["posted_at"].is_monotonic_increasing:
        raise ValueError("posts must be in posting order")
    table = pd.concat([posts[["post_id", "posted_at"]], time_features(posts),
                       sharing_features(posts, prepared), media_features(posts),
                       caption_features(posts, prepared), posts[OUTCOMES]], axis=1)
    period, grade = calendar_periods.academic_period(posts["posted_at"], calendar_periods.load_breaks(posts if check_evidence else None))
    table.insert(table.columns.get_loc("days_since_start"), "academic_period", period)
    table.insert(table.columns.get_loc("days_since_start"), "break_evidence", grade)
    table["log_engagement"] = np.log1p(table["total_engagement"]).round(6)
    return table


def describe(table):
    """Distribution of every feature (no outcome relationships)."""
    numeric, categorical = {}, {}
    skip = {"post_id", "posted_at", "log_engagement", *OUTCOMES}
    for column in table.columns.difference(list(skip), sort=False):
        values = table[column]
        if values.dtype == bool or str(values.dtype) == "boolean":
            categorical[column] = {"true": int((values == True).sum()), "false": int((values == False).sum()),  # noqa: E712
                                   "missing": int(values.isna().sum())}
        elif pd.api.types.is_numeric_dtype(values) and column not in {"hour", "year"}:
            v = values.dropna()
            numeric[column] = {"missing": int(values.isna().sum()), "min": float(v.min()),
                               "median": float(v.median()), "mean": round(float(v.mean()), 3),
                               "max": float(v.max()), "share_nonzero": round(float((v != 0).mean()), 4)}
        else:
            categorical[column] = {str(k): int(n) for k, n in values.value_counts().sort_index().items()}
    return {"description": "Phase 3 feature distributions; written by src/features.py.",
            "posts": len(table), "columns": list(table.columns),
            "numeric": numeric, "categorical": categorical}


def main():
    table = build()
    table.to_csv(OUTPUT, index=False, encoding="utf-8")
    summary = describe(table)
    SUMMARY.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(ROOT).as_posix()}: {len(table):,} posts, {len(table.columns)} columns")
    print(f"Saved {SUMMARY.relative_to(ROOT).as_posix()}")
    for name, d in summary["numeric"].items():
        print(f"  {name:<26} median {d['median']:>8g}  mean {d['mean']:>9g}  max {d['max']:>9g}  "
              f"nonzero {d['share_nonzero']:.1%}  missing {d['missing']}")
    for name, d in summary["categorical"].items():
        if name != "posting_month":
            print(f"  {name:<26} {d}")


if __name__ == "__main__":
    main()
