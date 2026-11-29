"""Paths, constants and the loaders for the raw post data and the media data.

Each loader verifies its raw CSV against the SHA-256 in its manifest (configs/raw_manifest.json,
configs/media_manifest.json) before parsing, so every analysis runs on exactly the archived files.
The media file was collected separately to record single images, which the post file counts as
zero photos; it has one row per post, matched by posting time.

Usage:
    from data import load_raw, load_media
    posts = load_raw()
    media = load_media()
"""

import hashlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "sti_legazpi_fb_posts_2023-10_to_2026-11_v2.csv"
MANIFEST = ROOT / "configs" / "raw_manifest.json"
MEDIA_CSV = ROOT / "data" / "raw" / "sti_legazpi_fb_media_2023-10_to_2026-11.csv"
MEDIA_MANIFEST = ROOT / "configs" / "media_manifest.json"
PROCESSED = ROOT / "data" / "processed"

SNAPSHOT = pd.Timestamp("2026-11-29")  # date the engagement counts were read
TIMEZONE = "Asia/Manila"  # posting times are Philippine time (UTC+8), as shown at collection
PAGE_NAME = "STI College Legazpi"
CLEAN_CSV = PROCESSED / "posts_clean.csv"

COLUMNS = ["post_id", "posted_at", "day_of_week", "is_shared", "shared_from",
           "original_posted_at", "reactions", "comments", "shares", "total_engagement",
           "photo_count", "has_video", "caption", "all_page_names"]
COUNT_COLUMNS = ["reactions", "comments", "shares", "total_engagement", "photo_count"]
FLAG_COLUMNS = ["is_shared", "has_video"]
TEXT_COLUMNS = ["shared_from", "caption", "all_page_names"]
TIME_FORMAT = "%Y-%m-%d %H:%M"
MEDIA_COLUMNS = ["posted_at", "has_image", "image_count", "image_layout", "has_video"]
LAYOUTS = ["none", "single", "album"]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_text_table(path=RAW_CSV):
    """The CSV with every cell as text; empty cells stay empty strings."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def verify_file(path, manifest):
    """Raise unless the file's SHA-256 matches the one recorded in the manifest."""
    if not manifest.exists():
        raise FileNotFoundError(f"{manifest.name} not found: run src/make_manifest.py first")
    expected = json.loads(manifest.read_text(encoding="utf-8"))["sha256"]
    if sha256(path) != expected:
        raise ValueError(f"{path.name} does not match the SHA-256 in {manifest.name}")


def load_raw(path=RAW_CSV, verify=True):
    """The raw posts with parsed types.

    Times are naive timestamps as displayed by Facebook at collection. Empty text and time
    cells become missing values; a literal text such as "NA" is kept as text.
    """
    if verify:
        verify_file(path, MANIFEST)

    raw = read_text_table(path)
    if list(raw.columns) != COLUMNS:
        raise ValueError(f"unexpected columns: {list(raw.columns)}")

    posts = pd.DataFrame({"post_id": raw["post_id"].astype(int)})
    posts["posted_at"] = pd.to_datetime(raw["posted_at"], format=TIME_FORMAT)
    posts["day_of_week"] = raw["day_of_week"]
    for column in FLAG_COLUMNS:
        if not raw[column].isin(["0", "1"]).all():
            raise ValueError(f"{column} contains values other than 0 and 1")
        posts[column] = raw[column] == "1"
    posts["shared_from"] = raw["shared_from"].replace("", pd.NA)
    posts["original_posted_at"] = pd.to_datetime(raw["original_posted_at"].replace("", None),
                                                 format=TIME_FORMAT)
    for column in COUNT_COLUMNS:
        posts[column] = raw[column].astype(int)
    posts["caption"] = raw["caption"].replace("", pd.NA)
    posts["all_page_names"] = raw["all_page_names"].replace("", pd.NA)
    return posts[COLUMNS]


def load_media(path=MEDIA_CSV, verify=True):
    """The media data with parsed types: one row per post, keyed by posting time."""
    if verify:
        verify_file(path, MEDIA_MANIFEST)
    raw = read_text_table(path)
    if list(raw.columns) != MEDIA_COLUMNS:
        raise ValueError(f"unexpected media columns: {list(raw.columns)}")
    media = pd.DataFrame({"posted_at": pd.to_datetime(raw["posted_at"], format=TIME_FORMAT)})
    for column in ["has_image", "has_video"]:
        if not raw[column].isin(["0", "1"]).all():
            raise ValueError(f"{column} contains values other than 0 and 1")
        media[column] = raw[column] == "1"
    media["image_count"] = raw["image_count"].astype(int)
    if not raw["image_layout"].isin(LAYOUTS).all():
        raise ValueError(f"image_layout contains values other than {LAYOUTS}")
    media["image_layout"] = raw["image_layout"]
    return media[MEDIA_COLUMNS]


def load_clean():
    """The de-identified posts (data/processed/posts_clean.csv) with parsed times, plus
    age_days, the post's age in days at the engagement snapshot."""
    if not CLEAN_CSV.exists():
        raise FileNotFoundError(f"{CLEAN_CSV.name} not found: run src/deidentify.py first")
    posts = pd.read_csv(CLEAN_CSV, keep_default_na=False, na_values=[""],
                        parse_dates=["posted_at", "original_posted_at"])
    posts["age_days"] = (SNAPSHOT - posts["posted_at"]).dt.total_seconds() / 86400
    return posts
