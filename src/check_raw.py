"""Integrity checks of the raw post data and the media data, plus a count of known data quirks.

PASS/FAIL lines are integrity rules the raw files must satisfy. NOTE lines count quirks that the
cleaning step has to handle; they do not fail the check.

Usage:
    python src/check_raw.py
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

from data import (COLUMNS, COUNT_COLUMNS, MANIFEST, MEDIA_COLUMNS, MEDIA_CSV, MEDIA_MANIFEST,
                  PAGE_NAME, RAW_CSV, SNAPSHOT, load_media, load_raw)

EXPECTED_ROWS = 1850
LATE_START_DAY = 10  # a month whose first collected post is this late may be incomplete
FIRST_DAY, LAST_DAY = pd.Timestamp("2023-10-01"), SNAPSHOT + pd.Timedelta(days=1)


def integrity_checks(posts):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    counts = posts[COUNT_COLUMNS]
    weekday_match = posts["posted_at"].dt.day_name() == posts["day_of_week"]
    summed = posts["reactions"] + posts["comments"] + posts["shares"]
    return [
        ("Fingerprint", True, f"SHA-256 matches the manifest ({manifest['sha256'][:12]}...)"),
        ("Columns", list(posts.columns) == COLUMNS, f"{len(posts.columns)} expected columns"),
        ("Row count", len(posts) == EXPECTED_ROWS == manifest["rows"],
         f"{len(posts):,} rows (expected {EXPECTED_ROWS:,})"),
        ("Unique post ids", posts["post_id"].is_unique,
         f"{posts['post_id'].nunique():,} distinct ids"),
        ("Posting dates in range",
         posts["posted_at"].between(FIRST_DAY, LAST_DAY, inclusive="left").all(),
         f"{posts['posted_at'].min():%Y-%m-%d %H:%M} to {posts['posted_at'].max():%Y-%m-%d %H:%M}"),
        ("Counts non-negative", bool((counts >= 0).all().all()),
         f"minimum {int(counts.min().min())}"),
        ("Total = reactions + comments + shares", bool((summed == posts["total_engagement"]).all()),
         f"{int((summed != posts['total_engagement']).sum())} mismatches"),
        ("Day of week matches date", bool(weekday_match.all()),
         f"{int((~weekday_match).sum())} mismatches"),
        ("Page name present", bool(posts["all_page_names"].fillna("").str.contains(PAGE_NAME,
                                                                                   regex=False).mean() > 0.99),
         f"{posts['all_page_names'].fillna('').str.contains(PAGE_NAME, regex=False).sum():,} posts "
         f"list {PAGE_NAME}"),
    ]


def check_refuses_changed_file(path=RAW_CSV, loader=load_raw, name="Changed file refused"):
    """The loader rejects a copy of the raw file with one extra byte."""
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / path.name
        shutil.copy(path, copy)
        with open(copy, "a", encoding="utf-8") as f:
            f.write("\n")
        try:
            loader(copy)
            refused = False
        except ValueError:
            refused = True
    return name, refused, "a copy with one extra byte is rejected"


def media_checks(posts, media):
    """Rules the media file must satisfy, alone and against the post file."""
    manifest = json.loads(MEDIA_MANIFEST.read_text(encoding="utf-8"))
    count, layout = media["image_count"], media["image_layout"]
    layout_ok = ((layout == "none") == (count == 0)) & ((layout == "single") == (count == 1)) \
        & ((layout == "album") == (count >= 2))
    return [
        ("Media fingerprint", True, f"SHA-256 matches the media manifest ({manifest['sha256'][:12]}...)"),
        ("Media columns", list(media.columns) == MEDIA_COLUMNS, f"{len(media.columns)} expected columns"),
        ("Media: one row per post, same order",
         list(media["posted_at"]) == list(posts["posted_at"]) and media["posted_at"].is_unique,
         f"{len(media):,} rows matched to the post file by posting time"),
        ("Media: image flag matches count", bool((media["has_image"] == (count > 0)).all()),
         f"{int((media['has_image'] != (count > 0)).sum())} mismatches"),
        ("Media: layout matches count", bool(layout_ok.all()),
         "none = 0, single = 1, album = 2 or more images"),
        check_refuses_changed_file(MEDIA_CSV, load_media, "Changed media file refused"),
    ]


def media_notes(posts, media):
    """How the media file compares with the media fields of the post file."""
    count, old = media["image_count"], posts["photo_count"]
    album = old >= 2
    zero = old == 0
    layouts = media["image_layout"].value_counts()
    return [
        f"Media layouts: single image {layouts.get('single', 0):,}, album {layouts.get('album', 0):,}, "
        f"no image {layouts.get('none', 0):,}; video {int(media['has_video'].sum())}; "
        f"image and video {int((media['has_image'] & media['has_video']).sum())}",
        f"Media: image count exactly 81 in {int((count == 81).sum())} posts (artifact also in the post "
        f"file); maximum {count.max()}",
        f"Media vs post file: posts with photo_count 0 that have a single image: "
        f"{int((zero & (media['image_layout'] == 'single')).sum())} of {int(zero.sum()):,}; "
        f"video flags agree in {int((media['has_video'] == posts['has_video']).sum()):,} posts",
        f"Media vs post file: albums (photo_count >= 2) with the same count {int((count[album] == old[album]).sum())} "
        f"of {int(album.sum())}; media count larger {int((count[album] > old[album]).sum())}, "
        f"smaller {int((count[album] < old[album]).sum())}",
    ]


def quirks(posts):
    shared, has_source = posts["is_shared"], posts["shared_from"].notna()
    has_original = posts["original_posted_at"].notna()
    original_later = has_original & (posts["original_posted_at"] > posts["posted_at"])
    view_story = posts["shared_from"].fillna("").str.endswith(", view story")
    months = posts["posted_at"].dt.to_period("M")
    all_months = pd.period_range(months.min(), months.max(), freq="M")
    empty_months = [str(m) for m in all_months if m not in set(months)]
    duplicated = posts.drop(columns="post_id").duplicated(keep=False)
    same_caption = posts["caption"].notna() & posts.duplicated(["caption"], keep=False)
    fresh = posts["posted_at"] >= SNAPSHOT - pd.Timedelta(days=14)
    top = posts.loc[posts["total_engagement"].idxmax()]
    first_day = posts.groupby(months)["posted_at"].min().dt.day
    late_start = [str(m) for m, d in first_day.items() if d >= LATE_START_DAY]
    self_shares = posts[shared & ~has_source & has_original]
    found = self_shares["original_posted_at"].map(
        lambda t: bool((abs(posts["posted_at"] - t) <= pd.Timedelta(minutes=2)).any()))
    return [
        f"Shared posts: {int(shared.sum()):,} of {len(posts):,} ({shared.mean():.1%})",
        f"Shared but no source page: {int((shared & ~has_source).sum())}; "
        f"source page but not shared: {int((~shared & has_source).sum())}",
        f"Shared but no original time: {int((shared & ~has_original).sum())}; "
        f"original time but not shared: {int((~shared & has_original).sum())}; "
        f"original later than repost: {int(original_later.sum())}",
        f"Source page names ending in ', view story' (extraction artifact): {int(view_story.sum())}",
        f"Empty captions: {int(posts['caption'].isna().sum())}; "
        f"empty page names: {int(posts['all_page_names'].isna().sum())}",
        f"Rows identical apart from post_id: {int(duplicated.sum())}; "
        f"posts sharing a caption with another post: {int(same_caption.sum())}",
        f"Post ids in posting order: {bool(posts['post_id'].is_monotonic_increasing)}; "
        f"times in id order: {bool(posts.sort_values('post_id')['posted_at'].is_monotonic_increasing)}",
        f"Photo counts: 0 photos {int((posts['photo_count'] == 0).sum()):,}, "
        f"50 or more {int((posts['photo_count'] >= 50).sum())}, maximum {posts['photo_count'].max()}, "
        f"exactly 81: {int((posts['photo_count'] == 81).sum())}",
        f"Posts with video: {int(posts['has_video'].sum()):,}; "
        f"with both video and photos: {int((posts['has_video'] & (posts['photo_count'] > 0)).sum())}",
        f"Months covered: {len(all_months)} ({all_months[0]} to {all_months[-1]}); "
        f"months without posts: {', '.join(empty_months) if empty_months else 'none'}",
        f"Posts in the last 14 days before the snapshot: {int(fresh.sum())}",
        f"Completeness: months whose first collected post is on day {LATE_START_DAY} or later: "
        f"{len(late_start)}" + (f" ({', '.join(late_start)}; "
                                f"{int(months.astype(str).isin(late_start).sum())} posts)"
                                if late_start else ""),
        f"Completeness: re-shares of the page's own posts: {len(self_shares)}; original found in "
        f"the data (within 2 minutes): {int(found.sum())}; not found: {int((~found).sum())}",
        f"Total engagement: median {posts['total_engagement'].median():.0f}, "
        f"mean {posts['total_engagement'].mean():.0f}, maximum {top['total_engagement']:,} "
        f"(post {top['post_id']}, {top['posted_at']:%Y-%m-%d}); zero engagement: "
        f"{int((posts['total_engagement'] == 0).sum())}",
    ]


def main():
    try:
        posts = load_raw()
        media = load_media()
    except (FileNotFoundError, ValueError) as error:
        print(f"FAIL  Loading: {error}")
        sys.exit(1)

    passed = True
    checks = integrity_checks(posts) + [check_refuses_changed_file()] + media_checks(posts, media)
    for name, ok, detail in checks:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    for line in quirks(posts) + media_notes(posts, media):
        print(f"NOTE  {line}")
    print("\nAll integrity checks passed." if passed else "\nSome integrity checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
