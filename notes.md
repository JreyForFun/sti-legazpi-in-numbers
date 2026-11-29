# Lab notes

Running notes: key numbers, checks, notable moments and figure picks for the paper and
project write-up.

## Key numbers

- Raw dataset: 1,469 posts, October 2023 to November 2026, engagement snapshot 2026-11-29.

## Checks passed

Reproduce with `src/check_setup.py` and `src/check_raw.py`.

- 2026-11-29, environment: Python 3.14.6, pinned packages match; a test regression recovers a known
  slope (2.014 vs 2) with seed 20261129.
- 2026-11-29, raw data (`src/check_raw.py`): SHA-256 7b799cd5... recorded in
  `configs/raw_manifest.json`; 1,469 rows, unique ids, posts from 2023-10-05 09:25 to
  2026-11-27 22:23; total engagement equals reactions + comments + shares in every row; day of week
  matches every date; no negative counts; a modified copy of the file is refused by the loader.

## Raw data quirks (to handle in cleaning)

- 388 shared posts (26.4%). 28 have no source page and 14 no original time. The 28 list only
  STI College Legazpi and have original times weeks to months earlier: probably the page
  re-sharing its own posts (to verify).
- 26 source page names end in ", view story", an extraction artifact.
- Photo count: 894 posts with none, 74 with 50 or more (maximum 247). Exactly 81 appears on 16
  unrelated posts from 2023 to 2025, own and shared, which suggests a labeling artifact of large
  albums rather than true counts.
- 125 posts share a caption with another post (36 groups; one caption used 24 times). Most
  (86%) are original posts, so these are mainly recurring templates, not repeated shares.
- 1 empty caption, 1 empty page name. 19 posts with zero engagement.
- Engagement is very skewed: median 34, mean 83, maximum 9,645 (post 743, 2025-08-28). This
  supports the log(1 + engagement) target.
- Every month from 2023-10 to 2026-11 has posts. 30 posts fall in the 14 days before the snapshot.

## Story moments

## Best figures

## Method decisions

- Exploration (Phase 2) uses all posts. The newest posts are held out by a time cutoff only for
  the final evaluation of the prediction model.

## Limitations to state in the paper

- Captions are cut off at Facebook's "See more"; shared posts sometimes repeat the caption.
- Engagement is a single snapshot (2026-11-29): older posts have had longer to collect engagement,
  and the page's follower count grew over the period.
- Photo counts are approximate (read from image accessibility labels).
- The page did not post between July 2021 and October 2023.
