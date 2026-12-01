# Lab notes

Running notes: key numbers, checks, notable moments and figure picks for the paper and
project write-up.

## Key numbers

- Raw dataset (after Revision 1): 1,850 posts, October 2023 to November 2026, engagement snapshot
  2026-11-29. Times in Philippine time (UTC+8). First collection: 1,469 posts (superseded).
- Train 1,516 posts (to 2026-06-30), test 334 (18.1%, from 2026-07-01); median engagement 36 vs
  18.
- Media (separate collection, 2026-11-30): 871 single images, 691 albums, 288 without an image;
  202 videos. The post file's photo count recorded single images as 0 and is not used.
- RQ1 confirmatory model (all posts, adjusted): original vs shared +330% (288-378); photos vs no
  media +308% (195-465); 10+ images vs 1 +33% (19-49); names +32% (8-59); all four supported
  (Holm). Class period vs break +4% (-13 to +23), exploratory. R-squared 0.44.
- H6 NOT supported: achievement+event vs advisory+greeting adjusted -5% (-19 to +11), p 0.50;
  labeled-only +27% (-35 to +146, HC3 undefined: 2 leverage-1 posts); with RQ1 features -11%
  (-24 to +5), p 0.14. Medians: other 55.5, advisory 52, event 34, greeting 33, achievement 31,
  feature 25, enrollment 22.
- RQ3 classifier (200 labels, 10x5-fold CV): macro-F1 most common 0.070, keyword rules 0.545,
  TF-IDF logistic C=1 0.544 (selected; no better than keywords). F1: enrollment 0.83, advisory 0.72,
  event 0.72, achievement 0.49, greeting 0.47, feature 0.39, other 0.19. Shares (1,748 posts):
  event 39%, feature 19%, enrollment 16%, advisory 8%, achievement 7%, other 6%, greeting 4%.
- RQ2 test (334 posts, used once): MAE selected B3 0.897 (0.817-0.984), random forest 0.831
  (0.759-0.908; R-squared 0.30), difference -0.067 (-0.110 to -0.025). AUC selected logistic 0.688,
  B3 0.697, random forest 0.793 (difference +0.105, 0.036-0.174). All models overestimate the test
  period (mean error +0.12 to +0.70). Importance: source type 0.42, media type 0.036, rest < 0.01.
- RQ2 cross-validation (training posts): MAE log scale B1 1.040, B3 original/shared 0.889, ridge
  0.863, random forest 0.859 (best), boosting 0.879, trend+boosting 0.877; R-squared at most 0.20.
  One-SE rule selects B3 for regression; logistic (AUC 0.687) for classification (best RF 0.701,
  B3 0.634).
- RQ1 sensitivity: H1 and H4 robust everywhere; H2 falls to +123% (40-251) without unavailable
  content but stays supported; H3 not supported in the top-quarter logistic version (OR 1.13);
  H5 +4% with months but +26% with a spline (breaks coincide with months), -6% with documented
  breaks only. Exploratory: video -35% vs photos; credited national-page posts -86%; captions
  under three words +77% (43 page updates, 52 single images); language, weekday, time of day unclear.
- Phase 2 (all posts, medians with 95% bootstrap intervals): engagement median 31, mean 82; top
  10% of posts hold 56% of engagement; by year 45 (2024), 36 (2025), 20 (2026); original 48 vs
  shared 9; photos 34, video 27, no media 7; photo posts 1 image 30, 2-9 35, 10+ 49; weekday and
  time of day overlap (Sunday 49.5 on 62 posts).

## Checks passed

Reproduce with the thirteen `src/check_*.py` scripts.

- 2026-11-29, environment: Python 3.14.6, pinned packages match; a test regression recovers a known
  slope (2.014 vs 2) with seed 20261129.
