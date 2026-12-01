# Technical report

A record of the project in the order the work was done: methods, results, decisions and revisions. Design
decisions and open questions are collected in [questions.md](questions.md). The RQ1 hypotheses and
analysis plan were fixed before exploration in [hypotheses.md](hypotheses.md) (2026-11-30).

**Status (2026-12-01):** complete. The data collection was revised twice (Revision 1:
re-collection of the posts; Revision 2: re-collection of the media). The paper is
[paper/main.pdf](../paper/main.pdf), and the released dataset is in
[data/release/](../data/release/README.md).

## Key findings

| Question | Finding |
|---|---|
| Data | 1,850 posts (October 2023 to November 2026), re-collected once for missing months and once for media; engagement read on 2026-11-29 |
| Engagement over time | median per post 45 in 2024, 36 in 2025, 20 in 2026, while the page posted more and shared more |
| RQ1 (pre-registered) | original vs shared +330%; photos vs no media +308% (+123% without unavailable content); 10 or more images vs 1 +33% (not for reaching the top quarter); names a person +32%; all four supported; class period vs break no robust evidence |
| RQ2 (prediction) | modest: selected original-or-shared baseline test MAE 0.897, declared random forest 0.831 (R² 0.30); source type dominates; all models overestimate the lower test period |
| RQ3 (categories) | events 39% of posts; classifier macro-F1 0.54, equal to keyword rules; advisories engage most (median 52), enrollment least (22); H6 not supported |
| Limits | one page; single snapshot; captions cut off; single coder for categories; associations, not causes |

The numbers quoted in the paper come from `src/paper_numbers.py`; this table summarizes them.

## Setup, data checks and de-identification (2026-11-29)

