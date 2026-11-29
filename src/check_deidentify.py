"""Checks of the de-identified post table and of the caption cleaning rules.

Usage:
    python src/check_deidentify.py
"""

import re
import sys

import pandas as pd

import captions
import deidentify
from data import load_media, load_raw

ENGAGEMENT = ["reactions", "comments", "shares", "total_engagement"]

LEFTOVERS = {
    "cut-off mark": captions.ELLIPSIS,
    "page category label": captions.CATEGORY_LABEL,
    "video player time": r"\b\d{1,2}:\d{2} / \d{1,2}:\d{2}\b",
    "See more": r"\bSee more\b",
    "reply marker": r"View more replies|replied",
    "reel audio credit": r"\bOriginal audio\b",
    "unavailable notice": captions.UNAVAILABLE,
    "obfuscation character": "\u034f",
}
KEEP_TERMS = ["STI", "Legazpi", "Albay", "Daraga", "Mayon", "Bicol", "Camalig", "Tabaco"]


def styled(text):
    """Text in Unicode mathematical bold letters (as used in many captions)."""
    return "".join(chr(0x1D400 + ord(c) - ord("A")) if c.isupper() else
                   chr(0x1D41A + ord(c) - ord("a")) if c.islower() else c for c in text)


def check_rules():
    """Cleaning and masking rules on constructed examples with known answers."""
    pattern = captions.name_span_pattern({"juan", "dela", "cruz", "ana", "reyes"})
    common = {"hospitality", "and", "tourism", "congratulations", "led", "the"}
    mark = captions.ELLIPSIS

    def body_and_truncated(raw):
        body, flags = captions.cut_structure(raw)
        return body, flags["truncated"]

    cases = [
        (body_and_truncated(f"Visit the Admissions Offi{mark}"), ("Visit the Admissions Offi", True)),
        (body_and_truncated(f"Enroll now{mark} See more Ana Reyes"), ("Enroll now", True)),
        (body_and_truncated("Enroll now"), ("Enroll now", False)),
        (captions.cut_structure(f"Big news{captions.ELLIPSIS} College & university "
                                "Juan Cruz so proud!")[0], "Big news"),
        (captions.cut_structure("Watch this 0:00 / 0:23 Ana Reyes wow")[0], "Watch this"),
        (captions.cut_structure("Enroll now Learn more sti.edu STI.EDU Ana nice")[0], "Enroll now"),
        (captions.normalize(styled("Hello STIers")), "Hello STIers"),
        (captions.mask_names("Congratulations JUAN DELA CRUZ!", pattern, common)[0],
         "Congratulations [NAME]!"),
        (captions.mask_names("Juan de la Cruz Jr. and Ana Reyes won", pattern, common)[0],
         "[NAME] and [NAME] won"),
        (captions.mask_names("REYES, ANA", pattern, common)[0], "[NAME], [NAME]"),
        (captions.mask_names("Sir Pedro Penduko led the team", pattern, common)[0],
         "Sir [NAME] led the team"),
        (captions.mask_names("Mr. and Ms. STI", pattern, common)[0], "Mr. and Ms. STI"),
        (captions.mask_names("Mr. Hospitality and Tourism", pattern, common)[0],
         "Mr. Hospitality and Tourism"),
    ]
    wrong = [(got, want) for got, want in cases if got != want]
    detail = f"{len(cases) - len(wrong)} of {len(cases)} examples" + \
             (f"; first failure: {wrong[0][0]!r} != {wrong[0][1]!r}" if wrong else "")
    return "Rules on known examples", not wrong, detail


