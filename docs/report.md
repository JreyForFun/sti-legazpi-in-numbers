# Technical report

A record of the project, phase by phase: methods, results, decisions and revisions. Design
decisions and open questions are collected in [questions.md](questions.md).

**Status (2026-11-29):** Phase 1 in progress.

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