The numbers in this section describe the current data (after Revision 1). The values of the
first collection are recorded under [Revision 1](#revision-1-re-collection-2026-11-29).

### Data

The dataset contains 1,850 posts published by the public Facebook page of STI College Legazpi
between 2023-10-05 and 2026-11-27. Posts were collected by automated extraction in a logged-in
web browser, month by month using the page's date filter, reading post details from the page's
accessibility labels. A first collection on 2026-11-28 and 2026-11-29 was incomplete; the page was
re-collected in full on 2026-11-29 (Revision 1). Reaction, comment and share counts are a single
snapshot taken on 2026-11-29. The media of each post were collected separately on 2026-11-30,
because the post file does not register single images (Revision 2). The page did not post
between July 2021 and October 2023.

Each post has its posting time, day of week, whether it is a share of another post (and if so the
source page and original posting time), reaction, comment and share counts, total engagement,
the caption up to Facebook's "See more" cut-off, and the names of the pages involved. The media
file adds whether the post has an image, the approximate number of images, the layout (none,
single image or album) and whether it has a video.

### Work

| Step | Output |
|---|---|
| Environment | Python 3.14.6, pinned `requirements.txt` and `requirements-lock.txt`; `src/check_setup.py` |
| Data fingerprint | `configs/raw_manifest.json` and `configs/media_manifest.json` (SHA-256, size, shape, date range, earlier versions), written by `src/make_manifest.py` |
| Loader | `src/data.py`: `load_raw()` and `load_media()` verify the SHA-256, then parse times, flags and counts; empty cells become missing values |
| Integrity checks | `src/check_raw.py`: ten PASS/FAIL rules for the post file and six for the media file, plus a count of data quirks and two completeness measures |
| De-identification | `src/deidentify.py` -> `data/processed/posts_clean.csv`; `src/check_deidentify.py`; `src/review_sample.py` |
| Time split | `src/split.py` -> `configs/split.json`; `src/check_split.py` |

### Results

All integrity rules pass: 1,850 rows with unique ids; posting times within the collection
window; total engagement equals the sum of reactions, comments and shares in every row; the
recorded day of week matches every posting date; no negative counts; and the loader rejects a
modified copy of the file. The media file has one row per post in the same order, and its image
flag and layout agree with its image count in every row.

Data quirks to be handled in cleaning:

| Quirk | Count | Interpretation |
|---|---:|---|
| Shared posts without a source page | 62 of 481 | Re-shares of the page's own posts: only the page is listed, and the original is 24 days older on median |
| Shared posts without an original time | 12 | Missing in the extraction |
| Source page names ending in ", view story" | 26 | Link text captured with the page name |
| Post-file photo count of 0 for single images | 870 of 1,169 posts with a count of 0 | The post file does not register single images; replaced by the media file (Revision 2) |
| Image count of exactly 81 | 17 | Unrelated posts across three years; likely a labeling artifact of large albums |
| Image count of 50 or more | 83 | Large albums; counts approximate |
| Video flag differs between the post and media files | 2 | The media file is used |
| Posts sharing a caption with another post | 185 (56 groups) | Mostly recurring caption templates on original posts (78%) |
| Empty caption; empty page name | 1; 1 | — |
| Zero engagement | 24 | — |

Total engagement is strongly right-skewed (median 31, mean 82, maximum 9,645), which supports
modeling log(1 + total engagement).

**Completeness.** Two measures in `src/check_raw.py` test whether whole stretches of a month are
missing, which the first collection showed (Revision 1). Every month's first collected post now
falls on day 1 to 6. Of 62 re-shares of the page's own posts, 59 have their original in the data
(within two minutes); the three missing originals are dated 13 and 14 September 2025 and may
have been deleted. Posts per month range from 9 to 99.

### De-identification

Captions were read from the page's rendered text, so the raw caption field mixes the caption with
other text. A review of random captions and counts over all posts showed that after Facebook's
cut-off mark ("…") the text continues with the page category label, link previews, video player
times, a repeat of the caption in shared posts, and comments with their authors' names. Captions
also contained names of students, faculty and alumni, styled Unicode letters (1,287 captions)
and obfuscation characters (27 captions).

The collection tool writes "…" where Facebook cut the caption. In 585 captions the mark ends the
text, with nothing after it. These captions match the captions with text after the mark in
length (median 95 and 87 characters, 90th percentile 168 for both) and in how often they end in
the middle of a word (24% and 26%), and differ from captions without a mark (median 220
characters; 41% end with a sentence mark). Every caption with a mark is therefore counted as
truncated (1,711 captions).

The de-identification procedure, its evaluation and the data release policy are described in
[ethics.md](ethics.md). In summary:

| Step | Result |
|---|---|
| Cut at the cut-off mark and other non-caption markers | 1,711 captions truncated; 60 marked unavailable; 43 page updates (status, profile or cover photo) with no caption |
| Manual cuts of captions with comment text but no marker | 4 cuts, after reading every caption of a post with comments that does not continue after a mark (70 captions) |
| Name candidates reviewed | 1,424 distinct candidate words; 216 classified as personal names |
| Names masked | 149 in 125 captions; personal page names in 18 source page entries |
| Manual review of 100 random cleaned captions | No remaining name (0 of 100, 95% CI 0.0–3.7%); no masked non-name (0 of 100, 0.0–3.7%) |

`src/check_deidentify.py` verifies that the cleaning rules give the expected result on
constructed examples, that no non-caption marker, styled letter or reviewed name word remains,
that every candidate was reviewed, that place and school names are not masked, and that post
counts and engagement are unchanged.

Three implementation details affected the result. NFKC normalization turns the cut-off mark into
three periods, which authors also type, so the cut is made before normalization; the first
version normalized first and found no truncated captions. A rule masking any upper-case
"SURNAME, GIVEN NAME" pattern masked capitalized headlines such as "HELLO, MONDAY, AGAIN!", and
was replaced by adding such patterns to the reviewed candidates. Single upper-case words were not
candidates until Revision 1, which left surnames after an initial unmasked (for example
"[NAME] P. SURNAME"); they are now reviewed like the other candidates.

### Time split

Posting times are Philippine time (UTC+8), as displayed in the collecting browser. Post age is
measured in days from posting to the engagement snapshot (2026-11-29 00:00).

Two rules were fixed before the engagement of recent posts was examined (`src/split.py`):

- **Freshness.** Posts aged 0–6 and 7–13 days are compared with posts aged 14–60 days; a band
  whose median total engagement is below 80% of the reference median is treated as still
  collecting engagement and excluded from modeling.
- **Test split.** The test set is every remaining post from the first day of the month that
  brings the test share closest to 20%. It is used once, for the final evaluation of the
  prediction model (RQ2). Exploration and the association analyses use all posts.

| Age band | Posts | Median total engagement (95% CI) | Ratio to reference |
|---|---:|---|---:|
| 14–60 days (reference) | 119 | 15 (10–21) | — |
| 0–6 days | 19 | 15 (6–34) | 1.00 |
| 7–13 days | 11 | 18 (8–64) | 1.20 |

Neither band falls below the limit, so no post is excluded. The bands are small, and the
comparison cannot rule out a modest shortfall for the newest posts. The sensitivity analyses of
the models confirm that it does not matter: without posts under 7 days old, the RQ1 effects and the
RQ2 test results are nearly unchanged.

| Set | Posts | Period | Median total engagement |
|---|---:|---|---:|
| Training | 1,516 | 2023-10-05 to 2026-06-30 | 36 |
| Test | 334 (18.1%) | 2026-07-01 to 2026-11-27 | 18 |

Median engagement in the test period is half that of the training period, so the test set
measures prediction under a shift in engagement level; models must account for time trends
rather than learn the average level of the training period. Cross-validation on the training
posts uses an expanding-window time series split with five folds (`configs/split.json`).
`src/check_split.py` verifies the split.

### Revision 1: re-collection (2026-11-29)

**Problem.** A review of the project before the exploration found the first collection incomplete. In six
months the first collected post fell late in the month: February 2025 (from the 17th), May 2025
(28th), June 2025 (26th), July 2025 (28th), June 2026 (17th) and July 2026 (29th), 105 posts in
total. Re-shares of the page's own posts confirmed the gaps: 13 of 28 originals were missing, 9 of
them in these months. The collection tool stopped scrolling through a month when it read a date
from the previous month, but it also read the original dates shown inside shared posts, so a
shared post of an older post ended the month early.

**Fix.** The tool was corrected to use only each post's own date, and the page was re-collected in
full on 2026-11-29. The new raw file has 1,850 posts. It contains all 1,469 posts of the first
collection (matched by posting time; post ids were renumbered) and 381 new posts, 335 of them in
the six months listed (July 2025 alone went from 9 to 99 posts). Engagement counts of the common
posts differ in 6 posts, by at most 2, so the snapshot date is unchanged. The first file is kept
unchanged, and its SHA-256 and the reason for the replacement are recorded in
`configs/raw_manifest.json`.

**Consequences.**

| Item | First collection | Re-collection |
|---|---:|---:|
| Posts | 1,469 | 1,850 |
| Months with a late first post | 6 | 0 |
| Re-shared own posts with original found | 15 of 28 | 59 of 62 |
| Captions counted as truncated | 887 | 1,711 |
| Distinct name candidates; names among them | 1,178; 174 | 1,424; 216 |
| Names masked | 122 in 100 captions | 149 in 125 captions |
| Manual review: remaining names; masked non-names | 1 of 100; 4 of 100 | 0 of 100; 0 of 100 |
| Training posts; test posts (test start) | 1,195; 274 (2026-07-29) | 1,516; 334 (2026-07-01) |
| Median engagement, training; test | 37; 19 | 36; 18 |

The revised cleaning made four further changes:

- **Truncation.** The first collection dropped the cut-off mark from 454 captions that the
  re-collection shows as ending in a bare "…", so its truncation count (887) was too low.
- **Manual cuts.** The four cuts are now tied to each post's posting time, and the cleaning stops
  if a post id no longer points at the same post. Their ids changed with the renumbering.
- **Name candidates.** The candidate search now includes single upper-case words. This added 123
  candidates, 5 of them names in four captions that had been left fully or partly unmasked
  (for example a surname after a masked first name and initial). Three words reviewed as
  non-names in the first review were first names or surnames in every use and were moved to the
  name list. The first manual review (1 remaining name in 100) did not detect
  these cases.
- **Review record.** Each manual review is tied to the SHA-256 of the raw file it was made on
  (`configs/deid_review.json`); the first review is kept as a record.

The time split was re-derived with the same rules (`src/split.py --force`, which records the
replaced split and the reason in `configs/split.json`). The test set had not been used, and the
rule chose the same test start (2026-07-01); the first test post is now 2026-07-01 instead of
2026-07-29, because July 2026 is complete.

### Revision 2: media re-collection (2026-11-30)

**Problem.** During the exploration, before any comparison of engagement by media type,
the post file's photo count turned out to record single images as zero. All 17 cover-photo
updates, which contain one image each, had a count of 0, and no post had a count of 1. The count
detected albums of two or more photos only, so the 1,169 posts with a count of 0 mixed
single-image and text-only posts. This made the media hypotheses (H2, H3) untestable as written.

**Fix.** The media of every post were collected again on 2026-11-30, in a separate file with one
row per post: whether it has an image, the number of images, the layout (none, single image or
album) and whether it has a video. The file is matched to the post file by posting time, so the
engagement snapshot (2026-11-29) and the frozen split are unchanged. It has its own manifest
(`configs/media_manifest.json`) and loader (`data.load_media()`), and `src/check_raw.py` checks
it alone and against the post file. The cleaned table takes all four media columns from the
media file and drops the post file's photo count (`src/deidentify.py`).

**Checks.**

| Check | Result |
|---|---|
| Rows matched to the post file by posting time, same order | 1,850 of 1,850 |
| Posts with a post-file count of 0 that have a single image | 870 of 1,169 |
| Cover-photo updates recorded as one image | 14 of 17 (the other 3 show two images) |
| Albums (post-file count 2 or more) with the same count | 647 of 681; media count larger in 32, smaller in 2 |
| Video flag agrees with the post file | 1,848 of 1,850 |
| Image count of exactly 81 | 17 posts, as in the post file (a labeling artifact of large albums) |

The media file has 871 posts with a single image, 691 albums and 288 posts without an image;
202 posts have a video. Two status updates whose content is no longer available are recorded
as albums (68 and 21 images) and could not be verified.

**Consequence for the hypotheses.** The media variables now come from a collection made after
the hypotheses were fixed, but before any engagement comparison by media type. H2 and H3 are
tested as written, with the media file's image count in place of the post file's photo count.
Of the post file's 681 albums, 11 fall in a different band with the media count (9 move from
2–9 to 10 or more; 2 are no longer albums).

