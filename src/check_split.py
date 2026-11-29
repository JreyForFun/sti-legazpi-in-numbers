"""Checks of the frozen time split in configs/split.json.

Usage:
    python src/check_split.py
"""

import json
import subprocess
import sys

import split
from data import MANIFEST, ROOT, load_clean


def main():
    config = json.loads(split.SPLIT_FILE.read_text(encoding="utf-8"))
    posts = load_clean()
    start = config["test_start"]
    too_recent = set(config["excluded_too_recent_ids"])
    model = posts[~posts["post_id"].isin(too_recent)]
    test_ids = set(config["test_ids"])
    train = model[~model["post_id"].isin(test_ids)]
    test = model[model["post_id"].isin(test_ids)]

    raw_sha = json.loads(MANIFEST.read_text(encoding="utf-8"))["sha256"]
    recomputed = split.freshness(posts)
    expected_test = set(model.loc[model["posted_at"] >= start, "post_id"])
    share = len(test) / len(model)
    refused = subprocess.run([sys.executable, str(ROOT / "src" / "split.py")],
                             capture_output=True).returncode != 0
    results = [
        ("Same raw data", config["raw_sha256"] == raw_sha, "split made from the manifest's file"),
        ("Freshness reproduced", recomputed == config["freshness"],
         f"minimum age {recomputed['min_age_days']} days; "
         f"{len(too_recent)} posts excluded as too recent"),
        ("Test set is every post from the start date", test_ids == expected_test,
         f"{len(test_ids)} test posts from {start}"),
        ("Train and test disjoint and complete",
         not set(train["post_id"]) & test_ids and len(train) + len(test) + len(too_recent) == len(posts),
         f"{len(train):,} + {len(test)} + {len(too_recent)} = {len(posts):,}"),
        ("Every training post is older than every test post",
         train["posted_at"].max() < test["posted_at"].min(),
         f"last train {train['posted_at'].max():%Y-%m-%d %H:%M}, "
         f"first test {test['posted_at'].min():%Y-%m-%d %H:%M}"),
        ("Test share near 20%", 0.15 <= share <= 0.25, f"{share:.1%}"),
        ("Start date reproduced", split.choose_cutoff(model).date().isoformat() == start,
         f"first day of month closest to 20%: {start}"),
        ("Frozen split not overwritten", refused, "a second run without --force is refused"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    print(f"NOTE  Median total engagement: train {train['total_engagement'].median():.0f}, "
          f"test {test['total_engagement'].median():.0f}")
    print(f"NOTE  Test period {config['test_period'][0]} to {config['test_period'][1]}; "
          f"train period {config['train_period'][0]} to {config['train_period'][1]}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
