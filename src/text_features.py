"""Prepares the caption text used for caption features (Phase 3) from the de-identified captions.

Removes text captured with the caption (a repeated copy of the caption, a page-suggestion block,
a closing page credit), collapses letter-spaced headings and replaces links with [LINK]. The
output keeps caption text and therefore stays in data/processed/ (not committed).

Usage:
    python src/text_features.py
"""

import pandas as pd

import captions
from data import CLEAN_CSV, PROCESSED, ROOT

OUTPUT = PROCESSED / "feature_text.csv"


def page_names(clean):
    """Every page name in the source and page-name columns of the de-identified table."""
    names = set()
    for column in ["shared_from", "all_page_names"]:
        for value in clean[column].dropna():
            names.update(part.strip() for part in value.split(";") if part.strip())
    return names


def build(clean):
    pages = page_names(clean)
    rows = []
    for post_id, text in zip(clean["post_id"], clean["caption_clean"].fillna("")):
        cleaned, info = captions.feature_text(text, pages)
        rows.append({"post_id": post_id, "feature_text": cleaned, **info})
    return pd.DataFrame(rows)


def main():
    clean = pd.read_csv(CLEAN_CSV, keep_default_na=False, na_values=[""])
    table = build(clean)
    table.to_csv(OUTPUT, index=False, encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(ROOT).as_posix()}: {len(table):,} posts; "
          f"repeated copies removed {int(table['repeat_removed'].sum())}, page-suggestion blocks "
          f"{int(table['suggestion_removed'].sum())}, page credits {int(table['credited_page'].notna().sum())}, "
          f"letter-spaced headings {int(table['spaced_headings'].sum())}, links {int(table['links'].sum())}")


if __name__ == "__main__":
    main()