- 2026-11-29, raw data (`src/check_raw.py`): SHA-256 8d156c95... recorded in
  `configs/raw_manifest.json` (first collection 7b799cd5... kept under previous versions);
  1,850 rows, unique ids, posts from 2023-10-05 09:25 to 2026-11-27 22:23; total engagement
  equals reactions + comments + shares in every row; day of week matches every date; no negative
  counts; a modified copy of the file is refused by the loader.

- 2026-11-29, de-identification (`src/check_deidentify.py`): 13 of 13 rule examples correct; no
  non-caption markers, styled letters or reviewed name words left; every name candidate reviewed;
  1,016 mentions of place and school names unchanged.
- Manual review of 100 random cleaned captions (current data): no remaining name and no masked
  non-name (0 of 100 each, 95% CI 0.0-3.7%); 7 of the 100 contained a mask.

- 2026-11-29, time split (`src/check_split.py`): rules fixed before looking, re-applied unchanged
  after the re-collection; no post too recent (0-6 days 100%, 7-13 days 120% of the 14-60-day
  median); train 1,516 posts (2023-10-05 to 2026-06-30), test 334 (18.1%, 2026-07-01 to
  2026-11-27); every training post older than every test post.

- 2026-11-30, exploration (`src/check_explore.py`): a fresh run reproduces the summary exactly and
  all six figures pixel for pixel; every grouping sums to 1,850 posts; no caption fragment or
  reviewed name word in any repository file (a planted fragment and a planted name were both
  caught).

- 2026-12-01, feature table (`src/features.py`): 1,850 posts, 35 columns, no text columns; posts
  in the previous 7 days and hours since the previous post match a brute-force count exactly.

- 2026-12-01, features (`src/check_features.py`): reproducible; features of the 1,516 posts before
  2026-07-01 identical without the later posts; shuffling engagement changes no input feature; a
  planted feature counting next week's posts was caught.

- 2026-12-01, models (`src/check_rq1.py`, `src/check_rq2.py`): confirmatory model reproduced with
  its bootstrap; hypotheses and protocol files have one commit each; no test post in model
  selection; declaration committed before the test results; test run refused a second time.

- 2026-12-01, categories (`src/check_rq3.py`): codebook one commit and committed before the labels;
  keyword lists in the code equal the codebook table; classifier, predictions and H6 reproduced.

- 2026-12-01, data release (`src/check_release.py`): 1,850 posts, 42 columns, no text; reproducible;
  every column documented; consistent with the feature table, hand labels and split; CC BY 4.0
  and SHA-256 on record.

- 2026-12-01, paper (`src/check_paper.py`): 156 numbers current, 118 macros used and defined, no
  typed decimal or percentage, 12 of 12 references cited, 5 figures included and reproduced byte
  for byte, CITATION.cff matches the title and author, compiles to 8 pages without undefined
  references or overfull lines.

- 2026-12-01, carousel (`src/check_carousel.py`): ten cards reproduced pixel for pixel (also with
  fonts rebuilt from the pinned Google Fonts commit); 10 PDF pages of 1080x1350 with embedded
  fonts; 41 placeholders, no typed numbers; no text outside the margins or overlapping (a planted
  overlap caught); post text current.

## Raw data quirks (to handle in cleaning)

- Completeness: every month's first collected post is on day 1 to 6; 59 of 62 re-shared own
  posts have their original in the data (3 missing, 13-14 September 2025).
- 481 shared posts (26.0%). 62 have no source page (re-shares of the page's own posts, originals
  24 days older on median) and 12 no original time.
- 26 source page names end in ", view story", an extraction artifact.
- Post-file photo count: single images recorded as 0 (870 of the 1,169 zero-count posts have one
  image in the media file); replaced by the media file. Image count of exactly 81 on 17 unrelated
  posts in both files, a labeling artifact of large albums; 83 posts with 50 or more images.
- 185 posts share a caption with another post (56 groups; one caption used 27 times). Most
  (78%) are original posts, so these are mainly recurring templates, not repeated shares.
