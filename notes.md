# Lab notes

Running notes: key numbers, checks, notable moments and figure picks for the paper and
project write-up.

## Key numbers

- Raw dataset: 1,469 posts, October 2023 to November 2026, engagement snapshot 2026-11-29.
  Times in Philippine time (UTC+8).
- Train 1,195 posts (to 2026-06-30), test 274 (from 2026-07-29); median engagement 37 vs 19.

## Checks passed

Reproduce with `src/check_setup.py` and `src/check_raw.py`.

- 2026-11-29, environment: Python 3.14.6, pinned packages match; a test regression recovers a known
  slope (2.014 vs 2) with seed 20261129.
- 2026-11-29, raw data (`src/check_raw.py`): SHA-256 7b799cd5... recorded in
  `configs/raw_manifest.json`; 1,469 rows, unique ids, posts from 2023-10-05 09:25 to
  2026-11-27 22:23; total engagement equals reactions + comments + shares in every row; day of week
  matches every date; no negative counts; a modified copy of the file is refused by the loader.

- 2026-11-29, de-identification (`src/check_deidentify.py`): 10 of 10 rule examples correct; no
  non-caption markers, styled letters or reviewed name words left; every name candidate reviewed;
  822 mentions of place and school names unchanged.
- Manual review of 100 random cleaned captions: 1 with a remaining name (1.0%, 95% CI 0.2-5.4%),
  4 with a non-name masked (4.0%, 1.6-9.8%); corrected afterwards.

- 2026-11-29, time split (`src/check_split.py`): rules fixed before looking; no post too recent
  (0-6 days 93%, 7-13 days 120% of the 14-60-day median); train 1,195 posts (2023-10-05 to
  2026-06-30), test 274 (18.7%, 2026-07-29 to 2026-11-27); every training post older than every
  test post.

## Raw data quirks (to handle in cleaning)

- Completeness: in 6 months the first collected post is late in the month (2025-02, 2025-05,
  2025-06, 2025-07, 2026-06, 2026-07; 105 posts); 13 of 28 re-shared own posts are missing from
  the data. Re-collection of these months is needed.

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

- Median engagement in the test period (19) is half that of the training period (37): the page's
  posts get less engagement lately. A model that only learns the old average would fail.
- The split seemed to land on a four-week break in posting (June 30 to July 29, 2026). It was not
  a break: re-shares of the page's own posts point to originals inside such gaps. In six months
  the collection only reached the last days of the month (newest posts are listed first).

- Every one of the 887 captions with Facebook's "See more" mark kept going after it: page labels,
  link previews and other people's comments. One rule (cut at the mark) removed all of them.
- The first cleaning run found zero truncated captions. Unicode normalization had silently turned
  the "…" mark into "...", so the cut had to move before the normalization.
- Using the captions as their own dictionary (a word that ever appears in lower case is not a
  name) cut about 1,400 capitalized phrases down to a list that could be reviewed by hand.
- A safety stop for unreviewed name candidates fired after the comment cuts: removing comments
  had removed the only lower-case uses of a few ordinary words.

## Best figures

## Method decisions

- Captions are cut at Facebook's "See more" mark before normalization; names are masked with a
  title rule and a reviewed private word list; raw captions are never released (docs/ethics.md).
- Over-masking is preferred to under-masking: a masked place costs little, a missed name is a
  privacy risk.

- Exploration (Phase 2) uses all posts. The newest posts are held out by a time cutoff only for
  the final evaluation of the prediction model.

## Limitations to state in the paper

- The freshness check compares small groups of recent posts (19 and 11); a sensitivity analysis
  without posts under 7 days accompanies the test evaluation.
- Exploration used all posts, including the test period; model choices use training posts only.

- Name masking is not guaranteed complete (1 of 100 reviewed captions had a remaining name before
  correction); no caption text is released.
- Automated collection is restricted by Meta's Terms of Service; permission was obtained from the
  institution, and the data are not redistributed.

- Captions are cut off at Facebook's "See more"; shared posts sometimes repeat the caption.
- Engagement is a single snapshot (2026-11-29): older posts have had longer to collect engagement,
  and the page's follower count grew over the period.
- Photo counts are approximate (read from image accessibility labels).
- The page did not post between July 2021 and October 2023.
