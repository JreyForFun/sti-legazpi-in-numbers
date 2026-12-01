# STI Legazpi in Numbers

**What Drives Engagement on a College Facebook Page? A Pre-registered Analysis of 1,850 Posts
from STI College Legazpi**

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey.svg)](data/release/README.md)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](requirements.txt)

[Paper (PDF)](paper/main.pdf) · [Technical report](docs/report.md) ·
[Dataset](data/release/README.md) · [LinkedIn summary](figures/carousel/carousel.pdf)

## Overview

Colleges rely on their Facebook pages to announce events, publish advisories and recruit
students, yet little is known about which posts their audiences respond to. This study analyzes
every post published by the public Facebook page of STI College Legazpi from October 2023 to
November 2026, with reactions, comments and shares recorded on 29 November 2026. It asks which
post features are associated with engagement, how well engagement can be predicted at the time of
posting, and whether post categories can be recognized automatically from captions.

The analysis was pre-registered: the hypotheses and their statistical model
([docs/hypotheses.md](docs/hypotheses.md)), the prediction protocol
([docs/rq2_protocol.md](docs/rq2_protocol.md)) and the category codebook
([docs/codebook.md](docs/codebook.md)) were committed before the corresponding data were
analyzed, and the newest posts were held out for a single final test.

## Key results

<!-- results: every value below is taken from results/paper_numbers.json -->
| Question | Result (95% interval) |
|---|---|
| Original posts vs. posts shared from other pages (H1) | +330% engagement (+288% to +378%) |
| Photo posts vs. posts without a photo or video (H2) | +308% (+195% to +465%) |
| Albums of ten or more photos vs. a single photo (H3) | +33% (+19% to +49%) |
| Posts that name a person vs. posts that do not (H4) | +32% (+8% to +59%) |
| Class periods vs. school breaks (H5) | +4% (-13% to +23%), no clear difference |
| Prediction on the newest 334 posts (RQ2) | R² 0.30 for a random forest; 0.16 from original-or-shared alone |
| Category classification (RQ3) | macro-F1 0.544 for a classifier; 0.545 for keyword rules |
<!-- end results -->

Effects are differences in engagement holding posting month and the other features constant.
H1 to H4 were confirmatory and are supported after Holm correction; H5 was exploratory.

![Effects of post features on engagement, with 95% intervals](figures/rq1_effects.png)

## Repository structure

```text
configs/         settings, seeds, checksums and the frozen train/test split
data/release/    released feature table (raw and processed data are not tracked)
docs/            technical report, analysis plans, codebook, data dictionary, ethics
figures/         figures, including the LinkedIn cards in figures/carousel/
notebooks/       walkthroughs of the data checks, exploration, features, models and categories
paper/           LaTeX source and PDF of the paper
results/         results of each analysis (JSON)
src/             analysis code and verification scripts
```

## Reproducing the analysis

### Requirements

Python 3.14 with the pinned packages in `requirements.txt` (`requirements-lock.txt` records the
full environment):

```bash
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt     # Windows
venv/bin/python -m pip install -r requirements.txt         # macOS / Linux
```

### Pipeline

The scripts run in the order below. The first steps need the raw data and the private name
lists, which are not distributed; their configurations, checks and outputs document what they
did.

```bash
python src/deidentify.py        # clean the captions and mask personal names (raw data)
python src/split.py             # freeze the time-based train/test split
python src/explore.py           # descriptive figures and summary
python src/text_features.py     # caption text for the caption features
python src/features.py          # feature table, one row per post
python src/rq1_model.py         # pre-registered regression (RQ1)
python src/rq1_sensitivity.py   # sensitivity analyses
python src/rq2_models.py        # model selection by time-ordered cross-validation (RQ2)
python src/rq2_test.py          # single evaluation on the test posts
python src/rq3_classifier.py    # post categories (RQ3)
python src/rq3_h6.py            # engagement by category
python src/paper_numbers.py     # every number quoted in the paper
python src/plot_paper.py        # figures of the paper
python src/release.py           # released dataset
python src/carousel.py          # LinkedIn summary (fonts: python src/get_fonts.py)
```

`rq2_test.py` refuses a second run, since the test posts were reserved for one evaluation. The
paper is compiled with [Tectonic](https://tectonic-typesetting.github.io/); see
[paper/README.md](paper/README.md).

### Verification

Each step has a `src/check_*.py` script that reruns it, compares the output with the committed
results and prints PASS or FAIL:

```bash
for f in src/check_*.py; do python "$f"; done                          # bash
Get-ChildItem src\check_*.py | ForEach-Object { python $_.FullName }   # PowerShell
```

## Data availability and ethics

The posts were collected from the page's public timeline. Captions may contain the names of
students and other private individuals; they were cleaned and personal names were masked before
analysis, as described in [docs/ethics.md](docs/ethics.md). The raw posts, captions and name lists
are not distributed. A table of derived, non-textual features for all 1,850 posts is released
under CC BY 4.0 in [data/release/](data/release/README.md), with every column described in
[docs/data_dictionary.md](docs/data_dictionary.md). STI College Legazpi gave permission to use and
name its page and to publish the analysis.

## Citation

If you use this work, please cite it as follows (also available through GitHub's "Cite this
repository", from [CITATION.cff](CITATION.cff)):

```bibtex
@misc{quizon2026engagement,
  author = {Quizon, J. R. I.},
  title  = {What Drives Engagement on a College Facebook Page? A Pre-registered Analysis of
            1,850 Posts from STI College Legazpi},
  year   = {2026},
  url    = {https://github.com/JreyForFun/sti-legazpi-in-numbers}
}
```

## License

The code is released under the [MIT License](LICENSE) and the dataset under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