- 1 empty caption, 1 empty page name. 24 posts with zero engagement.
- Engagement is very skewed: median 31, mean 82, maximum 9,645 (2025-08-28). This supports the
  log(1 + engagement) target.
- Posts per month range from 9 to 99. 30 posts fall in the 14 days before the snapshot.

## Story moments

- Drawing the carousel by number of photos showed that engagement is flat from one to nineteen
  photos; the H3 effect for ten or more comes from albums of twenty or more (card 4).
- H6 expected advisories to engage least; they engage among the most (median 52), plausibly
  because notices such as "no classes tomorrow" matter to every student (not tested).

- A TF-IDF classifier tuned by cross-validation did exactly as well as short keyword lists
  written before any post was labeled (macro-F1 0.544 vs 0.545): the page's captions announce their
  purpose in a few signal words.

- The pre-registered selection rule picked a baseline: knowing only whether a post is original or
  shared predicts almost as well as a random forest with 32 features (MAE 0.889 vs 0.859, within
  one standard error).

- Median engagement in the test period (18) is half that of the training period (36): the page's
  posts get less engagement lately. A model that only learns the old average would fail.
- The split seemed to land on a four-week break in posting (June 30 to July 29, 2026). It was not
  a break: re-shares of the page's own posts pointed to originals inside such gaps. The
  collection tool ended each month when it saw an older date, and the original dates printed
  inside shared posts tripped it early. Re-collecting added 381 posts; July 2025 went from 9 to
  99.
- A check that agrees with a flawed reference proves nothing: a rule for the collection tool's
  "…" reproduced the first collection's truncation flag exactly, but the first collection had
  lost the same marks. Caption lengths and mid-word endings showed that a bare "…" is a real
  cut-off.
- A config keyed by post id would have silently cut three unrelated captions after the
  renumbering; the cuts now carry the posting time as a guard.
- The first media figure crashed on an empty "1 photo" group: no post had a photo count of 1.
  Cover-photo updates (one image each) all had a count of 0, so single images had been counted
  as none. Caught before any media result was seen; the media were re-collected separately so
  the engagement snapshot and the split did not change.

- Every caption with Facebook's cut-off mark kept going after it: page labels, link previews and
  other people's comments. One rule (cut at the mark) removed all of them.
- The first cleaning run found zero truncated captions. Unicode normalization had silently turned
  the "…" mark into "...", so the cut had to move before the normalization.
- Using the captions as their own dictionary (a word that ever appears in lower case is not a
  name) cut the capitalized phrases down to a list that could be reviewed by hand.
- The figures re-rendered inside a notebook differed byte for byte from the committed ones but
  not in a single pixel: the PNG encoding depends on the environment. The check now compares
  pixels, and the notebook shows the committed figures instead of redrawing them.
- "Posts without media are mostly status updates" was an assumption; counting showed that 58 of
  the 91 show content that is no longer available, so their media are unknown.
- A test example copied from a real caption slipped past the privacy scan, which compared only
  the opening and middle of each caption. The scan now compares every 40-character run of every
  caption with the repository files, and catches that sentence.
- Reels credited to STI's national page carry the caption twice; the credit sits at the end of
  the second copy, so it has to be read before the copy is removed.
- The first language rule (English / mixed / Filipino by word share) failed its hand-labeled
  validation: 10 of 15 "mixed" captions were English, thrown off by event titles such as
  "Tagisan ng Talino". Replaced by a yes/no rule (two or more Filipino or Bikol words outside
  quotation marks) and validated on a new sample with the first round's posts excluded: 23 of 25
  and 25 of 25. The first redraw had overlapped the first round by 7 posts.
- Without the academic calendars, 11 college breaks were reconstructed from the page's own posts
  ("Sem break starts today", "Vacation mode: activated", "Break's done"); 4 are documented at both
  ends, 5 approximate and 2 assumed. Senior high runs on a different calendar.
- "Captions under three words are mostly photo albums" was another assumption; counting showed 43
  page updates, 52 single-image posts and only 10 albums among the 102.
