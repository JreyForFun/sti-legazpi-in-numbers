# STI Legazpi in Numbers

What drives engagement on a college Facebook page? This project studies 1,469 public posts
published by the Facebook page of STI College Legazpi between October 2023 and November 2026. It
examines which post features are associated with higher engagement, how well engagement can be
predicted from information available at posting time, and whether post categories can be
classified automatically from captions.

**Status:** in progress (Phase 1: setup and data checks).

## Research questions

1. Which post features (original or shared, content type, media, posting time, academic-calendar
   period) are associated with higher engagement?
2. How well can a machine-learning model predict a post's engagement level from features
   available at posting time?
3. Can post categories (events, achievements, enrollment, advisories, greetings) be classified
   automatically from captions, and which categories engage most?

## Data and privacy

The raw post data include captions, which may contain names of private individuals. Raw data are
not stored in this repository. Captions are de-identified by a script before analysis, and only
de-identified data or derived features will be released.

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
| `venv\Scripts\python src\make_manifest.py` | Records the raw file's SHA-256, shape and date range (run once) |

## Checks (each prints PASS or FAIL)

| Command | What it checks |
|---|---|
| `venv\Scripts\python src\check_setup.py` | Python version, pinned packages, a test regression and a test figure |
| `venv\Scripts\python src\check_raw.py` | The raw data: fingerprint, row count, ids, dates, engagement sums, weekdays; lists data quirks |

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
