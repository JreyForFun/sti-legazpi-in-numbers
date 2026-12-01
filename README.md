# STI Legazpi in Numbers

What drives engagement on a college Facebook page? This project studies 1,850 public posts
published by the Facebook page of STI College Legazpi between October 2023 and November 2026. It
examines which post features are associated with higher engagement, how well engagement can be
predicted from information available at posting time, and whether post categories can be
classified automatically from captions.

**Paper:** [paper/main.pdf](paper/main.pdf), *What Drives Engagement on a College Facebook Page?
A Pre-registered Analysis of 1,850 Posts from STI College Legazpi* (sources in [paper/](paper/README.md)).
The full methods, results and decisions are in the technical report,
[docs/report.md](docs/report.md), which opens with a table of key findings.

The hypotheses were fixed before the data were explored ([docs/hypotheses.md](docs/hypotheses.md)),
and the model-evaluation protocol before any model was trained
([docs/rq2_protocol.md](docs/rq2_protocol.md)); the newest posts were held out and used once, at
the end. Every number in the paper is generated from the results files by a script.

## Main findings

- **Original posts and photos engage most.** Holding posting time and the other features constant,
  the page's own posts received far more engagement than posts it shared, photo posts more than
  posts without an image, large albums more than single images, and posts naming a person more
  than other posts. All four confirmatory hypotheses were supported.
- **Engagement is only modestly predictable at posting time.** The best model explained under a
  third of the variation in engagement of the newest posts, and most of its value came from
  whether, and from where, a post was shared.
- **Keyword rules categorize posts as well as a trained classifier.** Achievement and event posts
  did not engage more than advisories and greetings.

**Status:** complete. Phases 1–7 (data, exploration, features, models, post categories, paper and
data release, LinkedIn carousel) are done; see [docs/report.md](docs/report.md). The carousel is
[figures/carousel/carousel.pdf](figures/carousel/carousel.pdf), with its post text in
[docs/linkedin_post.md](docs/linkedin_post.md).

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
derived, non-textual features are released, in [`data/release/`](data/release/README.md). The
scripts in Phase 1 need the raw data and the private name lists, which are not public; the
configs, checks and documents show what they do and what they found. STI College Legazpi gave
permission to use and name its page and to publish the analysis.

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

### Phase 2: exploration

| Command | What it does |
|---|---|
| `venv\Scripts\python src\explore.py` | Writes the six exploration figures to `figures/` and every number to `results/phase2_summary.json` |

### Phase 3: features

| Command | What it does |
|---|---|
| `venv\Scripts\python src\text_features.py` | Prepares the caption text for caption features, writing `data/processed/feature_text.csv` (not committed) |
| `venv\Scripts\python src\language.py --summary` | Agreement of the language rule with the hand labels (`--sample` draws the blind validation sample) |
| `venv\Scripts\python src\features.py` | Builds the feature table `data/processed/features.csv` (no text) and the feature distributions in `results/phase3_summary.json` |

### Phase 4: models

| Command | What it does |
|---|---|
| `venv\Scripts\python src\rq1_model.py` | The confirmatory RQ1 regression: effects, intervals, Holm-corrected tests (`results/rq1_results.json`, `figures/rq1_effects.png`) |
| `venv\Scripts\python src\rq1_sensitivity.py` | Sensitivity analyses and exploratory effects for RQ1 (`results/rq1_sensitivity.json`, `figures/rq1_sensitivity.png`) |
| `venv\Scripts\python src\rq2_models.py` | RQ2 model selection by time-ordered cross-validation on the training posts (`results/rq2_cv.json`, `figures/rq2_cv.png`) |
| `venv\Scripts\python src\rq2_test.py` | The single RQ2 test evaluation on the newest posts (`results/rq2_test.json`, `figures/rq2_test.png`, `figures/rq2_importance.png`); refuses a second run |

### Phase 5: post categories

| Command | What it does |
|---|---|
| `venv\Scripts\python src\categories.py --sample` | Writes the private coding sheets for the hand-labeled sample (`docs/codebook.md`) |
| `venv\Scripts\python src\rq3_classifier.py` | Cross-validates the category classifier, predicts categories for all posts (`results/rq3_classifier.json`, figures) |
| `venv\Scripts\python src\rq3_h6.py` | Tests H6 and summarizes engagement by category (`results/rq3_h6.json`, `figures/rq3_h6.png`) |

### Phase 6: paper and data release