- A check that passed when run directly failed inside the notebook: unrounded p-values differed in
  the 13th digit between the two process environments. The check now compares p-values to a
  relative 1e-9 and everything else exactly.
- The constant training-median baseline has no Spearman correlation; the first runs stored it as NaN
  (invalid JSON) or 0.0 depending on floating-point noise. It is now recorded as undefined.
- The emoji feature came out at 0.5% of posts. The extraction never captured emojis (Facebook
  draws them as images): only 37 raw captions contain emoji characters. Dropped as a feature.
- Lone upper-case words were never name candidates, so "[NAME] P. SURNAME" slipped through; the
  first manual review did not catch it, a scan of every word next to a mask did.

## Best figures

- `rq2_test.png` and `rq2_importance.png`: the prediction answer, and why it is mostly
  "original or shared, and from where".

- `rq1_effects.png`: the pre-registered test in one picture.

- `engagement_over_time.png`: the decline in engagement per post, the main context for every
  other result.
- `original_vs_shared.png`: the largest gap in the exploration (48 vs 9).
- `media_type.png`: photos and albums against posts without media, with the caveat on unavailable
  content.

## Method decisions

- Captions are cut at Facebook's cut-off mark before normalization; every caption with a mark
  counts as truncated; names are masked with a title rule and a reviewed private word list; raw
  captions are never released (docs/ethics.md).
- Over-masking is preferred to under-masking: a masked place costs little, a missed name is a
  privacy risk. Living public figures are masked; historical figures, organizations, places and
  business pages are kept.
- Replacing the raw file, or re-making the frozen split, requires a stated reason, and the
  replaced version stays on record (manifest, split file, review record).

- Features use only information available at posting time; leakage is tested by rebuilding
  without later posts and with shuffled engagement. RQ1 uses posting month as categories; RQ2 uses
  days since the first post as a trend, since test months do not occur in training.
- Figures are descriptive; no Phase 2 comparison is a hypothesis test. Medians with bootstrap
  intervals, engagement on the log(1 + x) scale, heatmap cells with fewer than five posts left
  uncolored.
- Exploration (Phase 2) uses all posts. The newest posts are held out by a time cutoff only for
  the final evaluation of the prediction model.

## Limitations to state in the paper

- RQ3 categories were labeled by one coder; agreement between coders was not measured (the planned
  second coding was not done).

- Prediction is modest (test R-squared at most 0.30) and all models overestimate the lower-engagement
  test period; the one-SE rule selected models that the declared random forest outperformed on test.

- The H2 effect depends partly on posts whose content is no longer available (+308% with them,
  +123% without); H3 holds for typical engagement but not for reaching the top quarter.

- The freshness check compares small groups of recent posts (19 and 11); a sensitivity analysis
  without posts under 7 days accompanies the test evaluation.
- Exploration used all posts, including the test period; model choices use training posts only.
- The first collection was incomplete; the data were re-collected in full and the split
  re-derived with the same rules (Revision 1). Three re-shared originals are still missing.

- Name masking is not guaranteed complete (0 of 100 reviewed captions had a remaining name, 95%
  upper bound 3.7%); no caption text is released.
- Automated collection is restricted by Meta's Terms of Service; permission was obtained from the
  institution, and the data are not redistributed.

- Captions are cut off at Facebook's "See more" (1,711 of 1,850); shared posts sometimes repeat
  the caption.
- Engagement is a single snapshot (2026-11-29): older posts have had longer to collect engagement,
  and the page's follower count grew over the period.
- Class periods are inferred from the page's posts, not from the institution's calendars, and follow
  the college calendar; H5 is exploratory.
- Emoji use could not be measured (emojis are rendered as images and were not captured).
- Image counts are approximate (read from image accessibility labels) and come from a second
  collection on 2026-11-30, matched to the posts by posting time; the first collection did not
  register single images (Revision 2).
- The page did not post between July 2021 and October 2023.
