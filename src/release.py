"""Builds the released dataset: one row per post with the derived features, the outcomes, the post
category and the train/test assignment. No caption text and no page names are included.

Writes data/release/sti_legazpi_posts_features.csv (CC BY 4.0; columns described in
docs/data_dictionary.md).

Usage:
    python src/release.py
"""

import json

import pandas as pd

from data import ROOT

RELEASE = ROOT / "data" / "release" / "sti_legazpi_posts_features.csv"
FEATURES = ROOT / "data" / "processed" / "features.csv"
CATEGORIES = ROOT / "data" / "processed" / "categories.csv"
SPLIT = ROOT / "configs" / "split.json"
COLUMNS = [
    "post_id", "posted_at", "split", "year", "posting_month", "weekday", "is_weekend", "hour", "time_block",
    "academic_period", "break_evidence", "days_since_start", "age_days", "posts_previous_7_days",
    "hours_since_previous_post", "is_shared", "source_type", "credited_page", "media_type", "image_band",
    "image_count", "has_video", "caption_chars", "caption_words", "caption_truncated", "hashtags", "links",
    "names_present", "exclamations", "questions", "capital_share", "uses_filipino", "filipino_share",
    "page_update", "content_unavailable", "category", "category_source", "reactions", "comments", "shares",
    "total_engagement", "log_engagement",
]


def build():
    features = pd.read_csv(FEATURES, dtype={"uses_filipino": "boolean"})
    categories = pd.read_csv(CATEGORIES)
    test_ids = set(json.loads(SPLIT.read_text(encoding="utf-8"))["test_ids"])
    table = features.merge(categories[["post_id", "category", "hand_label"]], on="post_id", how="left")
    table["category_source"] = "none"
    table.loc[table["category"].notna(), "category_source"] = "predicted"
    table.loc[table["hand_label"].notna(), "category_source"] = "hand"
    table["split"] = table["post_id"].map(lambda i: "test" if i in test_ids else "train")
    for column in ["days_since_start", "age_days", "hours_since_previous_post"]:
        table[column] = table[column].round(4)
    return table[COLUMNS]


def main():
    table = build()
    RELEASE.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(RELEASE, index=False, encoding="utf-8", lineterminator="\n")
    print(f"Saved {RELEASE.relative_to(ROOT).as_posix()}: {len(table):,} posts, {len(table.columns)} columns; "
          f"category sources {table['category_source'].value_counts().to_dict()}; "
          f"split {table['split'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
