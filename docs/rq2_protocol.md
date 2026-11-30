# RQ2 prediction protocol

**Status:** fixed on 2026-12-01, before any prediction model was fitted. This file is not changed
after that date; any departure from it is reported as a deviation in the
[technical report](report.md).

RQ2 asks how well a post's engagement can be predicted from information available when the post
is published. The newest posts are held out by time and used once, at the end.

## Data

- **Training posts:** the 1,516 posts before 2026-07-01; **test posts:** the 334 posts from
  2026-07-01 (`configs/split.json`). No post is excluded as too recent.
- **Model choice uses the training posts only**, through the five-fold expanding-window time
  series cross-validation in `configs/split.json`: posts in posting order, each fold trained on all
  earlier posts and validated on the next block.
- **The test posts are used once**, after the model is chosen. The test script refuses a second
  run.

## Outcomes

- **Regression (primary):** log(1 + total engagement).
- **Classification:** high engagement, meaning total engagement above the 75th percentile of the
  *training* posts. The threshold is computed on the training posts only, within each
  cross-validation fold from that fold's training part.

## Features

All features from `data/processed/features.csv` that are known when a post is published:

| Group | Features |
|---|---|
| Time | weekday, weekend, hour, time block, academic period, days since the first post |
| Posting rhythm | posts in the previous 7 days, hours since the previous post |
| Sharing | shared, source type, credited page |
| Media | media type, image band, log(1 + image count), video |
| Caption | characters, words, truncated, hashtags, links, names present, exclamation marks, question marks, share of capital letters, uses Filipino or Bikol, share of Filipino and Bikol words |
| Flags | page update |

Not used:

- **Posting month and year:** test months do not occur in training; days since the first post
  carries the trend.
- **Post age:** the same information as days since the first post.
- **Content unavailable:** an attachment removed later is not known at posting time.
- **Break evidence:** describes the calendar reconstruction, not the post.

**Encoding:**

- Categorical features are one-hot encoded; missing language values (captions under three words)
  form their own category, with share 0 and a missing indicator.
- The first post's missing hours since the previous post is set to the training median.
- For the linear models, numeric features are standardized on the training part of each fold.

## Baselines

| | Prediction |
|---|---|
| B1 | Median of the training posts |
| B2 | Median of the training posts on the same weekday |
| B3 | Median of the training posts of the same kind (original or shared) |
| B4 | Linear trend: least squares on days since the first post |

For classification: B1 predicts the training base rate for every post, and B2 to B4 use the
training share of high-engagement posts by weekday, by kind, and from a logistic regression on
days since the first post.

## Models and tuning grids

| | Model | Grid |
|---|---|---|
| M1 | Ridge regression / logistic regression | alpha (ridge) in {0.1, 1, 10, 100}; C (logistic) in {0.01, 0.1, 1, 10} |
| M2 | Random forest (500 trees) | maximum depth in {None, 8, 16}; minimum samples per leaf in {1, 5, 20} |
| M3 | Gradient boosting (scikit-learn HistGradientBoosting) | learning rate in {0.03, 0.1}; maximum depth in {3, 6}; iterations in {200, 500}; minimum samples per leaf 20 |
| M4 | Linear trend plus gradient boosting on the trend's residuals (regression only) | the M3 grid for the boosting part |

M4 is included because tree models cannot predict outside the range of the training targets, and
engagement is lower in the test period than in any training period. All random procedures use
seed 20261129.

## Selection rule

- **Regression:** the model and setting with the lowest mean cross-validated mean absolute error
  (MAE) on the log scale.
- **Classification:** the highest mean cross-validated area under the ROC curve (ROC AUC).
- **Ties:** a simpler model within one standard error of the best (across folds) is preferred, in
  the order B < M1 < M4 < M3 < M2.
- **Reported alongside, not used for selection:**
  - regression: root mean squared error, R² and Spearman correlation
  - classification: balanced accuracy at the training threshold

## Test evaluation

1. The selected regression and classification models are refitted on all training posts and
   evaluated once on the test posts, together with the four baselines.
2. Each test metric gets a 95% bootstrap interval (5,000 resamples of test posts).
3. Pre-specified sensitivity analysis: the same metrics without test posts under 7 days old at the
   snapshot.
4. Interpretation: permutation importance on the test posts (increase in MAE when a feature is
   shuffled; 30 repeats).
