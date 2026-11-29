"""Excludes posts too recent to have complete engagement and sets the time-based test split,
saved to configs/split.json.

Both rules were fixed before the engagement of recent posts was examined:

- Freshness: posts aged 0-6 and 7-13 days at the snapshot are compared with posts aged 14-60
  days. A band whose median total engagement is below 80% of the reference median is treated as
  still collecting engagement. If the 7-13 band fails, posts under 14 days are excluded from
  modeling; if only the 0-6 band fails, posts under 7 days; otherwise none.
- Test split: the test set is all remaining posts from the first day of the month that brings
  the test share closest to 20%. It is used once, for the final evaluation of the prediction
  model (RQ2); exploration and the association analyses use all posts.

The split is written once; later runs refuse to overwrite it unless --force is given with a
reason. The replaced split's summary is kept under "previous_versions".

Usage:
    python src/split.py
    python src/split.py --force --reason "why the split was re-made"
"""

import argparse
import json
import sys

import numpy as np
import pandas as pd

from data import MANIFEST, ROOT, SNAPSHOT, TIMEZONE, load_clean

SPLIT_FILE = ROOT / "configs" / "split.json"
SEED = 20261129
BANDS = {"0-6 days": (0, 7), "7-13 days": (7, 14)}
REFERENCE = (14, 61)  # ages 14 to 60 days
RATIO_LIMIT = 0.8
TEST_SHARE = 0.2
CV_SPLITS = 5
BOOTSTRAP = 5000


def in_age(posts, band):
    low, high = band
    return posts[(posts["age_days"] >= low) & (posts["age_days"] < high)]


def bootstrap_median_ci(values, rng):
    draws = rng.choice(values, size=(BOOTSTRAP, len(values)), replace=True)
    return [float(x) for x in np.percentile(np.median(draws, axis=1), [2.5, 97.5])]


def freshness(posts):
    """Medians per age band and the resulting minimum age for modeling (days)."""
    rng = np.random.default_rng(SEED)
    reference = in_age(posts, REFERENCE)["total_engagement"].to_numpy()
    ref_median = float(np.median(reference))
    bands = {}
    for name, band in BANDS.items():
        values = in_age(posts, band)["total_engagement"].to_numpy()
        median = float(np.median(values))
        bands[name] = {"posts": len(values), "median": median,
                       "median_95ci": bootstrap_median_ci(values, rng),
                       "ratio_to_reference": round(median / ref_median, 3),
                       "incomplete": median < RATIO_LIMIT * ref_median}
    min_age = 14 if bands["7-13 days"]["incomplete"] else 7 if bands["0-6 days"]["incomplete"] else 0
    result = {"reference": {"ages": "14-60 days", "posts": len(reference), "median": ref_median,
                            "median_95ci": bootstrap_median_ci(reference, rng)},
              "bands": bands, "min_age_days": min_age}
    return result


def choose_cutoff(model_posts):
    """First day of the month whose test share is closest to TEST_SHARE."""
    months = pd.period_range(model_posts["posted_at"].min(), model_posts["posted_at"].max(), freq="M")
    starts = [m.start_time for m in months[1:]]
    shares = [(model_posts["posted_at"] >= s).mean() for s in starts]
    best = int(np.argmin([abs(s - TEST_SHARE) for s in shares]))
    return starts[best]


SUMMARY_FIELDS = ["raw_sha256", "freshness", "test_start", "counts", "train_period", "test_period"]


def previous_versions(reason):
    """Earlier splits, plus a summary of the one being replaced."""
    old = json.loads(SPLIT_FILE.read_text(encoding="utf-8"))
    summary = {k: old[k] for k in SUMMARY_FIELDS}
    summary["freshness"] = {"min_age_days": old["freshness"]["min_age_days"]}
    return old.get("previous_versions", []) + [{**summary, "replaced_because": reason}]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="replace the frozen split")
    parser.add_argument("--reason", help="why the split was re-made (required with --force)")
    args = parser.parse_args()
    previous = []
    if SPLIT_FILE.exists():
        if not args.force:
            print(f"{SPLIT_FILE.name} already exists; the split is frozen. "
                  "Use --force --reason \"...\" to rewrite it.")
            sys.exit(1)
        if not args.reason:
            print("--force requires --reason, recorded with the replaced split.")
            sys.exit(1)
        previous = previous_versions(args.reason)

    posts = load_clean()
    fresh = freshness(posts)
    too_fresh = posts[posts["age_days"] < fresh["min_age_days"]]
    model_posts = posts.drop(too_fresh.index)
    cutoff = choose_cutoff(model_posts)
    test = model_posts[model_posts["posted_at"] >= cutoff]
    train = model_posts[model_posts["posted_at"] < cutoff]

    split = {
        "description": "Posts excluded as too recent, and the time-based test split for the "
                       "prediction model (RQ2). Exploration and association analyses use all "
                       "posts. The test set is used once, for the final evaluation.",
        "raw_sha256": json.loads(MANIFEST.read_text(encoding="utf-8"))["sha256"],
        "snapshot": SNAPSHOT.date().isoformat(),
        "timezone": TIMEZONE,
        "seed": SEED,
        "freshness_rule": f"band median below {RATIO_LIMIT:.0%} of the median for ages 14-60 days",
        "freshness": fresh,
        "excluded_too_recent_ids": [int(i) for i in too_fresh["post_id"]],
        "test_rule": f"all remaining posts from the first day of the month that brings the test "
                     f"share closest to {TEST_SHARE:.0%}",
        "test_start": cutoff.date().isoformat(),
        "counts": {"all": len(posts), "too_recent": len(too_fresh), "train": len(train),
                   "test": len(test)},
        "train_period": [f"{train['posted_at'].min():%Y-%m-%d}", f"{train['posted_at'].max():%Y-%m-%d}"],
        "test_period": [f"{test['posted_at'].min():%Y-%m-%d}", f"{test['posted_at'].max():%Y-%m-%d}"],
        "cross_validation": {"method": "expanding-window time series split on the training posts",
                             "splits": CV_SPLITS},
        "test_ids": [int(i) for i in test["post_id"]],
        "previous_versions": previous,
    }
    SPLIT_FILE.write_text(json.dumps(split, indent=1) + "\n", encoding="utf-8")

    print("FRESHNESS (total engagement)")
    ref = fresh["reference"]
    print(f"  reference 14-60 days   {ref['posts']:>4} posts  median {ref['median']:>6.1f}  "
          f"95% CI {ref['median_95ci'][0]:.1f}-{ref['median_95ci'][1]:.1f}")
    for name, band in fresh["bands"].items():
        print(f"  {name:<22} {band['posts']:>4} posts  median {band['median']:>6.1f}  "
              f"95% CI {band['median_95ci'][0]:.1f}-{band['median_95ci'][1]:.1f}  "
              f"ratio {band['ratio_to_reference']:.2f}  "
              f"{'incomplete' if band['incomplete'] else 'complete'}")
    print(f"  posts excluded as too recent: {len(too_fresh)} (under {fresh['min_age_days']} days)")
    print("\nSPLIT")
    print(f"  train {len(train):,} posts  {split['train_period'][0]} to {split['train_period'][1]}")
    print(f"  test  {len(test):,} posts  {split['test_period'][0]} to {split['test_period'][1]}  "
          f"({len(test) / len(model_posts):.1%} of modeling posts, from {split['test_start']})")
    print(f"\nSaved {SPLIT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
