"""Draws the random sample of cleaned captions for the manual de-identification review, and
summarizes the recorded review.

The sample is written to data/private/review_sample.txt (not committed). The reviewer records
the post ids of captions that still contain a personal name in configs/deid_review.json.

Usage:
    python src/review_sample.py            # write the sample for reading
    python src/review_sample.py --summary  # residual-name rate with a Wilson interval
"""

import json
import sys

import pandas as pd

import deidentify
from data import ROOT
from stats import wilson

REVIEW = ROOT / "configs" / "deid_review.json"
SAMPLE_FILE = deidentify.PRIVATE / "review_sample.txt"
SEED, SIZE = 20261129, 100


def draw_sample():
    clean = pd.read_csv(deidentify.OUTPUT, keep_default_na=False, na_values=[""])
    eligible = clean[clean["caption_clean"].notna()]
    return eligible.sample(SIZE, random_state=SEED).sort_values("post_id")


def main():
    if "--summary" in sys.argv:
        review = json.loads(REVIEW.read_text(encoding="utf-8"))
        sample_ids = list(draw_sample()["post_id"])
        if sample_ids != review["post_ids"]:
            print("The recorded review does not match the current sample.")
            sys.exit(1)
        residual = len(review["residual_name_post_ids"])
        low, high = wilson(residual, SIZE)
        print(f"Captions with a residual personal name: {residual} of {SIZE} "
              f"({residual / SIZE:.1%}; 95% Wilson interval {low:.1%} to {high:.1%})")
        over = len(review["over_masked_post_ids"])
        low, high = wilson(over, SIZE)
        print(f"Captions with a non-name masked:        {over} of {SIZE} "
              f"({over / SIZE:.1%}; 95% Wilson interval {low:.1%} to {high:.1%})")
        return

    sample = draw_sample()
    with open(SAMPLE_FILE, "w", encoding="utf-8") as f:
        for _, row in sample.iterrows():
            f.write(f"[{row['post_id']}] {row['caption_clean']}\n\n")
    print(f"Saved {SAMPLE_FILE.relative_to(ROOT).as_posix()} ({SIZE} captions, seed {SEED})")
    print("Post ids:", json.dumps([int(i) for i in sample["post_id"]]))


if __name__ == "__main__":
    main()