| Command | What it does |
|---|---|
| `venv\Scripts\python src\paper_numbers.py` | Writes every number quoted in the paper as a LaTeX macro (`paper/numbers.tex`) and as text (`results/paper_numbers.json`) |
| `venv\Scripts\python src\plot_paper.py` | Draws the five print-size figures of the paper from the results files (`paper/figures/*.pdf`) |
| `tectonic main.tex` (in `paper/`) | Compiles the paper to `paper/main.pdf` (see [paper/README.md](paper/README.md)) |
| `venv\Scripts\python src\release.py` | Builds the released dataset `data/release/sti_legazpi_posts_features.csv` (no text) |

### Phase 7: LinkedIn carousel

| Command | What it does |
|---|---|
| `venv\Scripts\python src\get_fonts.py` | Downloads Merriweather and Nunito Sans (SIL Open Font License) from a fixed commit of the Google Fonts repository and writes the static weights to `tools/fonts/` (not in Git) |
| `venv\Scripts\python src\carousel.py` | Draws the ten 4:5 cards (`figures/carousel/card_01.png` to `card_10.png`, and `carousel.pdf` for upload) and writes the post text `docs/linkedin_post.md`, every number from `results/paper_numbers.json` |

Walkthroughs: `notebooks/01_data_checks.ipynb`, `notebooks/02_exploration.ipynb`,
`notebooks/03_features.ipynb`, `notebooks/04_models.ipynb` and `notebooks/05_categories.ipynb`. How to read
each figure: [docs/figures.md](docs/figures.md).

## Checks (each prints PASS or FAIL)

| Command | What it checks |
|---|---|
| `venv\Scripts\python src\check_setup.py` | Python version, pinned packages, a test regression and a test figure |
| `venv\Scripts\python src\check_raw.py` | The raw post and media files: fingerprints, row count, ids, dates, engagement sums, weekdays, media consistency; lists data quirks |
| `venv\Scripts\python src\check_deidentify.py` | De-identification: rules on known examples, no leftover comment text or names, every candidate reviewed |
| `venv\Scripts\python src\check_split.py` | The time split: reproducible, disjoint, every training post older than every test post, frozen |
| `venv\Scripts\python src\check_explore.py` | The exploration: summary and figures reproducible, counts consistent, no caption text (any 40-character run) or personal names in repository files |
| `venv\Scripts\python src\check_text.py` | The caption text for features: rules on known examples, nothing left to clean, text only removed, output not committed |
| `venv\Scripts\python src\check_features.py` | The feature table: reproducible, no text columns, no information from later posts or from engagement, values in range |
| `venv\Scripts\python src\check_rq1.py` | RQ1: confirmatory model reproduced, coding and decision rule as recorded, sensitivity estimates, hypotheses file unchanged |
| `venv\Scripts\python src\check_rq2.py` | RQ2: protocol unchanged, no test post in model selection, selection rule, addition declared before the test, test run once, test metrics reproduced |
| `venv\Scripts\python src\check_rq3.py` | RQ3: codebook unchanged and before the labels, labels valid and text-free, keyword baseline, classifier and H6 reproduced |
| `venv\Scripts\python src\check_release.py` | The released dataset: reproducible, every column documented, no text, consistent with the analysis, license and checksum on record |
| `venv\Scripts\python src\check_carousel.py` | The carousel: reproducible, ten 4:5 cards with embedded fonts, no typed numbers, a clean layout (no text outside the margins or overlapping), post text current |
| `venv\Scripts\python src\check_paper.py` | The paper: numbers current and only from macros, every citation and figure present and used, figures current, citation file consistent, compiles cleanly (needs Tectonic) |

## Folders

| Folder | Contents |
|---|---|
| `data/raw/` | Collected posts (not stored in Git) |
| `data/processed/` | Cleaned, de-identified data produced by scripts (not stored in Git) |
| `data/release/` | Released dataset of derived features (CC BY 4.0) |
| `configs/` | Settings, seeds and checksums |
| `src/` | Analysis and figure code |
| `notebooks/` | Walkthroughs |
| `figures/` | Charts |
| `docs/` | Technical report, analysis plans, codebook, data dictionary, design decisions, figure guide, glossary, ethics |
| `results/` | Results of every analysis (JSON) |
| `paper/` | Paper source and PDF |

## Citation

Please cite the paper and dataset as given in [CITATION.cff](CITATION.cff) (GitHub shows it under
"Cite this repository"):

Quizon, J. R. I. (2026). *What Drives Engagement on a College Facebook Page? A Pre-registered
Analysis of 1,850 Posts from STI College Legazpi*. <https://github.com/JreyForFun/sti-legazpi-in-numbers>

## License

Code and documentation are released under the [MIT License](LICENSE). The derived dataset in
[`data/release/`](data/release/README.md) is released under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); its columns are described in
[docs/data_dictionary.md](docs/data_dictionary.md). The raw posts and captions are not distributed
(see [Data and privacy](#data-and-privacy)).
