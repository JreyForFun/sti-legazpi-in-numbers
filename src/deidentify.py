"""Builds the de-identified post table data/processed/posts_clean.csv from the raw posts.

Captions are cut to the caption text itself (removing comments, link previews and page labels),
normalized, and personal names are replaced by [NAME]. Source page names get the same
treatment. Media columns come from the separately collected media file (matched by posting
time), which records single images; the post file's photo count, which does not, is dropped. Name masking uses two private, hand-reviewed word lists in data/private/; the run
stops if any name candidate in the captions has not been reviewed.

Usage:
    python src/deidentify.py               # write data/processed/posts_clean.csv
    python src/deidentify.py --candidates  # list unreviewed name candidates
"""

import json
import sys

import pandas as pd

import captions
from data import PROCESSED, ROOT, TIME_FORMAT, load_media, load_raw

PRIVATE = ROOT / "data" / "private"
NAME_WORDS = PRIVATE / "name_words.txt"
NON_NAME_WORDS = PRIVATE / "non_name_words.txt"
CUTS = ROOT / "configs" / "caption_cuts.json"
OUTPUT = PROCESSED / "posts_clean.csv"
VIEW_STORY = ", view story"

MEDIA = ["has_image", "image_count", "image_layout", "has_video"]
COLUMNS = ["post_id", "posted_at", "day_of_week", "is_shared", "shared_from",
           "original_posted_at", "reactions", "comments", "shares", "total_engagement",
           *MEDIA, "caption_clean", "caption_truncated",
           "caption_unavailable", "page_update", "names_masked", "all_page_names"]


def read_word_list(path):
    if not path.exists():
        raise FileNotFoundError(f"{path.relative_to(ROOT)} not found (private review list)")
    lines = path.read_text(encoding="utf-8").splitlines()
    return {line.strip().lower() for line in lines if line.strip() and not line.startswith("#")}


def manual_cuts(posts):
    """Manual cuts as {post_id: keep_chars}, after confirming each id still points at the post
    recorded in the config (post ids change when the raw data is re-collected)."""
    cuts = json.loads(CUTS.read_text(encoding="utf-8"))["cuts"]
    times = posts.set_index("post_id")["posted_at"].dt.strftime(TIME_FORMAT)
    wrong = [k for k, cut in cuts.items() if times.get(int(k)) != cut["posted_at"]]
    if wrong:
        raise ValueError(f"{CUTS.name}: post ids {wrong} do not match their recorded posting "
                         "times; update the ids for the current raw file")
    return {int(k): cut["keep_chars"] for k, cut in cuts.items()}


def caption_bodies(posts):
    """Normalized caption bodies after structural and manual cuts, and their flags."""
    cuts = manual_cuts(posts)
    bodies, flags = [], []
    for post_id, raw in zip(posts["post_id"], posts["caption"].fillna("")):
        body, flag = captions.cut_structure(raw)
        if post_id in cuts:
            body = body[:cuts[post_id]].strip()
        bodies.append(body)
        flags.append(flag)
    return bodies, flags


def page_name_parts(posts):
    """Normalized individual page names from the source and page-name columns."""
    parts = []
    for column in ["shared_from", "all_page_names"]:
        for names in posts[column].dropna():
            parts += [captions.normalize(p).removesuffix(VIEW_STORY).strip() for p in names.split(";")]
    return parts


def unreviewed(texts, common):
    reviewed = read_word_list(NAME_WORDS) | read_word_list(NON_NAME_WORDS)
    return sorted(w for w in captions.candidate_words(texts, common) if w.lower() not in reviewed)


def clean_page_names(names, pattern, common):
    """Page names without the ', view story' artifact and with personal names masked."""
    if pd.isna(names):
        return pd.NA
    parts = [captions.normalize(part).removesuffix(VIEW_STORY).strip() for part in names.split(";")]
    return "; ".join(captions.mask_names(part, pattern, common)[0] for part in parts)


def with_media(posts, media):
    """The posts with their media columns taken from the media file, matched by posting time."""
    if list(media["posted_at"]) != list(posts["posted_at"]):
        raise ValueError("the media file does not match the posts row by row")
    combined = posts.drop(columns=["photo_count", "has_video"]).reset_index(drop=True)
    for column in MEDIA:
        combined[column] = media[column].to_numpy()
    return combined


def build(posts, media):
    bodies, flags = caption_bodies(posts)
    texts = bodies + page_name_parts(posts)
    common = captions.common_words(texts)
    missing = unreviewed(texts, common)
    if missing:
        raise ValueError(f"{len(missing)} name candidates not reviewed; "
                         "run src/deidentify.py --candidates")
    pattern = captions.name_span_pattern(read_word_list(NAME_WORDS))
    masked = [captions.mask_names(body, pattern, common) for body in bodies]

    clean = with_media(posts, media).drop(columns=["caption"])
    clean["caption_clean"] = [text for text, _ in masked]
    clean["names_masked"] = [n for _, n in masked]
    for key in ["truncated", "unavailable"]:
        clean[f"caption_{key}"] = [f[key] for f in flags]
    clean["page_update"] = [f["page_update"] for f in flags]
    clean["shared_from"] = [clean_page_names(n, pattern, common) for n in posts["shared_from"]]
    clean["all_page_names"] = [clean_page_names(n, pattern, common)
                               for n in posts["all_page_names"]]
    return clean[COLUMNS]


def main():
    posts = load_raw()
    if "--candidates" in sys.argv:
        bodies, _ = caption_bodies(posts)
        texts = bodies + page_name_parts(posts)
        missing = unreviewed(texts, captions.common_words(texts))
        print(f"{len(missing)} unreviewed name candidates")
        for word in missing:
            print(f"  {word}")
        sys.exit(1 if missing else 0)

    clean = build(posts, load_media())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    clean.to_csv(OUTPUT, index=False, encoding="utf-8")
    print(f"Saved {OUTPUT.relative_to(ROOT).as_posix()}: {len(clean):,} posts, "
          f"{int(clean['names_masked'].sum()):,} names masked in "
          f"{int((clean['names_masked'] > 0).sum()):,} captions")


if __name__ == "__main__":
    main()
