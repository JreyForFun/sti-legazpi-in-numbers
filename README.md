# STI Legazpi in Numbers

What drives engagement on a college Facebook page? This project studies 1,850 public posts
published by the Facebook page of STI College Legazpi between October 2023 and November 2026. It
examines which post features are associated with higher engagement, how well engagement can be
predicted from information available at posting time, and whether post categories can be
classified automatically from captions.

**Status:** in progress (Phase 1 complete: setup, data checks, de-identification and time split;
revised once after the data were re-collected, see [docs/report.md](docs/report.md)).

## Research questions

1. Which post features (original or shared, content type, media, posting time, academic-calendar
   period) are associated with higher engagement?
2. How well can a machine-learning model predict a post's engagement level from features
   available at posting time?
3. Can post categories (events, achievements, enrollment, advisories, greetings) be classified
   automatically from captions, and which categories engage most?

## Data and privacy

The raw post data include captions, which may contain names of private individuals. Raw data are
not stored in this repository. Captions are cut to the caption text (removing captured comments)
and personal names are masked before analysis; see [docs/ethics.md](docs/ethics.md). Only
derived, non-textual features will be released. The scripts in Phase 1 need the raw data and
the private name lists, which are not public; the configs, checks and documents show what they
do and what they found.

## Setup

Requires Python 3.14 (the version used for development).

Windows (PowerShell):

```powershell
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
```

`requirements-lock.txt` lists every installed package version on the development computer (Windows).

## Reproducing the results

### Phase 1: data checks

| Command | What it does |
|---|---|
| `venv\Scripts\python src\make_manifest.py` | Records the raw post file's SHA-256, shape and date range (`--media` for the media file); replacing a file needs `--force --reason` |
| `venv\Scripts\python src\deidentify.py` | Cleans captions and masks personal names, writing `data/processed/posts_clean.csv` (needs the private word lists) |
| `venv\Scripts\python src\deidentify.py --candidates` | Lists name candidates not yet reviewed |
| `venv\Scripts\python src\review_sample.py` | Draws the 100 captions for the manual review; `--summary` prints the recorded reviews |
| `venv\Scripts\python src\split.py` | Applies the freshness rule and freezes the time-based test split in `configs/split.json`; re-making it needs `--force --reason` |

## Checks (each prints PASS or FAIL)

| Command | What it checks |
|---|---|
| `venv\Scripts\python src\check_setup.py` | Python version, pinned packages, a test regression and a test figure |
| `venv\Scripts\python src\check_raw.py` | The raw post and media files: fingerprints, row count, ids, dates, engagement sums, weekdays, media consistency; lists data quirks |
| `venv\Scripts\python src\check_deidentify.py` | De-identification: rules on known examples, no leftover comment text or names, every candidate reviewed |
| `venv\Scripts\python src\check_split.py` | The time split: reproducible, disjoint, every training post older than every test post, frozen |

## Folders

| Folder | Contents |
|---|---|
| `data/raw/` | Collected posts (not stored in Git) |
| `data/processed/` | Cleaned, de-identified data produced by scripts (not stored in Git) |
| `configs/` | Settings, seeds and checksums |
| `src/` | Analysis and figure code |
| `notebooks/` | Walkthroughs |
| `figures/` | Charts |
| `docs/` | Technical report, design decisions, figure guide, glossary |
| `results/` | Final model results |
| `paper/` | Paper source and PDF |

## License

Code and documentation are released under the [MIT License](LICENSE). The license does not
cover the raw post data, which are not distributed (see [Data and privacy](#data-and-privacy)); the
license for the derived dataset will be stated when it is released (Phase 6).