## Exploration (2026-11-30)

### Work

| Step | Output |
|---|---|
| Chart style | `src/plot_style.py`: fixed color order validated for color-vision deficiency, neutral text and axes, notes placed below each figure |
| Exploration | `src/explore.py` -> six figures in `figures/` and every number in `results/exploration_summary.json` |
| Checks | `src/check_explore.py`: a fresh run reproduces the summary exactly and the figures pixel for pixel; every grouping sums to all posts; no caption text or personal name in any repository file |
| Notebooks | `notebooks/01_data_checks.ipynb` and `notebooks/02_exploration.ipynb`, executed, with no caption output |
| Figure guide | [figures.md](figures.md); terms in [glossary.md](glossary.md) |

### Methods

The exploration covers all 1,850 posts, including the test period of the prediction model, and
uses only non-text columns of the de-identified table. Engagement is summarized by medians with
95% bootstrap intervals (5,000 resamples, seed 20261129) and shown on the log(1 + engagement)
scale. Nothing in the exploration tests the hypotheses: the comparisons are unadjusted descriptions,
and the confirmatory tests follow with the models.

### Results

| Finding | Value |
|---|---|
| Posts per month | 9 to 99 (median 45); most in July 2025 |
| Share of shared posts | 20% in 2024, 26% in 2025, 30% in 2026 |
| Total engagement per post | median 31, mean 82, maximum 9,645; top 10% of posts hold 56% of engagement |
| Composition of engagement | reactions 80%, shares 18%, comments 2% |
| Median engagement by year | 2024: 45 (38–50); 2025: 36 (31–39); 2026: 20 (18–23) |
| Original and shared posts | 48 (44–51), 1,369 posts; 9 (8–10), 481 posts |
| Media type | no image or video 7 (5–9), 91 posts; photos 34 (32–38), 1,557; video 27 (21–33), 202 |
| Photo posts by images | 1: 30 (27–34); 2–9: 35 (29–43); 10 or more: 49 (42–55) |
| Weekday | 28.5 to 35 from Monday to Saturday; Sunday 49.5 (29–78), 62 posts |
| Time of day | 00–08: 30.5; 09–12: 34; 13–17: 29; 18–23: 36 (27–48) |
| Posting hours | mostly weekdays, 8:00–11:00 and 13:00–16:00 |

Median engagement per post fell by more than half between 2024 and 2026 while posting volume and
the share of shared posts rose. Original posts and photo posts have higher medians than shared
posts and posts without media, and photo posts with ten or more images the highest. Weekday and
time of day show no clear pattern once uncertainty is considered.

Two observations qualify these comparisons. Of the 91 posts without an image or video, 58 show
content that is no longer available, so their original media are unknown (Q17). The weekday by
hour grid has 79 cells with five or more posts, so single cells that stand out are likely to be
chance.

### Decisions after the hypotheses were fixed

**Academic calendar (2026-11-30).** The institution's academic calendars could not be obtained;
the calendar changes every year. Under the rule stated in [hypotheses.md](hypotheses.md), H5
(class periods versus breaks) therefore becomes exploratory, the Holm correction covers H1–H4,
and class periods will be inferred from the page's own posts when the features are built. This follows the
pre-specified plan and is not a deviation from it.

**Media variables (2026-11-30).** Preparing the first media figure showed that the post file's
photo count records single images as zero (no post had a count of 1). The figure was not drawn
and no engagement comparison by media type was examined; the media were re-collected (Revision
2) and the figure was drawn from the media file. H2 and H3 are tested as written.

**Coding of the RQ1 model (2026-12-01, before any model was fitted).** The model in
[hypotheses.md](hypotheses.md) is coded as follows:

- **Data and outcome.** All 1,850 posts; outcome log(1 + total engagement); ordinary least squares.
- **Predictors and reference levels.**
  - shared (reference: original)
  - media type (reference: neither; levels photos, video)
  - image band for photo posts (reference: one image; levels 2–9 and 10 or more; zero for posts
    without photos)
  - names present
  - academic period (reference: class period)
- **Controls.** Posting month as categories (reference: the first month), weekday (reference:
  Monday), time block (reference: 09–12) and page update.
- **The four confirmatory effects.** Because image band is nested in media type, the photos
  coefficient alone compares single-image posts with posts without media. H2 is therefore tested
  as the average photo effect: the photos coefficient plus the band coefficients weighted by each
  band's share of photo posts (869, 346 and 342 of 1,557). This reading matches the wording of
  H2 and was chosen before the model was fitted.
  - **H1:** original vs shared, the negative of the shared coefficient.
  - **H2:** the weighted photo contrast.
  - **H3:** 10 or more images vs one image.
  - **H4:** names present.

  Each is reported as exp(effect) − 1.
- **Exploratory.** H5 (class period vs break) is reported the same way, with no decision rule.
- **Inference.**
  - p-values are two-sided, from HC3 standard errors, with the Holm correction across H1–H4.
  - Intervals are percentile intervals from 5,000 case-resampling bootstrap refits (seed 20261129),
    with the design matrix of the full data; a category absent from a resample gets a zero
    column, solved by least squares.
- **Sensitivity analyses (pre-specified).**
  1. Without posts under 7 days old.
  2. Logistic regression for total engagement above the 75th percentile of all posts.
  3. A natural cubic spline of days since the first post (8 degrees of freedom) in place of
     posting month.
  4. Original posts only, for H2–H4.
