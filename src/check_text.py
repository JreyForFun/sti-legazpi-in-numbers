"""Checks of the caption text prepared for features (src/text_features.py).

Usage:
    python src/check_text.py
"""

import subprocess
import sys

import pandas as pd

import captions
import text_features
from data import CLEAN_CSV, ROOT

PAGES = {"Example Page", "STI (Official Fan Page)"}


def check_rules():
    """The clean-up rules on constructed examples with known answers."""
    caption = "Wishing every student a calm and steady exam week ahead"
    cases = [
        ("A D V I S O R Y Classes resume", "ADVISORY Classes resume"),
        ("Apply at https://apply.example.edu/now today", "Apply at [LINK] today"),
        ("Visit example.edu for details.", "Visit [LINK] for details."),
        (f"{caption} {caption} 📝 STI (Official Fan Page) ·", caption),
        ("Congrats to all! Some Page · A Tagline Other Page · Follow Jun 23", "Congrats to all!"),
        ("Happy Teachers' Day! Example Page ·", "Happy Teachers' Day!"),
        ("Pageant night: Ms Lady (Title 2021) · Mr and Ms", "Pageant night: Ms Lady (Title 2021) · Mr and Ms"),
        ("A regular caption, with nothing to change.", "A regular caption, with nothing to change."),
    ]
    wrong = [(got, want) for raw, want in cases
             if (got := captions.feature_text(raw, PAGES)[0]) != want]
    detail = f"{len(cases) - len(wrong)} of {len(cases)} examples" + \
             (f"; first failure: {wrong[0][0]!r} != {wrong[0][1]!r}" if wrong else "")
    return "Rules on known examples", not wrong, detail


def main():
    if not text_features.OUTPUT.exists():
        print("FAIL  Output: run src/text_features.py first")
        sys.exit(1)
    clean = pd.read_csv(CLEAN_CSV, keep_default_na=False, na_values=[""])
    table = pd.read_csv(text_features.OUTPUT, keep_default_na=False, na_values=[""])
    text = table["feature_text"].fillna("")
    before = clean["caption_clean"].fillna("")
    rebuilt = text_features.build(clean)
    left = {
        "letter-spaced headings": int(text.str.contains(captions.SPACED_LETTERS).sum()),
        "links": int(text.str.replace(captions.LINK_TOKEN, "", regex=False)
                     .str.contains(captions.LINK).sum()),
        "repeated openings": int(text.map(lambda t: captions.cut_repeat(t)[1]).sum()),
        "page credits": int(text.str.rstrip().str.endswith("·").sum()),
        "page-suggestion blocks": int(text.str.contains("· Follow", regex=False).sum()),
    }
    ignored = subprocess.run(["git", "check-ignore", "-q", str(text_features.OUTPUT)],
                             cwd=ROOT).returncode == 0
    results = [
        check_rules(),
        ("Same posts", list(table["post_id"]) == list(clean["post_id"]), f"{len(table):,} posts in order"),
        ("Reproducible", rebuilt.fillna("").equals(table.fillna("").astype(rebuilt.dtypes.to_dict())),
         "a fresh build gives the saved table"),
        ("Nothing left to clean", not any(left.values()),
         ", ".join(f"{k} {v}" for k, v in left.items() if v) or "no letter-spaced heading, link, "
         "repeated opening, page credit or suggestion block left"),
        ("Text only removed", bool((text.str.len() <= before.str.len()).all()),
         "no prepared caption is longer than its de-identified caption"),
        ("Output not committed", ignored, f"{text_features.OUTPUT.relative_to(ROOT).as_posix()} is git-ignored"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    print(f"NOTE  Repeated caption copies removed: {int(table['repeat_removed'].sum())}; page credits: "
          f"{int(table['credited_page'].notna().sum())} ({', '.join(sorted(table['credited_page'].dropna().unique()))}); "
          f"page-suggestion blocks: {int(table['suggestion_removed'].sum())}")
    print(f"NOTE  Letter-spaced headings collapsed: {int(table['spaced_headings'].sum())}; links replaced: "
          f"{int(table['links'].sum())} in {int((table['links'] > 0).sum())} captions")
    print(f"NOTE  Caption length for features: median {text.str.len().median():.0f} characters "
          f"(de-identified captions {before.str.len().median():.0f})")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