def main():
    raw = load_raw()
    media = load_media()
    if not deidentify.OUTPUT.exists():
        print("FAIL  Output: run src/deidentify.py first")
        sys.exit(1)
    clean = pd.read_csv(deidentify.OUTPUT, keep_default_na=False, na_values=[""])
    texts = clean["caption_clean"].fillna("")
    pages = (clean["shared_from"].fillna("") + " ; " + clean["all_page_names"].fillna(""))
    bodies, _ = deidentify.caption_bodies(raw)
    all_texts = bodies + deidentify.page_name_parts(raw)
    common = captions.common_words(all_texts)
    name_words = deidentify.read_word_list(deidentify.NAME_WORDS)

    results = [check_rules()]
    same_rows = list(clean["post_id"]) == list(raw["post_id"])
    same_counts = all((clean[c].values == raw[c].values).all() for c in ENGAGEMENT)
    results.append(("Same posts and counts", same_rows and same_counts,
                    f"{len(clean):,} posts; engagement counts unchanged"))
    same_media = all((clean[c].values == media[c].values).all() for c in deidentify.MEDIA)
    results.append(("Media from the media file", same_media and "photo_count" not in clean.columns,
                    f"{', '.join(deidentify.MEDIA)} match the media file; post-file photo count dropped"))
    results.append(("No raw caption column", "caption" not in clean.columns,
                    "output has caption_clean only"))

    found = {label: int(texts.str.contains(p, regex=label not in ("cut-off mark",
                                                                    "page category label",
                                                                    "unavailable notice")).sum())
             for label, p in LEFTOVERS.items()}
    results.append(("No non-caption text left", not any(found.values()),
                    ", ".join(f"{k} {v}" for k, v in found.items() if v) or
                    f"none of {len(LEFTOVERS)} markers found"))
    styled_left = int(texts.map(lambda t: any(0x1D400 <= ord(c) <= 0x1D7FF for c in t)).sum())
    results.append(("Styled letters normalized", styled_left == 0,
                    f"{styled_left} captions with styled letters"))

    missing = deidentify.unreviewed(all_texts, common)
    results.append(("Every name candidate reviewed", not missing,
                    f"{len(missing)} unreviewed candidates"))

    pattern = captions.name_span_pattern(name_words)
    surviving = int(texts.map(lambda t: bool(pattern.search(t))).sum()
                    + pages.map(lambda t: bool(pattern.search(t))).sum())
    results.append(("No reviewed name word left", surviving == 0,
                    f"{surviving} captions or page names still contain one"))

    keep_before = {t: sum(len(re.findall(rf"\b{t}\b", b)) for b in bodies) for t in KEEP_TERMS}
    keep_after = {t: int(texts.str.count(rf"\b{t}\b").sum()) for t in KEEP_TERMS}
    changed = [t for t in KEEP_TERMS if keep_before[t] != keep_after[t]]
    results.append(("Place and school names kept", not changed,
                    f"{sum(keep_after.values()):,} mentions of {len(KEEP_TERMS)} terms unchanged"
                    if not changed else f"changed: {changed}"))

    cuts = deidentify.manual_cuts(raw)
    lengths = clean.set_index("post_id")["caption_clean"].fillna("").str.len()
    cut_ok = all(lengths[k] <= v for k, v in cuts.items())
    results.append(("Manual cuts applied", cut_ok, f"{len(cuts)} captions cut by hand"))

    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    candidates = captions.candidate_words(all_texts, common)
    print(f"NOTE  Name candidates: {len(candidates):,} distinct words, "
          f"{sum(w.lower() in name_words for w in candidates)} reviewed as personal names")
    print(f"NOTE  Names masked: {int(clean['names_masked'].sum())} in "
          f"{int((clean['names_masked'] > 0).sum())} captions; source page entries masked: "
          f"{int(clean['shared_from'].fillna('').str.contains(captions.MASK, regex=False).sum())}")
    print(f"NOTE  Captions truncated at the cut-off mark: {int(clean['caption_truncated'].sum())}; "
          f"unavailable: {int(clean['caption_unavailable'].sum())}; "
          f"page updates: {int(clean['page_update'].sum())}; empty after cleaning: "
          f"{int((texts == '').sum())}")
    print(f"NOTE  Caption length after cleaning: median {texts.str.len().median():.0f} characters")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