- **Additions, reported as such.**
  5. Without posts whose content is no longer available (Q17).
  6. H5 with the breaks of documented evidence only: posts in approximate or assumed breaks are
     left out.

**Prediction protocol (2026-12-01).** The features, models, tuning grids, metrics and selection
rule for RQ2 were fixed in [rq2_protocol.md](rq2_protocol.md) before any prediction model was
fitted.

## Feature engineering (2026-12-01)

Features use only information available when a post was published; engagement is the target and
never an input.

### Work

| Step | Output |
|---|---|
| Text for features | `src/text_features.py` (rules in `src/captions.py`) -> `data/processed/feature_text.csv`, not committed; `src/check_text.py` |
| Feature table | `src/features.py` -> `data/processed/features.csv` (32 features, 5 outcomes, no text) and `results/features_summary.json` |
| Language | `src/language.py`; hand labels in `configs/language_labels.json` |
| Academic periods | `configs/calendar_periods.json`; `src/calendar_periods.py` |
| Checks | `src/check_features.py`: reproducible, no text, no information from later posts or from engagement, values in range |
| Notebook | `notebooks/03_features.ipynb` |

**Leakage tests.** The features of the 1,516 posts before the test period (1 July 2026) were
rebuilt as if the later posts did not exist and are identical to those of the full build; a
feature that looked at later posts would change. The features were also rebuilt with the
engagement counts shuffled across posts, and no input feature changed. A deliberately planted
feature counting the posts of the following week was detected by the first test.

### Text for features

Caption features are measured on a prepared version of the de-identified captions
(`src/text_features.py`, rules in `src/captions.py`; checked by `src/check_text.py`). The
preparation removes text that the extraction captured with the caption and evens out formatting:

| Step | Captions affected | Reason |
|---|---:|---|
| Remove a repeated second copy of the caption | 24 | Reels credited to STI's national page show the caption twice, the second time with emojis |
| Remove a closing page credit ("STI (Official Fan Page) ·") | 13 | Interface text naming the credited page; kept as a feature |
| Remove a page-suggestion block ("Page · Tagline · Follow") | 1 | Interface text |
| Collapse letter-spaced headings ("A D V I S O R Y") | 4 | So that word and capital-letter counts are not distorted |
| Replace links with `[LINK]` | 38 (39 links) | Links are counted as a feature; their text is not caption content |

Page credits are read before the repeated copy is removed, because the credit closes the second
copy. Only page names that occur in the data's page-name columns are removed. The 13 credited
posts are original posts (not shares) whose content comes from STI's national page. The prepared
text contains caption text and stays in `data/processed/`.

### Feature table

`src/features.py` writes one row per post to `data/processed/features.csv` (no text columns) and
the distribution of each feature to `results/features_summary.json`. The engagement counts and
log(1 + total engagement) are included as outcomes, never as inputs.

| Group | Features | Notes |
|---|---|---|
| Time | posting month, year, weekday, weekend, hour, time block (00–08, 09–12, 13–17, 18–23), days since the first post, post age in days | Post age and days since the first post carry the same information (age = snapshot − posting time) |
| Posting rhythm | posts in the previous 7 days, hours since the previous post | Only strictly earlier posts are counted; median 13 posts in the previous week |
| Sharing | shared, source type (not shared 1,369; STI network 274; other 91; own re-share 62; STI Legazpi 54), credited page (13) | Source type is assigned from the source page name; a few local organizations without "STI" in their name fall under "other" |
| Media | media type (photos 1,557; video 202; none 91), image band among photo posts (1: 869; 2–9: 346; 10 or more: 342), image count, video | From the media file |
| Caption | visible length in characters (median 87) and words (median 15), truncated (1,711), hashtags (5.6% of posts), links (2.1%), names present (125), exclamation marks (36.4%), question marks (8.7%), share of capital letters (median 0.19) | Measured on the prepared text; Facebook's cut-off limits the visible length |
| Flags | page update (43), content unavailable (60) | |

