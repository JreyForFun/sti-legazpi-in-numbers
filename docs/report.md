# Technical report

A record of the project, phase by phase: methods, results, decisions and revisions. Design
decisions and open questions are collected in [questions.md](questions.md).

**Status (2026-11-29):** Phase 1 complete.

## Phase 1: setup, data checks and de-identification (2026-11-29)

### Data

The dataset contains 1,469 posts published by the public Facebook page of STI College Legazpi
between 2023-10-05 and 2026-11-27. Posts were collected on 2026-11-28 and 2026-11-29 by
automated extraction in a logged-in web browser, month by month using the page's date filter,
reading post details from the page's accessibility labels. Reaction, comment and share counts are
a single snapshot taken on 2026-11-29. The page did not post between July 2021 and October 2023.

Each post has its posting time, day of week, whether it is a share of another page's post (and
if so the source page and original posting time), reaction, comment and share counts, total
engagement, an approximate photo count, a video flag, the caption up to Facebook's "See more"
cut-off, and the names of the pages involved.

### Work

| Step | Output |
|---|---|
| Environment | Python 3.14.6, pinned `requirements.txt` and `requirements-lock.txt`; `src/check_setup.py` |
| Data fingerprint | `configs/raw_manifest.json` (SHA-256, size, shape, date range), written once by `src/make_manifest.py` |
| Loader | `src/data.py`: verifies the SHA-256, then parses times, flags and counts; empty cells become missing values |
| Integrity checks | `src/check_raw.py`: ten PASS/FAIL rules plus a count of data quirks |
| De-identification | `src/deidentify.py` -> `data/processed/posts_clean.csv`; `src/check_deidentify.py`; `src/review_sample.py` |
| Time split | `src/split.py` -> `configs/split.json`; `src/check_split.py` |

### Results

All integrity rules pass: 1,469 rows with unique ids; posting times within the collection
window; total engagement equals the sum of reactions, comments and shares in every row; the
recorded day of week matches every posting date; no negative counts; and the loader rejects a
modified copy of the file.

Data quirks to be handled in cleaning:

| Quirk | Count | Interpretation |
|---|---:|---|
| Shared posts without a source page | 28 of 388 | Only the page itself is listed and the original is weeks to months older: probably re-shares of the page's own posts |
| Shared posts without an original time | 14 | Missing in the extraction |
| Source page names ending in ", view story" | 26 | Link text captured with the page name |
| Photo count of exactly 81 | 16 | Unrelated posts across three years; likely a labeling artifact of large albums |
| Photo count of 50 or more | 74 | Large albums; counts approximate |
| Posts sharing a caption with another post | 125 (36 groups) | Mostly recurring caption templates on original posts |
| Empty caption; empty page name | 1; 1 | — |
| Zero engagement | 19 | — |

Total engagement is strongly right-skewed (median 34, mean 83, maximum 9,645), which supports
modeling log(1 + total engagement).

### De-identification

Captions were read from the page's rendered text, so the raw caption field mixes the caption with
other text. In a review of 45 random captions and a count over all 1,469, the main issue was the
text after Facebook's "See more" mark: all 887 captions with the mark continue after it, with the
page category label, link previews, video player times, a repeat of the caption in shared posts,
and comments with their authors' names. Captions also contained names of students, faculty and
alumni, styled Unicode letters (1,006 captions) and obfuscation characters (22 captions).

The de-identification procedure, its evaluation and the data release policy are described in
[ethics.md](ethics.md). In summary:

| Step | Result |
|---|---|
| Cut at the "See more" mark and other non-caption markers | 887 captions truncated; 49 marked unavailable; 39 page updates (status, profile or cover photo) with no caption |
| Manual cuts of untruncated captions with comment text | 4 of the 51 untruncated captions of posts with comments |
| Name candidates reviewed | 1,178 distinct candidate words; 174 classified as personal names after the review |
| Names masked | 122 in 100 captions; personal page names in 15 source page entries |
| Manual review of 100 random cleaned captions | 1 caption with a remaining name (1.0%, 95% CI 0.2–5.4%); 4 with a masked non-name (4.0%, 1.6–9.8%) |

`src/check_deidentify.py` verifies that the cleaning rules give the expected result on
constructed examples, that no non-caption marker, styled letter or reviewed name word remains,
that every candidate was reviewed, that place and school names are not masked, and that post
counts and engagement are unchanged.

Two implementation details affected the result. NFKC normalization turns the "See more" mark
into three periods, which authors also type, so the cut is made before normalization; the first
version normalized first and found no truncated captions. A rule masking any upper-case
"SURNAME, GIVEN NAME" pattern masked capitalized headlines such as "HELLO, MONDAY, AGAIN!", and
was replaced by adding such patterns to the reviewed candidates.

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
| 0–6 days | 19 | 14 (6–34) | 0.93 |
| 7–13 days | 11 | 18 (8–64) | 1.20 |

Neither band falls below the limit, so no post is excluded. The bands are small, and the
comparison cannot rule out a modest shortfall for the newest posts; a sensitivity analysis
excluding posts under 7 days is planned for the test evaluation (Phase 4).

| Set | Posts | Period | Median total engagement |
|---|---:|---|---:|
| Training | 1,195 | 2023-10-05 to 2026-06-30 | 37 |
| Test | 274 (18.7%) | 2026-07-29 to 2026-11-27 | 19 |

No posts were collected between 2026-06-30 and 2026-07-29. This gap is probably an artifact of
the collection rather than a pause in posting (see Completeness below). Median engagement in the test period is
about half that of the training period, so the test set measures prediction under a shift in
engagement level; models must account for time trends rather than learn the average level of
the training period. Cross-validation on the training posts uses an expanding-window time
series split with five folds (`configs/split.json`). `src/check_split.py` verifies the split.

### Completeness

A review of the project before Phase 2 found that the collection is incomplete for several
months. Facebook lists a month's posts newest first, and in six months the first collected post
falls late in the month: February 2025 (from the 17th), May 2025 (28th), June 2025 (26th),
July 2025 (28th), June 2026 (17th) and July 2026 (29th), 105 posts in total. Re-shares of the
page's own posts confirm that posts existed in these gaps: of 28 such re-shares, 15 have their
original in the data (within two minutes) and 13 do not, and 9 of the 13 missing originals fall
in the six months listed (the others in August and September 2025). The pattern is consistent
with collection stopping before reaching the beginning of these months. Both measures are
reported by `src/check_raw.py`.

Until these months are re-collected, monthly post counts in them are underestimates, and the
time split (fixed on the current data) places an incomplete July 2026 at the start of the test
period.
