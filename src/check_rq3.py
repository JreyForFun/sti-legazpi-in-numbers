"""Checks of the RQ3 analysis: codebook unchanged and committed before the labels, labels valid and
text-free, keyword baseline as in the codebook, classifier and H6 results reproduced.

Usage:
    python src/check_rq3.py
"""

import json
import math
import re
import subprocess
import sys

import numpy as np
import pandas as pd

import categories as cat
import rq3_classifier as rc
import rq3_h6 as h6
from data import ROOT

CODEBOOK = ROOT / "docs" / "codebook.md"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.split()


def has_nan(value):
    if isinstance(value, dict):
        return any(has_nan(v) for v in value.values())
    if isinstance(value, list):
        return any(has_nan(v) for v in value)
    return isinstance(value, float) and math.isnan(value)


def codebook_keywords():
    """The keyword table of the codebook as {category: [keywords]}."""
    rows = re.findall(r"^\| ([A-Z][^|]+?) \| ([a-z][^|]+?) \|$", CODEBOOK.read_text(encoding="utf-8"), re.M)
    return {name.strip(): [k.strip() for k in words.split(",")] for name, words in rows}


def close(a, b, path=""):
    """Paths where two structures differ; p-values compared to a relative 1e-9."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [d for k in set(a) | set(b) for d in close(a.get(k), b.get(k), f"{path}/{k}")]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in close(x, y, f"{path}/{i}")]
    if path.rsplit("/", 1)[-1] == "p" and isinstance(a, float) and isinstance(b, float):
        return [] if math.isclose(a, b, rel_tol=1e-9) else [path]
    return [] if a == b else [path]


def main():
    labels = json.loads(cat.LABELS.read_text(encoding="utf-8"))
    classifier = json.loads(rc.RESULTS.read_text(encoding="utf-8"))
    h6_saved = json.loads(h6.RESULTS.read_text(encoding="utf-8"))

    codebook_commits = git("log", "--format=%h", "--", "docs/codebook.md")
    codebook_time = git("log", "--reverse", "--format=%ct", "--", "docs/codebook.md")
    labels_time = git("log", "--reverse", "--format=%ct", "--", "configs/category_labels.json")
    order_ok = bool(codebook_time) and bool(labels_time) and int(codebook_time[0]) < int(labels_time[0])

    sample, second = cat.draw_samples()
    eligible = set(cat.eligible_posts()["post_id"])
    labels_ok = (labels["post_ids"] == [int(i) for i in sample["post_id"]] and len(set(labels["post_ids"])) == 200
                 and set(labels["post_ids"]) <= eligible and set(labels["primary"]) <= set(cat.CATEGORIES)
                 and labels["second_coder_post_ids"] == [int(i) for i in second["post_id"]]
                 and labels["second"] is None and "second_coding" in labels
                 and all(isinstance(v, (int, str)) for v in labels["primary"] + labels["post_ids"]))

    ids, text, y = rc.labeled()
    fresh = rc.cross_validate(text, y)
    best, chosen = rc.select(fresh)
    final = rc.tfidf_model(float(chosen.split("=")[1])).fit(text, y)
    posts = cat.eligible_posts()
    saved_predictions = pd.read_csv(rc.PREDICTIONS)
    predictions_ok = list(final.predict(posts["feature_text"].fillna("").to_numpy())) == list(saved_predictions["predicted"])

    table = h6.load_table()
    main_fresh = h6.fit(table)
    ignored = subprocess.run(["git", "check-ignore", "-q", str(rc.PREDICTIONS)], cwd=ROOT).returncode == 0

    results = [
        ("Codebook unchanged", len(codebook_commits) == 1, f"docs/codebook.md has {len(codebook_commits)} commit ({', '.join(codebook_commits)})"),
        ("Codebook before labels", order_ok, "the codebook was committed before the first labels"),
        ("Labels valid", labels_ok, "200 sampled posts, valid categories, ids and labels only; second coding recorded as not done"),
        ("Keyword baseline as in the codebook", codebook_keywords() == rc.KEYWORDS, "the keyword lists in src/rq3_classifier.py match docs/codebook.md"),
        ("Classifier reproduced", fresh == classifier["models"] and chosen == classifier["selection"]["selected"]
         and best == classifier["selection"]["best_mean"] and predictions_ok,
         f"cross-validation, selection ({chosen}) and the predictions of {len(posts):,} posts"),
        ("H6 reproduced", not close(main_fresh, h6_saved["main"]),
         f"main H6 analysis with {h6.BOOTSTRAP:,} bootstrap refits (p-value to a relative 1e-9)"),
        ("Valid results files", not has_nan(classifier) and not has_nan(h6_saved), "no undefined numbers stored as NaN"),
        ("Predictions not committed", ignored, f"{rc.PREDICTIONS.relative_to(ROOT).as_posix()} is git-ignored"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    m = h6_saved["main"]
    print(f"NOTE  Classifier: macro-F1 {classifier['models'][chosen]['macro_f1']} (keyword rules "
          f"{classifier['models']['keyword rules']['macro_f1']})")
    print(f"NOTE  H6: {m['percent']:+.1f}% ({m['percent_95ci'][0]:+.1f}% to {m['percent_95ci'][1]:+.1f}%), p {m['p']:.3f}, "
          f"{'supported' if m['supported'] else 'not supported'}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
