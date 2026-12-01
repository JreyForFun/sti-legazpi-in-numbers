"""Hand labels of post categories (docs/codebook.md): the labeling sample, the coding sheets and
the agreement between the two coders.

The sample is 200 posts drawn at random from the posts whose prepared caption has at least three
words; the second coder labels a random 60 of them. Sheets with caption text are written to
data/private/ (not committed); labels are recorded as post ids and categories in
configs/category_labels.json.

Usage:
    python src/categories.py --sample      # write the coding sheets
    python src/categories.py --agreement   # read the second coder's sheet; kappa and confusion table
"""

import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

import features
import text_features
from data import ROOT
from deidentify import PRIVATE
from stats import wilson

LABELS = ROOT / "configs" / "category_labels.json"
PRIMARY_SHEET = PRIVATE / "primary_sheet.txt"
SECOND_SHEET = PRIVATE / "second_coder_sheet.csv"
SEED = 20261129
SAMPLE_SIZE, SECOND_SIZE = 200, 60
BOOTSTRAP = 5000
CATEGORIES = ["Achievement", "Event", "Enrollment and admissions", "Advisory", "Greeting and observance",
              "Feature and engagement", "Other"]


def eligible_posts():
    """Posts with at least three caption words, with their prepared caption text."""
    table = pd.read_csv(features.OUTPUT, dtype={"uses_filipino": "boolean"})
    text = pd.read_csv(text_features.OUTPUT, keep_default_na=False, na_values=[""])
    merged = table[["post_id", "uses_filipino"]].merge(text[["post_id", "feature_text"]], on="post_id")
    return merged[merged["uses_filipino"].notna()].reset_index(drop=True)


def draw_samples():
    """The 200-post sample in reading order, and the 60 posts for the second coder."""
    sample = eligible_posts().sample(SAMPLE_SIZE, random_state=SEED).reset_index(drop=True)
    second = sample.sample(SECOND_SIZE, random_state=SEED).reset_index(drop=True)
    return sample, second


def write_sheets():
    sample, second = draw_samples()
    with open(PRIMARY_SHEET, "w", encoding="utf-8") as f:
        for _, row in sample.iterrows():
            f.write(f"[{row['post_id']}] {row['feature_text']}" + chr(10) * 2)
    second.assign(category="")[["post_id", "feature_text", "category"]].to_csv(SECOND_SHEET, index=False, encoding="utf-8-sig")
    print(f"Saved {PRIMARY_SHEET.relative_to(ROOT).as_posix()} ({len(sample)} posts) and "
          f"{SECOND_SHEET.relative_to(ROOT).as_posix()} ({len(second)} posts, category column empty)")
    print("Categories:", "; ".join(CATEGORIES))


def agreement():
    record = json.loads(LABELS.read_text(encoding="utf-8"))
    _, second = draw_samples()
    sheet = pd.read_csv(SECOND_SHEET, keep_default_na=False, encoding="utf-8-sig")
    sheet["category"] = sheet["category"].str.strip()
    lookup = {c.lower(): c for c in CATEGORIES}
    sheet["category"] = sheet["category"].str.lower().map(lookup)
    if list(sheet["post_id"]) != list(second["post_id"]):
        sys.exit("The second coder's sheet does not match the drawn sample.")
    if sheet["category"].isna().any():
        missing = sheet.loc[sheet["category"].isna(), "post_id"].tolist()
        sys.exit(f"Rows without a valid category (post ids): {missing}")
    primary = dict(zip(record["post_ids"], record["primary"]))
    a = np.array([primary[i] for i in sheet["post_id"]])
    b = sheet["category"].to_numpy()
    kappa = cohen_kappa_score(a, b)
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(BOOTSTRAP):
        idx = rng.integers(0, len(a), len(a))
        if len(set(a[idx]) | set(b[idx])) > 1:
            draws.append(cohen_kappa_score(a[idx], b[idx]))
    low, high = np.percentile(draws, [2.5, 97.5])
    agree = int((a == b).sum())
    wl, wh = wilson(agree, len(a))
    record["second"] = {"post_ids": [int(i) for i in sheet["post_id"]], "labels": list(b)}
    record["agreement"] = {"posts": len(a), "raw_agreement": round(agree / len(a), 4),
                           "raw_agreement_95ci": [round(wl, 4), round(wh, 4)],
                           "cohen_kappa": round(float(kappa), 4),
                           "cohen_kappa_95ci": [round(float(low), 4), round(float(high), 4)],
                           "confusion": pd.crosstab(pd.Series(a, name="primary"), pd.Series(b, name="second"))
                           .to_dict()}
    LABELS.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(pd.crosstab(pd.Series(a, name="primary"), pd.Series(b, name="second")))
    print(f"Raw agreement {agree} of {len(a)} ({agree / len(a):.1%}; 95% Wilson {wl:.1%} to {wh:.1%}); "
          f"Cohen's kappa {kappa:.3f} (95% bootstrap {low:.3f} to {high:.3f})")


def main():
    if "--sample" in sys.argv:
        write_sheets()
    elif "--agreement" in sys.argv:
        agreement()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
