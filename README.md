# STI Legazpi in Numbers

What makes a post on a college Facebook page get reactions, comments and shares? This repository
holds the code, results and paper of a study of all 1,850 posts that the Facebook page of
STI College Legazpi published between October 2023 and November 2026.

The paper is [paper/main.pdf](paper/main.pdf). The technical report,
[docs/report.md](docs/report.md), records every step and decision in more detail.

![Effects of post features on engagement, with 95% intervals](figures/rq1_effects.png)

## Findings

The page's own posts drew far more engagement than the posts it shared, and posts with photos far
more than posts without a photo or video. Albums helped, though mostly the very large ones, and
posts that named a person did somewhat better. When a post went up (the day, the hour, or class
weeks versus breaks) made no clear difference. Five of these comparisons were hypotheses written
down before the data were explored ([docs/hypotheses.md](docs/hypotheses.md)); the first four
held up, and the fifth, class weeks versus breaks, did not.

Predicting how a post will do before it goes out is hard. A random forest trained on older posts
did best on the newest ones, but most of what it knew came down to whether, and from where, a
post was shared. For sorting posts into categories (events, achievements, enrollment, advisories
and so on), a plain keyword list worked as well as a trained text classifier, and advisories drew
more engagement than enrollment posts.

## Data and privacy

The posts were collected from the page's public timeline. Captions can contain the names of
students and other private individuals, so they were cleaned and personal names were masked
before any analysis ([docs/ethics.md](docs/ethics.md)). The raw posts, the captions and the name
lists are not published. What is published is a table of derived, non-textual features for every
post, under CC BY 4.0, in [data/release/](data/release/README.md). STI College Legazpi gave
permission to use and name its page and to publish the analysis.

## Running the code

The code uses Python 3.14.

```bash
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt     # Windows
venv/bin/python -m pip install -r requirements.txt         # macOS / Linux
```

The scripts run in this order (shown for an activated environment). The first ones need the raw
data and the private name lists, so they cannot be rerun from this repository alone; their
configs, checks and outputs show what they did.

```bash
python src/deidentify.py        # clean the captions and mask names (raw data)
python src/split.py             # freeze the time-based train/test split
python src/explore.py           # descriptive figures and summary
python src/text_features.py     # caption text for the caption features
python src/features.py          # one row of features per post
python src/rq1_model.py         # the pre-registered regression
python src/rq1_sensitivity.py   # sensitivity analyses
python src/rq2_models.py        # model selection by cross-validation
python src/rq2_test.py          # the one-time test on the newest posts
python src/rq3_classifier.py    # post categories
python src/rq3_h6.py            # engagement by category
python src/paper_numbers.py     # every number quoted in the paper
python src/plot_paper.py        # the paper's figures
python src/release.py           # the released dataset
python src/carousel.py          # the LinkedIn cards (fonts: python src/get_fonts.py)
```

`rq2_test.py` refuses to run twice, because the test posts were meant to be used only once. The
paper compiles with [Tectonic](https://tectonic-typesetting.github.io/) (see
[paper/README.md](paper/README.md)).

Each step has a `src/check_*.py` script that reruns it, compares the result with what is
committed and prints PASS or FAIL. To run them all:

```bash
for f in src/check_*.py; do python "$f"; done                          # bash
Get-ChildItem src\check_*.py | ForEach-Object { python $_.FullName }   # PowerShell
```

The notebooks in [notebooks/](notebooks/) walk through the data checks, the exploration, the
features, the models and the post categories. [docs/figures.md](docs/figures.md) explains how to
read each figure.

## Repository layout

```text
configs/         settings, seeds, checksums and the frozen train/test split
data/release/    the released feature table (raw and processed data are not in Git)
docs/            technical report, analysis plans, codebook, data dictionary, ethics
figures/         figures, including the LinkedIn cards in figures/carousel/
notebooks/       walkthroughs
paper/           the paper (LaTeX source and PDF)
results/         the results of each analysis, as JSON
src/             analysis code and checks
```

## Citation and license

To cite this work, use [CITATION.cff](CITATION.cff) (GitHub shows it under "Cite this
repository"):

Quizon, J. R. I. (2026). *What Drives Engagement on a College Facebook Page? A Pre-registered
Analysis of 1,850 Posts from STI College Legazpi*. <https://github.com/JreyForFun/sti-legazpi-in-numbers>

The code and documentation are under the [MIT License](LICENSE). The released dataset is under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); its columns are described in
[docs/data_dictionary.md](docs/data_dictionary.md).
