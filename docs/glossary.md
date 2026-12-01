# Glossary

Terms used in the code, documents and paper, in alphabetical order.

**Academic period.** Whether a post was published during a class period or a break of the college
calendar, as inferred from the page's own posts (`configs/calendar_periods.json`); each break has
an evidence grade (documented, approximate, assumed).

**Album.** A post with two or more images (media file layout "album").

**Balanced accuracy.** The average of the share of high-engagement posts predicted as high and the share of other posts predicted as other; 0.5 is guessing.

**Bootstrap interval.** An interval for a statistic such as a median, found by resampling the posts
with replacement many times (5,000 here) and taking the middle 95% of the recomputed statistic. It
needs no assumption about the shape of the distribution.

**Codebook.** The written definitions of the post categories, with examples and a tie-break rule, fixed before any post was labeled ([codebook.md](codebook.md)).

**Cohen's kappa.** Agreement between two coders beyond what chance would produce; planned for the category labels but not measured, because the second coding was not carried out.

**Confirmatory and exploratory.** A confirmatory result tests a hypothesis fixed before the data
were examined ([hypotheses.md](hypotheses.md)), with a decision rule. An exploratory result is a
pattern found while looking at the data; it is reported with its uncertainty but not treated as a
test.

**Confounding.** When a third factor is related to both a post feature and engagement, so that
the feature appears to matter when the third factor is responsible; for example, large albums and
large events.

**Confusion matrix.** A table of true categories against predicted ones; the diagonal holds the correct predictions.

**Cross-validation, expanding window.** Model evaluation on the training posts in which each fold
trains on all posts up to a point in time and validates on the posts that follow, so a model is
never validated on posts older than those it was trained on.

**Cut-off mark.** The ellipsis ("…") where Facebook cuts a long caption ("See more"). Text after it
in the raw data is not caption text and is removed.

**De-identification.** Removal or masking of information about private individuals: here,
cutting captions to the caption text and replacing personal names by `[NAME]`.

**Engagement (total engagement).** Reactions + comments + shares of a post, as read on 29
November 2026.

**Freshness check.** A comparison of the newest posts' engagement with that of posts aged 14 to
60 days, to see whether the newest posts were still collecting engagement at the snapshot.

**Gradient boosting.** A model that adds many small decision trees, each correcting the errors of the trees before it.

**HC3 standard errors.** Standard errors that remain valid when the spread of the errors differs between posts; undefined when a post is fitted exactly (leverage 1).

**Holm correction.** A way to test several hypotheses together while keeping the chance of any
false positive at 5%: p-values are compared, smallest first, with stepwise stricter thresholds.

**Interquartile range (middle half).** The range from the 25th to the 75th percentile; half of the
posts fall inside it.

**Keyword rules.** A baseline classifier that assigns the first category whose listed words occur in the caption; the lists are fixed in the codebook.

**Leakage.** When a model uses information that would not be available at prediction time, such as later posts or the outcome itself, and so looks better than it is.

**log(1 + engagement).** The logarithm of engagement plus one. It turns ratios into differences
(10 to 100 is the same step as 100 to 1,000), tames the few very large values and keeps posts
with zero engagement. It is the modeling target.

**Logistic regression.** A regression for a yes-or-no outcome, here whether a post reaches the top quarter of engagement; effects are odds ratios.

**Macro-F1.** The F1 score (the balance of precision and recall) computed for each category and
averaged with equal weight, so small categories count as much as large ones.

**Manifest.** A file recording a raw data file's SHA-256 fingerprint, size and shape; the loaders
refuse a file that does not match.

**Mean absolute error (MAE).** The average size of a prediction's error. On the log(1 + engagement)
scale, an MAE of 0.9 means predictions are off by a factor of about 2.5 on average.

**Median.** The middle value: half of the posts have more engagement and half less. Unlike the
mean, it is not pulled up by a few very large values.

**Multiple comparisons.** When many groups are compared, some differ by chance alone; the more
comparisons, the more chance findings.

**Odds ratio.** How many times higher the odds of an outcome are in one group than in another; 1 means no difference.

**One-standard-error rule.** Choosing the simplest model whose cross-validated score lies within one standard error of the best, because small differences are often chance.

**Original and shared post.** An original post is published by the page itself; a shared post is
the page's share of another post, including re-shares of its own earlier posts.

**Over-masking.** Masking a word that is not a personal name. Preferred to under-masking, since a
missed name is a privacy risk.

**Permutation importance.** How much a model's test error grows when one feature's values are
shuffled across posts, breaking its link with the outcome.

**Pre-registration.** Writing down hypotheses and the analysis plan before examining the data,
here in [hypotheses.md](hypotheses.md), committed on 2026-11-30.

**Random forest.** A model that averages many decision trees, each fitted to a resampled set of posts and features.

**ROC AUC.** The probability that a model ranks a randomly chosen high-engagement post above a
randomly chosen other post; 0.5 is guessing and 1 is perfect.

**R².** The share of the variation in the outcome that a model explains; 0 means no better than the average.

**Sensitivity analysis.** The main analysis repeated with one choice changed, to see whether a result depends on that choice.

**SHA-256.** A fingerprint of a file's exact contents; any change to the file changes it.

**Snapshot.** The single date on which engagement counts were read (29 November 2026). Older posts
had longer to collect engagement, and the page's audience changed over the period.

**Spline.** A smooth curve made of joined polynomial pieces, used here to model the time trend without month categories.

**Test set.** The newest posts (from 1 July 2026), held out and used once, for the final
evaluation of the prediction model (RQ2).

**TF-IDF.** A text representation that weighs each word by how often it occurs in a caption and how rare it is across captions.

**Time block.** One of four parts of the day used as a model control: 00–08, 09–12, 13–17 and
18–23 (Philippine time).

**Truncated caption.** A caption cut off by Facebook at the cut-off mark; 1,711 of 1,850.

**Wilson interval.** An interval for a proportion that behaves well for small samples and for
proportions near 0 or 1, such as 0 of 100.
