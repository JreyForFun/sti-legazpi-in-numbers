"""Checks of the released dataset (data/release/): reproducible, every column documented, no text,
consistent with the processed tables and the category labels, and its checksum on record.

Usage:
    python src/check_release.py
"""

import hashlib
import io
import json
import re
import sys

import pandas as pd

import check_features as cf
import release
from data import ROOT

DICTIONARY = ROOT / "docs" / "data_dictionary.md"
NOTICE = release.RELEASE.parent / "README.md"
LABELS = {**cf.LABELS, "split": {"train", "test"}, "category_source": {"hand", "predicted", "none"},
          "category": {"Achievement", "Event", "Enrollment and admissions", "Advisory", "Greeting and observance",
                       "Feature and engagement", "Other"}}


def documented_columns():
    return re.findall(r"^\| `([a-z_0-9]+)` \|", DICTIONARY.read_text(encoding="utf-8"), re.M)


def main():
    text = release.RELEASE.read_text(encoding="utf-8")
    buffer = io.StringIO()
    fresh = release.build()
    fresh.to_csv(buffer, index=False, lineterminator="\n")
    saved = pd.read_csv(release.RELEASE, dtype={"uses_filipino": "boolean"})

    label_columns = [c for c in saved.columns if saved[c].dtype == object or str(saved[c].dtype) == "str"]
    allowed = set(LABELS) | {"posted_at", "posting_month"}
    bad = {c: sorted(set(saved[c].dropna()) - LABELS[c]) for c in LABELS if c in saved
           and set(saved[c].dropna()) - LABELS[c]}
    formats_ok = (saved["posting_month"].str.fullmatch(r"\d{4}-\d{2}").all()
                  and saved["posted_at"].str.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}").all())

    features = pd.read_csv(cf.features.OUTPUT, dtype={"uses_filipino": "boolean"})
    shared_columns = [c for c in saved.columns if c in features.columns and c not in
                      ("days_since_start", "age_days", "hours_since_previous_post", "posted_at")]
    same_features = all(saved[c].equals(features[c]) for c in shared_columns)
    labels = json.loads((ROOT / "configs" / "category_labels.json").read_text(encoding="utf-8"))
    hand = saved.set_index("post_id").loc[labels["post_ids"]]
    hand_ok = (list(hand["category"]) == labels["primary"]) and (hand["category_source"] == "hand").all()
    split = json.loads(release.SPLIT.read_text(encoding="utf-8"))
    split_ok = set(saved.loc[saved["split"] == "test", "post_id"]) == set(split["test_ids"])

    digest = hashlib.sha256(release.RELEASE.read_bytes()).hexdigest()
    notice = NOTICE.read_text(encoding="utf-8") if NOTICE.exists() else ""

    results = [
        ("Reproducible", buffer.getvalue() == text, "a fresh build gives the released file"),
        ("Every column documented", documented_columns() == list(saved.columns),
         f"{len(saved.columns)} columns, in order, in docs/data_dictionary.md"),
        ("No text", set(label_columns) <= allowed and not bad and formats_ok,
         f"{len(label_columns)} label columns, every value from its fixed set or format" if not bad else f"unexpected: {bad}"),
        ("Rows", len(saved) == 1850 and saved["post_id"].is_unique, f"{len(saved):,} posts, unique ids"),
        ("Consistent with the feature table", same_features, f"{len(shared_columns)} columns equal to data/processed/features.csv"),
        ("Hand labels as recorded", hand_ok, f"{len(labels['post_ids'])} hand-labeled posts match configs/category_labels.json"),
        ("Split as frozen", split_ok, f"{len(split['test_ids'])} test posts as in configs/split.json"),
        ("License and checksum on record", "CC BY 4.0" in notice and digest in notice,
         f"data/release/README.md states CC BY 4.0 and SHA-256 {digest[:12]}..."),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print(f"\nNOTE  SHA-256 {digest}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
