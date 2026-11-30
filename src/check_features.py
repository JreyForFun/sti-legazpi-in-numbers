"""Checks of the feature table (data/processed/features.csv): reproducible, no text, no
information from engagement or from later posts, and values in range.

Two leakage tests: the features are rebuilt from the posts before the test period only (as if
later posts did not exist) and must be identical for those posts; and the features are rebuilt
with the engagement counts shuffled and must not change.

Usage:
    python src/check_features.py
"""

import io
import json
import subprocess
import sys

import numpy as np
import pandas as pd

import features
import text_features
from data import ROOT, load_clean

CUTOFF = pd.Timestamp("2026-07-01")  # start of the test period (configs/split.json)
OUTCOME_COLUMNS = features.OUTCOMES + ["log_engagement"]
LABELS = {
    "weekday": set(features.WEEKDAYS),
    "time_block": set(features.TIME_BLOCKS),
    "source_type": {"not_shared", "own", "sti_legazpi", "sti_network", "other"},
    "media_type": {"none", "photos", "video"},
    "image_band": {"no_photos", "1", "2-9", "10+"},
    "academic_period": {"class", "break"},
    "break_evidence": {"documented", "approximate", "assumed"},
}


def as_csv(table):
    """The table as CSV text, with line endings evened out (pandas writes the system's)."""
    buffer = io.StringIO()
    table.to_csv(buffer, index=False)
    return buffer.getvalue().replace(chr(13) + chr(10), chr(10))


def inputs_only(table):
    return table.drop(columns=OUTCOME_COLUMNS)


def main():
    if not features.OUTPUT.exists():
        print("FAIL  Output: run src/features.py first")
        sys.exit(1)
    saved_text = features.OUTPUT.read_text(encoding="utf-8")
    saved = pd.read_csv(features.OUTPUT, parse_dates=["posted_at"], dtype={"uses_filipino": "boolean"})
    posts = load_clean()
    prepared = pd.read_csv(text_features.OUTPUT, keep_default_na=False, na_values=[""])
    full = features.build(posts, prepared)

    early = posts["posted_at"] < CUTOFF
    partial = features.build(posts[early], prepared[early.to_numpy()], check_evidence=False)
    shuffled = posts.copy()
    rng = np.random.default_rng(20261129)
    for column in ["reactions", "comments", "shares", "total_engagement"]:
        shuffled[column] = rng.permutation(shuffled[column].to_numpy())
    from_shuffled = features.build(shuffled, prepared)

    text_columns = [c for c in saved.columns if saved[c].dtype == object or str(saved[c].dtype) == "str"]
    bad_labels = {c: sorted(set(saved[c].dropna()) - allowed) for c, allowed in LABELS.items()
                  if set(saved[c].dropna()) - allowed}
    counts = ["posts_previous_7_days", "image_count", "caption_chars", "caption_words", "hashtags",
              "links", "exclamations", "questions"]
    share = saved["filipino_share"]
    photos = saved["media_type"] == "photos"
    ranges_ok = all([
        saved["hour"].between(0, 23).all(),
        (saved[counts] >= 0).all().all(),
        saved["capital_share"].between(0, 1).all(),
        share.dropna().between(0, 1).all(),
        (share.isna() == saved["uses_filipino"].isna()).all(),
        ((saved["image_band"] == "no_photos") == ~photos).all(),
        ((saved["academic_period"] == "break") == saved["break_evidence"].notna()).all(),
        (saved["hours_since_previous_post"].iloc[1:] > 0).all(),
    ])
    summary = json.loads(features.SUMMARY.read_text(encoding="utf-8"))
    ignored = subprocess.run(["git", "check-ignore", "-q", str(features.OUTPUT)], cwd=ROOT).returncode == 0

    results = [
        ("Reproducible", as_csv(full) == saved_text and features.describe(full) == summary,
         "a fresh build gives the saved table and summary"),
        ("Same posts in posting order", list(saved["post_id"]) == list(posts["post_id"])
         and saved["posted_at"].is_monotonic_increasing, f"{len(saved):,} posts"),
        ("No text columns", set(text_columns) <= set(LABELS) | {"posting_month"} and not bad_labels,
         f"{len(text_columns)} label columns, every value from its fixed set" if not bad_labels
         else f"unexpected labels: {bad_labels}"),
        ("No information from later posts",
         as_csv(inputs_only(partial)) == as_csv(inputs_only(full[early.to_numpy()])),
         f"features of the {int(early.sum()):,} posts before {CUTOFF:%Y-%m-%d} are identical when later posts are removed"),
        ("No information from engagement", as_csv(inputs_only(from_shuffled)) == as_csv(inputs_only(full)),
         "shuffling the engagement counts leaves every input feature unchanged"),
        ("Values in range", bool(ranges_ok),
         "hours, counts, shares and consistency of media, language and period columns"),
        ("Output not committed", ignored, f"{features.OUTPUT.relative_to(ROOT).as_posix()} is git-ignored"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    print(f"NOTE  {len(saved.columns)} columns: {len(saved.columns) - len(OUTCOME_COLUMNS) - 2} features, "
          f"{len(OUTCOME_COLUMNS)} outcomes, post id and posting time")
    cat = summary["categorical"]
    print(f"NOTE  Uses Filipino or Bikol: {cat['uses_filipino']}; academic period: {cat['academic_period']}")
    print(f"NOTE  Source type: {cat['source_type']}; media type: {cat['media_type']}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
