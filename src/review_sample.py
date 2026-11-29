"""Draws the random sample of cleaned captions for the manual de-identification review, and
summarizes the recorded reviews.

The sample is written to data/private/review_sample.txt (not committed). Each review is
recorded in configs/deid_review.json with the SHA-256 of the raw file it was made on, the
sampled post ids, and the post ids of captions that still contained a personal name or had a
non-name masked. Earlier reviews are kept as a record; the summary reports the review of the
current raw file.

Usage:
    python src/review_sample.py            # write the sample for reading
    python src/review_sample.py --summary  # rates with Wilson intervals for every review
"""

import json
import sys

import pandas as pd

import deidentify
from data import MANIFEST, ROOT
from stats import wilson

REVIEW = ROOT / "configs" / "deid_review.json"
SAMPLE_FILE = deidentify.PRIVATE / "review_sample.txt"
SEED, SIZE = 20261129, 100


def draw_sample():
    clean = pd.read_csv(deidentify.OUTPUT, keep_default_na=False, na_values=[""])
    eligible = clean[clean["caption_clean"].notna()]
    return eligible.sample(SIZE, random_state=SEED).sort_values("post_id")


def rate_line(label, count, n):
    low, high = wilson(count, n)
    return f"  {label:<38} {count} of {n} ({count / n:.1%}; 95% Wilson interval {low:.1%} to {high:.1%})"


def summary():
    reviews = json.loads(REVIEW.read_text(encoding="utf-8"))["reviews"]
    raw_sha = json.loads(MANIFEST.read_text(encoding="utf-8"))["sha256"]
    current = [r for r in reviews if r["raw_sha256"] == raw_sha]
    if not current:
        print("No recorded review of the current raw file.")
        sys.exit(1)
    if list(draw_sample()["post_id"]) != current[-1]["post_ids"]:
        print("The recorded review of the current raw file does not match the current sample.")
        sys.exit(1)
    for review in reviews:
        n = review["sample_size"]
        status = "current" if review is current[-1] else "earlier, superseded"
        print(f"{review['name']} ({review['date']}, raw file {review['raw_sha256'][:12]}..., {status})")
        if "captions_with_mask" in review:
            print(f"  captions in the sample containing [NAME]: {review['captions_with_mask']}")
        print(rate_line("Captions with a residual personal name:", len(review["residual_name_post_ids"]), n))
        print(rate_line("Captions with a non-name masked:", len(review["over_masked_post_ids"]), n))


def main():
    if "--summary" in sys.argv:
        summary()
        return

    sample = draw_sample()
    with open(SAMPLE_FILE, "w", encoding="utf-8") as f:
        for _, row in sample.iterrows():
            f.write(f"[{row['post_id']}] {row['caption_clean']}\n\n")
    with_mask = int(sample["caption_clean"].str.contains(deidentify.captions.MASK, regex=False).sum())
    print(f"Saved {SAMPLE_FILE.relative_to(ROOT).as_posix()} ({SIZE} captions, seed {SEED}; "
          f"{with_mask} contain {deidentify.captions.MASK})")
    print("Post ids:", json.dumps([int(i) for i in sample["post_id"]]))


if __name__ == "__main__":
    main()