Emojis are not a feature. Facebook renders emojis as images, and the extraction captured emoji
characters in only 37 of the 1,850 raw captions (mostly reels credited to STI's national page),
so a count would measure the post format rather than emoji use. Hashtags are often cut off with
the rest of a truncated caption, so the hashtag count covers the visible part only.

### Language

`src/language.py` marks whether a caption uses Filipino (Tagalog) or Bikol: at least two words
from a list of common function and everyday words of the two languages, not counting words that
are also English ("at", "an", "may", "man", "o") or words inside quotation marks (titles).
Captions under three words are not classified. The share of such words is kept as a second,
exploratory feature.

The rule was validated by hand labeling in two rounds (`configs/language_labels.json`). Each
sample was stratified by predicted class and read in shuffled order without the prediction.

| Round | Rule | Result |
|---|---|---|
| 1 (superseded) | Three groups by share: English below 5%, mixed 5–25%, Filipino 25% or more | English 20 of 20; mixed 5 of 15; Filipino 8 of 15 |
| 2 | Uses Filipino or Bikol: two or more listed words outside quotation marks | Predicted yes 23 of 25 (95% CI 75–98%); predicted no 25 of 25 (87–100%) |

In round 1, event and film titles ("Tagisan ng Talino", "Daragang Magayon") and single Filipino
words in short captions placed English captions in the mixed group, and the Filipino threshold
placed mixed captions in the Filipino group, since the list covers function words, about half of
a Filipino sentence. The rule was replaced by the two-class version, which adds five common words
to the list, and validated on a new sample that excludes the round 1 posts. The two disagreements
in round 2 are English captions with two Filipino words in an unquoted event name.

96 captions use Filipino or Bikol, 1,652 do not and 102 are too short to classify.

### Academic periods

The academic calendars could not be obtained, so the breaks of the college calendar were inferred
from the page's own posts (start-of-classes, break, resumption and examination posts) and recorded
with their evidence in `configs/calendar_periods.json`; `src/calendar_periods.py` assigns each post
to a class period or a break. Each break is graded by its evidence: documented (both ends stated
or shown by posts), approximate (one end documented, the other bounded by posts) or assumed.
Single days without classes for weather or holidays are not breaks.

| Break | Dates | Evidence |
|---|---|---|
| Christmas break 2023 | 2023-12-21 to 2024-01-02 | assumed (holiday season; no posts in these days) |
| Semester break, AY 2023–2024 | 2024-01-22 to 2024-02-05 | approximate |
| Summer break 2024 | 2024-06-01 to 2024-08-11 | assumed start; end bounded by the opening-of-classes posts |
| Semester break, AY 2024–2025 | 2024-12-21 to 2025-01-19 | approximate (classes resumed 2025-01-20) |
| Easter break 2025 | 2025-04-14 to 2025-04-19 | documented |
| Summer break 2025 | 2025-05-20 to 2025-07-27 | approximate (first day of classes 2025-07-28) |
| Mental health break 2025 | 2025-10-03 to 2025-10-12 | approximate |
| Semester break, AY 2025–2026 | 2025-12-12 to 2026-01-18 | approximate (classes resumed 2026-01-19) |
| Easter break 2026 | 2026-03-30 to 2026-04-05 | documented |
| Summer break 2026 | 2026-06-06 to 2026-08-02 | documented |
| Wellness break 2026 | 2026-10-08 to 2026-10-18 | documented |

567 posts fall in a break (154 in documented, 330 in approximate and 83 in assumed breaks) and
1,283 in class periods. The page posts throughout breaks, mostly enrollment and event posts in the
summer. The periods follow the college calendar; the junior and senior high school calendar
differs (senior high opened on 2026-06-29, college on 2026-08-03), so a "break" may be a class
period for basic-education students. Under the pre-specified rule, H5 is exploratory; its analysis
with the models will also be shown with documented breaks only.

## Models (2026-12-01)

### Work

| Step | Output |
|---|---|
| Protocols | RQ1 coding recorded in this report and the RQ2 protocol (`docs/rq2_protocol.md`), both before any model was fitted; `statsmodels` added |
| RQ1 confirmatory test | `src/rq1_model.py` -> `results/rq1_results.json`, `figures/rq1_effects.png` |
| RQ1 sensitivity and exploration | `src/rq1_sensitivity.py` -> `results/rq1_sensitivity.json`, `figures/rq1_sensitivity.png` |
| RQ2 model selection | `src/rq2_models.py` -> `results/rq2_cv.json`, `figures/rq2_cv.png` |
| RQ2 test evaluation | `src/rq2_test.py` -> `results/rq2_test.json`, `figures/rq2_test.png`, `figures/rq2_importance.png` |
| Checks | `src/check_rq1.py`, `src/check_rq2.py` |
| Notebook | `notebooks/04_models.ipynb` |

**Checks.** `src/check_rq1.py` refits the confirmatory model with its 5,000 bootstrap refits and
compares every value with the saved results, confirms the coding and the decision rule, refits the
sensitivity analyses, and confirms that `docs/hypotheses.md` has a single commit.
`src/check_rq2.py` confirms that the protocol has a single commit, that no test post entered model
selection, that the selection rule reproduces from the saved fold scores, that the addition was
committed before the test results, that the test script refuses a second run, and that the test
metrics reproduce from fresh fits. P-values are compared to a relative tolerance of 10⁻⁹ and
random-forest fold scores differ by at most 10⁻¹⁵ between runs, because floating-point sums depend
on the environment and on parallel computation; no rounded value changes.

**Key findings.**

| Question | Finding |
|---|---|
| RQ1, H1 original vs shared | +330% (+288% to +378%); supported and robust |
| RQ1, H2 photos vs no media | +308% (+195% to +465%); supported, +123% without unavailable content |
| RQ1, H3 large albums vs single images | +33% (+19% to +49%); supported, not for reaching the top quarter |
| RQ1, H4 names a person | +32% (+8% to +59%); supported and robust |
| RQ1, H5 class period vs break | no robust evidence (exploratory) |
| RQ2, regression | selected original-or-shared baseline: test MAE 0.897; random forest (declared addition) 0.831, R² 0.30 |
| RQ2, classification | selected logistic regression: test AUC 0.688; random forest 0.793 |
| RQ2, what predicts | source type (whether and from where a post was shared), then media type |

### RQ1: confirmatory test

The regression fixed in [hypotheses.md](hypotheses.md), coded as recorded above, was fitted to
all 1,850 posts (`src/rq1_model.py`, `results/rq1_results.json`, `figures/rq1_effects.png`; 55
parameters, R² 0.44). Effects are differences in (1 + total engagement) with the other features
held constant.

| | Comparison | Effect (95% bootstrap CI) | p (Holm) | Result |
|---|---|---|---|---|
| H1 | Original vs shared | +330% (+288% to +378%) | < 10⁻¹⁰⁰ | supported |
| H2 | Photos vs no image or video | +308% (+195% to +465%) | 4 × 10⁻¹⁶ | supported |
| H3 | 10 or more images vs 1 image | +33% (+19% to +49%) | 3 × 10⁻⁶ | supported |
| H4 | Names a person vs not | +32% (+8% to +59%) | 0.006 | supported |
| H5 | Class period vs break (exploratory) | +4% (−13% to +23%) | 0.67 (unadjusted) | — |

All four confirmatory hypotheses are supported. The comparison for H2 rests on 91 posts without
an image or video, 58 of which show content that is no longer available (Q17); the sensitivity
analyses below test whether the result depends on them. The data are observational, so the
effects are associations: for example, posts with large albums may cover larger events.

### RQ1: sensitivity analyses

`src/rq1_sensitivity.py` (`results/rq1_sensitivity.json`, `figures/rq1_sensitivity.png`) repeats
the confirmatory model with one change at a time; analyses 1–4 were pre-specified and 5–6 added
before the model was fitted. Effects with 95% bootstrap intervals; "supported" applies the same
rule (expected direction, Holm-adjusted p < 0.05 across the hypotheses in the analysis).

| Analysis | Posts | H1 | H2 | H3 | H4 | H5 (exploratory) |
|---|---:|---|---|---|---|---|
| Main | 1,850 | +330% | +308% | +33% | +32% | +4% |
| 1. Without posts under 7 days old | 1,831 | +327% | +308% | +33% | +32% | +4% |
| 3. Spline of time in place of month | 1,850 | +343% | +303% | +34% | +26% | +26% (+12% to +43%) |
| 4. Original posts only | 1,369 | — | +677% | +23% | +39% | +7% |
| 5. Without unavailable content (added) | 1,790 | +359% | +123% (+40% to +251%) | +35% | +33% | −1% |
| 6. Documented breaks only (added) | 1,437 | +341% | +320% | +30% | +34% | −6% |

Analysis 2, logistic regression for total engagement above the 75th percentile (77), gives odds
ratios of 25.0 for H1 (13.5–46.2), 5.0 for H2 (2.0–12.1), 1.13 for H3 (0.79–1.63) and 2.1 for
H4 (1.3–3.5); H1, H2 and H4 are supported, H3 is not.

H1 and H4 are supported in every analysis with similar effects. H2 is supported in every analysis,
but without the 60 posts whose content is no longer available its effect falls from +308% to
+123%: part of the main estimate comes from posts whose media cannot be seen (Q17). H3 is
supported in every regression of log engagement but not in the logistic analysis: large albums
raise typical engagement, but do not clearly raise the chance of reaching the top quarter. H5 shows
no difference in the main analysis but +26% with a smooth time trend in place of posting month,
because breaks coincide with particular months; with documented breaks only it is −6% (−34% to
+34%). There is no robust evidence for a difference between class periods and breaks.

### RQ1: exploratory effects

From the confirmatory model and an extended model with source type, credited page and language
(HC3 95% intervals; no decision rule):

| Comparison | Effect (95% CI) |
|---|---|
| Video vs photo posts | −35% (−47% to −21%) |
| Shared from STI's network / own re-share / STI Legazpi pages / other pages, vs original | −80% / −81% / −72% / −62% |
| Credited to STI's national page vs not (original posts) | −86% (−91% to −78%) |
| Captions under three words vs English | +77% (+25% to +152%) |
| Caption in Filipino or Bikol vs English | +7% (−11% to +29%) |
| Weekdays vs Monday | −5% to +11%, all intervals include 0; Sunday +25% (−5% to +63%) |
| Time blocks vs 09–12 | 00–08 −5%, 13–17 +2%, 18–23 +17% (−1% to +39%) |

Every kind of shared post has far lower engagement than original posts, and so do original posts
credited to STI's national page, which carry national content. Video posts have lower engagement
than photo posts. Captions under three words (102 posts: 43 page updates such as cover-photo
changes, 52 single-image posts and 10 albums, nearly all original) have higher engagement than
English captions, with page updates and the other features held constant. Language, weekday and time of day show no clear differences.

### RQ2: model selection on the training posts

`src/rq2_models.py` (`results/rq2_cv.json`, `figures/rq2_cv.png`) compared the baselines and models
of the [protocol](rq2_protocol.md) with the five-fold expanding-window cross-validation on the
1,516 training posts (fits of 256 to 1,264 posts, each validated on the next 252). The test posts
were not used. Best setting of each model, mean over folds (standard error):

| | Regression: MAE, log scale | R² | Classification: ROC AUC |
|---|---|---|---|
| B1 training median / base rate | 1.040 (0.077) | −0.11 | 0.500 |
| B2 weekday | 1.049 (0.076) | −0.13 | 0.467 (0.013) |
| B3 original or shared | 0.889 (0.041) | 0.12 | 0.634 (0.031) |
| B4 trend | 1.004 (0.066) | −0.05 | 0.471 (0.051) |
| M1 ridge / logistic | 0.863 (0.025) | 0.17 | 0.687 (0.053) |
| M2 random forest | **0.859** (0.040) | 0.20 | **0.701** (0.054) |
| M3 gradient boosting | 0.879 (0.050) | 0.16 | 0.676 (0.038) |
| M4 trend plus boosting | 0.877 (0.047) | 0.17 | — |

The protocol's rule selects a simpler model within one standard error of the best. For
regression, the best mean is the random forest (depth 8, at least 5 posts per leaf; MAE 0.859),
and the original-or-shared baseline (0.889) lies within one standard error of it (0.040), so **B3
is selected**. For classification, the best is the random forest (AUC 0.701), and **logistic
regression (C = 10; AUC 0.687)** is selected; the original-or-shared baseline (0.634) is more than
one standard error below. Balanced accuracy, with a post predicted high when its predicted
probability is at least the training share of high posts (fixed before computing), is reported
in the results file.

Three observations. First, the models improve only modestly on knowing whether a post is original
or shared (MAE 0.86 against 0.89; cross-validated R² at most 0.20): most of the variation between
posts is not captured by features known at posting time. Second, the trend baseline is worse than
the plain median, because engagement did not fall at a steady rate, so a line fitted to earlier
posts does not extrapolate to the next block. Third, the fold-to-fold spread is large (standard
errors 0.02 to 0.08 in MAE) because each fold covers a different period, which makes the
one-standard-error rule favor simple models.


**Addition declared before the test evaluation (2026-12-01).** The rule selected the
original-or-shared baseline for regression and logistic regression for classification. The best
cross-validated models are also evaluated on the test posts: the random forest with depth 8 and at
least 5 posts per leaf (regression) and the random forest with unlimited depth and at least 1 post
per leaf (classification). For each, the difference in test MAE (or AUC) from the selected model is
reported with a 95% bootstrap interval. Permutation importance is computed for the random forest
regression and for the selected logistic regression; the selected regression baseline uses only
whether a post is original or shared. This addition was recorded before the test posts were used.

### RQ2: the test evaluation

`src/rq2_test.py` (`results/rq2_test.json`, `figures/rq2_test.png`, `figures/rq2_importance.png`)
refitted the models on all 1,516 training posts and evaluated them once on the 334 test posts
(July to November 2026), with 95% bootstrap intervals over test posts. The high-engagement
threshold from the training posts is 85; 11.1% of the test posts exceed it, against 25% of the
training posts.

| Regression | Test MAE, log scale (95% CI) | R² | Mean error |
|---|---|---|---|
| B1 training median | 1.181 (1.089–1.277) | −0.29 | +0.70 |
| B2 weekday median | 1.181 (1.093–1.276) | −0.28 | +0.68 |
| B3 original or shared median (selected) | 0.897 (0.817–0.984) | 0.16 | +0.48 |
| B4 linear trend | 1.060 (0.976–1.146) | −0.01 | +0.12 |
| Random forest (declared addition) | 0.831 (0.759–0.908) | 0.30 | +0.36 |

| Classification | Test ROC AUC (95% CI) | Balanced accuracy |
|---|---|---|
| B1 training base rate | 0.500 | 0.500 |
| B2 weekday rate | 0.484 (0.382–0.587) | 0.519 |
| B3 original or shared rate | 0.697 (0.669–0.724) | 0.697 |
| B4 logistic trend | 0.524 (0.422–0.626) | 0.500 |
| Logistic regression (selected) | 0.688 (0.616–0.759) | 0.537 |
| Random forest (declared addition) | 0.793 (0.730–0.853) | 0.703 |

The selected regression baseline performed on the test posts as in cross-validation (MAE 0.897
against 0.889). The random forest, declared as an addition before the test, was better: its MAE
was 0.067 lower (95% CI 0.025 to 0.110) and it explained 30% of the variance on the test posts.
For classification, the selected logistic regression did no better than the original-or-shared
rate (AUC 0.688 against 0.697), while the random forest reached 0.793, 0.105 above the selected
model (95% CI 0.036 to 0.174). Without the 19 test posts under 7 days old the results are nearly
unchanged (selected regression 0.908, random forest 0.844; logistic AUC 0.689, random forest
0.798).

Every model overestimated engagement in the test period (mean errors +0.12 to +0.70 on the log
scale): engagement was lower from July 2026 than in the training period, and no feature known at
posting time anticipates that drop. The trend baseline has the smallest bias but the most noise.
Permutation importance shows that the random forest relies almost entirely on source type
(shuffling it raises the test MAE by 0.42) and, far behind, media type (0.036); every other
feature adds less than 0.01. The selected logistic regression relies on source type, original or
shared and the number of images.

In short, a post's engagement can be predicted only modestly from information available at
posting time, and almost all of what can be predicted comes from whether and from where a post
was shared. The pre-specified one-standard-error rule chose the simplest adequate models; on the
test posts, the more flexible random forest did better, by a margin that is clear in the
intervals but small in absolute terms.

The first test run stored the undefined Spearman correlation of the constant training-median
prediction as a non-numeric value. The script was corrected to record it as undefined and rerun
with the same seeds; every other value was identical to the first run.

## Post categories (2026-12-01)

### Work

| Step | Output |
|---|---|
| Codebook | `docs/codebook.md`: categories, labeling procedure, classifier and H6 analysis, committed before labeling |
| Hand labels | `src/categories.py`; `configs/category_labels.json` (post ids and categories only) |
| Classifier | `src/rq3_classifier.py` -> `results/rq3_classifier.json`, `data/processed/categories.csv` (not committed), `figures/rq3_confusion.png`, `figures/rq3_categories.png` |
| H6 | `src/rq3_h6.py` -> `results/rq3_h6.json`, `figures/rq3_h6.png` |
| Checks | `src/check_rq3.py`: codebook unchanged and committed before the labels, labels valid and text-free, keyword baseline as in the codebook, classifier and H6 reproduced |
| Notebook | `notebooks/05_categories.ipynb` |

**Key findings.**

| Question | Finding |
|---|---|
| What the page posts about | events 39%, features 19%, enrollment 16%, advisories 8%, achievements 7%, other 6%, greetings 4% |
| Can categories be classified? | moderately: macro-F1 0.54 for TF-IDF, equal to keyword rules (0.55); enrollment, advisories and events well, features and other poorly |
| Which categories engage most? | advisories (median 52) and other (55.5); enrollment least (22) |
| H6 | not supported: −5% (−19% to +11%) |
| Agreement between coders | not measured (single coder) |

### Decisions before labeling

The [codebook](codebook.md) fixes the seven categories (Achievement, Event, Enrollment and
admissions, Advisory, Greeting and observance, Feature and engagement, Other), the labeling
procedure, the classifier and the H6 analysis. It was committed before any post was labeled.

- **Labels from text only.** Each post is labeled from its prepared caption text, the same input
  the classifier receives.
- **Sample.** 200 posts at random from the 1,748 with at least three caption words; a second coder
  labels a random 60 of them blind, for Cohen's kappa. The primary coder's labels are used.
- **Classifier.** TF-IDF of word and character n-grams with logistic regression, against a
  most-common-category baseline and keyword rules fixed in the codebook; repeated stratified
  cross-validation, macro-F1 as the primary metric.
- **No transformer.** A multilingual transformer was considered and not used: with 200 labels,
  fine-tuning tends to overfit, the captions carry strong keyword signals, Bikol is barely covered
  by such models, and the model would add a large dependency and weaken exact reproducibility.
- **H6.** Tested on all 1,748 categorizable posts, with hand labels where available and predicted
  labels elsewhere; least squares of log(1 + engagement) on the categories with posting month,
  weekday, time block, page update and shared as controls. The contrast compares the
  size-weighted means of Achievement and Event with those of Advisory and Greeting and observance;
  bootstrap interval and HC3 p-value; supported if positive with p < 0.05. Sensitivity analyses:
  hand-labeled posts only, and adding the RQ1 features. Media type and names present are left out
  of the main model because they are part of what distinguishes the categories.

### Deviation: no second coder

The codebook planned a blind second coding of 60 of the 200 labeled posts to measure agreement
between coders (Cohen's kappa). The second coding was not carried out, so agreement was not
measured, and all 200 labels come from one coder. The labels are therefore one reading of the
codebook; how consistently another reader would apply it is unknown. The classifier and H6 use
these labels as planned. In the labeling, posts announcing institutional partnerships fitted none
of the six purposes and were labeled Other, and mental-health guidance (how to help someone) was
labeled Feature and engagement as information and tips.

Labeled categories (200 posts): Event 65, Enrollment and admissions 36, Feature and engagement 33,
Advisory 21, Achievement 18, Other 16, Greeting and observance 11. Every category has at least five
labels, so none is merged into Other.

### RQ3: the category classifier

`src/rq3_classifier.py` (`results/rq3_classifier.json`, `figures/rq3_confusion.png`,
`figures/rq3_categories.png`) compared the models of the [codebook](codebook.md) by stratified
five-fold cross-validation repeated ten times on the 200 labeled posts.

| Model | Macro-F1 (SE) | Accuracy |
|---|---|---|
| Most common category | 0.070 | 0.325 |
| Keyword rules | 0.545 (0.008) | 0.615 |
| TF-IDF logistic, C = 0.1 | 0.513 (0.011) | 0.564 |
| TF-IDF logistic, C = 1 (selected) | 0.544 (0.013) | 0.615 |
| TF-IDF logistic, C = 10 | 0.529 (0.013) | 0.621 |
| TF-IDF logistic, C = 100 | 0.526 (0.013) | 0.620 |

C = 1 has the best mean macro-F1 and is selected (C = 0.1 lies more than one standard error below
it). The classifier does no better than the keyword rules fixed in advance (0.544 against 0.545).
Per category, its cross-validated F1 is 0.83 for Enrollment and admissions, 0.72 for Advisory and
for Event, 0.49 for Achievement, 0.47 for Greeting and observance, 0.39 for Feature and engagement
and 0.19 for Other. Categories with distinctive wording are recognized well; Feature and
engagement and Other, defined by the absence of a specific purpose, are not, and achievements are
often taken for features (26% of them).

With 200 labels from one coder, the scores describe how well the classifier reproduces these
labels. As fixed in the codebook, the selected classifier predicts the category of the 1,548
unlabeled posts with at least three caption words; with the 200 hand labels this gives categories
for 1,748 posts: Event 39% (675), Feature and engagement 19% (332), Enrollment and admissions 16%
(281), Advisory 8% (144), Achievement 7% (129), Other 6% (112) and Greeting and observance 4% (75).
Shares based on predicted labels inherit the classifier's errors.

### RQ3: H6 and engagement by category

`src/rq3_h6.py` (`results/rq3_h6.json`, `figures/rq3_h6.png`) tested H6 as fixed in the codebook
on the 1,748 categorizable posts (54 parameters). Within the pairs, the categories are weighted by
their numbers of posts: Achievement 0.16 and Event 0.84; Advisory 0.66 and Greeting and observance
0.34.

| Analysis | Posts | H6 effect (95% bootstrap CI) | p (HC3) | Result |
|---|---:|---|---|---|
| Main | 1,748 | −5% (−19% to +11%) | 0.50 | not supported |
| 1. Hand-labeled posts only | 200 | +27% (−35% to +146%) | undefined | — |
| 2. Adding the RQ1 features | 1,748 | −11% (−24% to +5%) | 0.14 | not supported |

**H6 is not supported**: with the timing and sharing controls, achievement and event posts do not
receive more engagement than advisories and greetings. Among the hand-labeled posts the HC3 standard
error is undefined, because two posts are the only labeled post of their month and are fitted
exactly (leverage 1); the bootstrap interval is wide and includes zero.

Median total engagement by category (95% bootstrap intervals): Other 55.5 (32–75), Advisory 52
(44–74), Event 34 (30–39), Greeting and observance 33 (23–38), Achievement 31 (15–56), Feature and
engagement 25 (22–29), Enrollment and admissions 22 (19–26). Advisories, the category that includes
class suspensions, resumptions and schedule changes, have among the highest engagement, which runs
against the expectation behind H6; enrollment and admissions posts have the lowest. "Other"
combines condolences, partnership announcements and posts of unclear purpose and is not
interpretable as a group. Predicted labels carry classifier errors (macro-F1 0.54), which tend to
blur differences between categories.

## Paper and data release (2026-12-01)

The paper is written for the project repository (no venue template), and the derived dataset is
released under CC BY 4.0. Every number in the paper is a LaTeX macro written by
`src/paper_numbers.py` from the results and configuration files (`paper/numbers.tex`; the same
numbers as text in `results/paper_numbers.json`), so the text cannot drift from the results.
Writing the script corrected two values in these documents: four breaks, not five, are documented
at both ends, and the H2 effect without unavailable content is +123% (122.5%), not +122%.

### Data release

`src/release.py` writes `data/release/sti_legazpi_posts_features.csv`: one row per post with
42 columns of derived features, outcomes, the post category (hand label for 200 posts, classifier
prediction for 1,548, none for 102) and the train/test assignment. It contains no caption text, no
comment text and no page names. Every column is described in
[data_dictionary.md](data_dictionary.md), and the file is released under CC BY 4.0 with its
SHA-256 in `data/release/README.md`. `src/check_release.py` verifies that a fresh build reproduces
the file, that every column is documented, that no column holds free text, that the values match
the feature table, the hand labels and the frozen split, and that the license and checksum are on
record.


### Paper checks

`src/check_paper.py` verifies the manuscript against the results: `paper/numbers.tex` equals a
fresh run of `src/paper_numbers.py`; every macro used in the text is defined; the text contains no
typed decimal or percentage (figure widths, the license version and the design constants 95%,
0.05 and 5,000 excepted); every citation has a bibliography entry and every entry is cited; every
figure file is included and a fresh drawing from the results files reproduces it byte for byte;
`CITATION.cff` gives the paper's title and author; and the paper compiles with Tectonic without
undefined references or overfull lines, with the same page count as the committed PDF (8 pages).
A planted typed result ("0.831", "330%", "1,850") was detected by the typed-number rule. The same script checks
that every number in the README's write-up is a value from `results/paper_numbers.json`; it
catches a number that is not in the paper, though not a paper number used in the wrong place.
The bibliography was trimmed to the ten works the paper relies on: the context studies, the
pre-registration rationale, the statistical procedures, random forests and the two software
libraries.

The citation file (`CITATION.cff`) lets GitHub show a citation for the repository. The references
of the paper were written from the author's records and should be verified against the original
sources before the paper is submitted elsewhere.

### Archiving

Release v1.0.0 of the repository (code, results, paper and released dataset) is archived on
Zenodo, doi: 10.5281/zenodo.24713390. The paper is archived on its own as a preprint, doi:
10.5281/zenodo.24713849, and the two records link to each other. A distribution copy of the paper,
`paper/Quizon_2026_STI_Legazpi_Facebook_engagement.pdf`, is built from the same source without the
sentence on the college's permission in the section on limitations and ethics.

## LinkedIn carousel (2026-12-01)

The results are summarized for LinkedIn in ten 4:5 cards (`figures/carousel/carousel.pdf`, one
page per card) and a post text, both written by `src/carousel.py`; the post text is kept
locally and is not part of the repository. Each
card states one finding as its headline, gives the numbers in a subtitle, shows one chart, and
ends with a takeaway line and a short method note; the cards are set in Merriweather and Nunito
Sans on STI blue with one yellow accent, without the institution's logo. No caption is quoted.

| Card | Headline | Chart |
|---|---|---|
| 1 | What makes a college post take off? | Posts per month |
| 2 | The page's own posts win, every year | Median engagement of original and shared posts by year |
| 3 | Photos carry the page | Median engagement by media type and album size |
| 4 | Only the biggest albums stand out | Median engagement by number of photos |
| 5 | Naming people helps | Median engagement with and without a named person, by group |
| 6 | When the page posts barely matters | Effects of weekday, time of day and school period with 95% intervals |
| 7 | What goes with more engagement | The main regression effects with 95% intervals |
| 8 | Engagement is hard to predict | Test error of the baselines and the random forest |
| 9 | Advisories beat enrollment ads | Median engagement by post category |
| 10 | A few posts carry the page | Share of all engagement by tenth of the posts |

Every number in the text is a placeholder filled from `results/paper_numbers.json`, so the cards
and the post cannot disagree with the paper; chart values are read from the results files or, for
cards 2, 4, 5 and 10, computed from the feature table. Card 4 shows a pattern the confirmatory test
does not: engagement is flat from one to nineteen photos, and the H3 effect for ten or more photos
comes from albums of twenty or more. `src/check_carousel.py` verifies that a fresh drawing
reproduces every card pixel for pixel, that the PDF has ten 1080 x 1350 pages with embedded
fonts, that the text templates contain no typed number, that no text leaves the margins or overlaps
other text (a planted overlap is detected), and that the post text is current. The fonts are
fetched from a fixed commit of the Google Fonts repository by `src/get_fonts.py`.
