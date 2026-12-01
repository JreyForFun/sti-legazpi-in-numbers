# STI Legazpi in Numbers

*What makes a post on a college Facebook page take off? A pre-registered look at 1,850 posts from
STI College Legazpi.*

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey.svg)](data/release/README.md)
[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](requirements.txt)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24713390.svg)](https://doi.org/10.5281/zenodo.24713390)

[Paper](https://doi.org/10.5281/zenodo.24713849) · [Technical report](docs/report.md) ·
[Dataset](data/release/README.md) · [LinkedIn summary](figures/carousel/carousel.pdf)

<!-- results: every number in this part is taken from results/paper_numbers.json -->

STI College Legazpi posts on its Facebook page about 45 times in a typical month: enrollment
notices, advisories, event photos, greetings and its students' achievements. I
wanted to know which of those posts people actually respond to, and whether that could be
predicted before a post goes out.

I collected every post the page published from October 2023 to November 2026, 1,850 in all,
with a script that read the page month by month in a logged-in web browser. Engagement here means
reactions, comments and shares added together, as they stood on 29 November 2026. Captions can
name students and other private people, so each caption was cut at Facebook's "See more" mark
(which also drops comments the script picked up), personal names were masked, and no caption text
is published.

Before comparing any engagement numbers, I wrote down five hypotheses and the regression that
would test them, and committed them to this repository ([docs/hypotheses.md](docs/hypotheses.md)).
The model looks at all posts at once and holds the posting month, weekday and time of day fixed,
so each effect is the difference one feature makes when the others are the same. The newest 334
posts, from July 2026 on, were set aside and used once, at the end, to test the prediction models.

Four of the five hypotheses held up:

| Post feature | Difference in engagement | 95% interval |
|---|---|---|
| Original post rather than a share (H1) | +330% | +288% to +378% |
| Photos rather than no photo or video (H2) | +308% | +195% to +465% |
| Ten or more photos rather than one (H3) | +33% | +19% to +49% |
| Names a person (H4) | +32% | +8% to +59% |
| Class period rather than a school break (H5) | +4% | -13% to +23% |

The page's own posts are the biggest lever. A typical original post got 48 reactions, comments
and shares; a typical shared post got 9, and the gap is there in every year. Photos matter almost
as much: a typical photo post got 34, a post with neither photo nor video 7. Part of that gap
comes from posts whose content is no longer available (58 of the 91 posts without media); without
them, the photo effect is +123%. The album effect is smaller and less certain. Albums of ten or
more photos did better in the main model, but not when the question was whether a post reaches
the top quarter of engagement (odds ratio 1.13, 95% interval 0.79 to 1.63).

![Effects of the five pre-registered post features on engagement](figures/rq1_effects.png)
*The five hypotheses. Dots are effects and lines their 95% intervals; a line that crosses zero
could be chance.*

When a post went up made no clear difference. No weekday, time of day, or class period versus
break stood out once the other features were held fixed, and every one of those intervals crosses
zero. The school calendar had to be pieced together from the page's own posts, so some break
dates are approximate.

Predicting engagement before posting was harder. I compared simple baselines with ridge
regression, random forests and gradient boosting, choosing among them by cross-validation on the
older posts. The pre-registered rule picked the simplest model that was not clearly worse: the
typical engagement of original or shared posts. I declared the random forest as an addition before
the test. On the newest posts, the forest's average error was 0.831 against 0.897 for the simple
rule, and it reached an R² of 0.30, while knowing only whether a post was shared already reached
0.16. Most of what the forest learned came down to whether, and from where, a post was shared, and
every model expected more engagement than the newest posts got.

![Prediction error and ranking quality of each model on the newest posts](figures/rq2_test.png)
*The single test on the newest posts. Lower error and higher AUC are better; lines are 95%
intervals.*

Finally, the categories. I labeled 200 posts by hand with a codebook
([docs/codebook.md](docs/codebook.md)) and trained a text classifier to sort the rest. It reached
a macro-F1 of 0.544, and a plain keyword list did just as well (0.545). Advisories drew a median of
52 reactions, comments and shares, more than events (34), achievements (31) or enrollment posts
(22). I had expected achievements and events to beat advisories and greetings; they did not (-5%,
95% interval -19% to +11%).

![Engagement by post category](figures/rq3_h6.png)
*Engagement by category. Boxes hold the middle half of the posts in each category.*

Engagement is also very uneven. The top tenth of posts collected 56% of all engagement, and a
single post collected 9,645 against a median of 31. That is why most comparisons here use medians.

There are limits to all of this. The study is observational: it shows which posts did better, not
what would happen if the page changed what it posts. The counts are a snapshot, so older posts had
longer to collect engagement, and the page gained followers over the three years. Captions were cut
off where Facebook shows "See more", image counts come from accessibility labels and are
approximate, and the page did not post at all between July 2021 and October 2023. I labeled the
categories alone, so there is no second coder to check my labels against. Collecting the posts with
a script also sits uneasily with Meta's terms of service, which is one more reason the raw data stay
private. And this is one college's page; other audiences may respond differently.

Still, the pattern is consistent from year to year: the page's own posts, with photos, are where
the engagement is, and what is posted matters far more than when.

<!-- end results -->

---

## Repository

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

Python 3.14 with the pinned packages in `requirements.txt` (`requirements-lock.txt` records the
full environment):

```bash
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt     # Windows
venv/bin/python -m pip install -r requirements.txt         # macOS / Linux
```

The scripts run in the order below. The first steps need the raw data and the private name lists,
which are not distributed; their configurations, checks and outputs document what they did.

```bash
python src/deidentify.py        # clean the captions and mask personal names (raw data)
python src/split.py             # freeze the time-based train/test split
python src/explore.py           # descriptive figures and summary
python src/text_features.py     # caption text for the caption features
python src/features.py          # feature table, one row per post
python src/rq1_model.py         # pre-registered regression
python src/rq1_sensitivity.py   # sensitivity analyses
python src/rq2_models.py        # model selection by time-ordered cross-validation
python src/rq2_test.py          # single evaluation on the test posts
python src/rq3_classifier.py    # post categories
python src/rq3_h6.py            # engagement by category
python src/paper_numbers.py     # every number quoted in the paper
python src/plot_paper.py        # figures of the paper
python src/release.py           # released dataset
python src/carousel.py          # LinkedIn summary (fonts: python src/get_fonts.py)
```

`rq2_test.py` refuses a second run, since the test posts were reserved for one evaluation. The paper
is compiled with [Tectonic](https://tectonic-typesetting.github.io/); see
[paper/README.md](paper/README.md). Each step has a `src/check_*.py` script that reruns it,
compares the output with the committed results and prints PASS or FAIL:

```bash
for f in src/check_*.py; do python "$f"; done                          # bash
Get-ChildItem src\check_*.py | ForEach-Object { python $_.FullName }   # PowerShell
```

## Data and ethics

The raw posts, captions and name lists are not distributed. A table of derived, non-textual
features for every post is released under CC BY 4.0 in [data/release/](data/release/README.md),
with each column described in [docs/data_dictionary.md](docs/data_dictionary.md). The cleaning and
masking are described in [docs/ethics.md](docs/ethics.md). STI College Legazpi gave permission to
use and name its page and to publish the analysis.

## Citation

The paper is archived on Zenodo, doi: [10.5281/zenodo.24713849](https://doi.org/10.5281/zenodo.24713849); the code, results and
dataset are archived separately, doi:
[10.5281/zenodo.24713390](https://doi.org/10.5281/zenodo.24713390). If you use this work, please cite
the paper (GitHub's "Cite this repository" gives the same reference, from
[CITATION.cff](CITATION.cff)):

```bibtex
@misc{quizon2026engagement,
  author = {Quizon, J. R. I.},
  title  = {What Drives Engagement on a College Facebook Page? A Pre-registered Analysis of
            1,850 Posts from STI College Legazpi},
  year   = {2026},
  publisher = {Zenodo},
  doi    = {10.5281/zenodo.24713849},
  url    = {https://doi.org/10.5281/zenodo.24713849}
}
```

## License

The code is released under the [MIT License](LICENSE) and the dataset under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
