# RQ1 hypotheses and analysis plan

**Status:** fixed on 2026-11-30, before the exploratory analysis (Phase 2). This file is not
changed after that date; any later departure from it is reported as a deviation in the
[technical report](report.md).

RQ1 asks which post features are associated with higher engagement. The hypotheses below were
written before any engagement comparison by post feature was made. Already known at that point:
the overall distribution of total engagement (median 31, strongly right-skewed), the decline of
median engagement between the training and test periods (36 and 18), the engagement of the
newest posts (freshness check) and the number of posts of each type. Because the decline over
time was already seen, the time trend is described and controlled for but is not a hypothesis.

## Confirmatory hypotheses

| | Hypothesis | Comparison | Expected direction |
|---|---|---|---|
| H1 | Original posts receive more engagement than shared posts | not shared vs shared (re-shares of the page's own posts count as shared) | higher |
| H2 | Posts with photos receive more engagement than posts without photos or video | photos, no video vs neither | higher |
| H3 | Among photo posts, large albums receive more engagement than single photos | 10 or more photos vs 1 photo | higher |
| H4 | Posts that name individuals receive more engagement than posts that do not | `[NAME]` in the cleaned caption vs none | higher |
| H5 | Posts published during class periods receive more engagement than posts published during breaks | class period vs break | higher |

Rationale. Original posts show the local community, while most shared posts come from STI's
national pages and other organizations (H1). Photos, and above all event albums in which
students find and tag themselves and their friends, invite reactions and shares (H2, H3).
Achievement and profile posts that name a student or teacher are passed on by family and friends
(H4). Students follow the page more closely while classes are in session (H5).

H5 depends on the academic calendar. If the calendar cannot be obtained and the periods have to
be inferred from the page's own posts, H5 becomes exploratory.

A sixth hypothesis concerns RQ3 and is tested in Phase 5, once posts are categorized:
**H6.** Achievement and event posts receive more engagement than advisories and greetings.

## Analysis

**Outcome.** log(1 + total engagement) for every post in the data (1,850 posts; exploration and
association analyses use all posts).

**Model.** One multiple linear regression containing all confirmatory predictors at once:
shared (H1); media type with three levels, neither, photos, video (H2); album size among photo
posts with three levels, 1, 2–9, 10 or more photos (H3; photo counts are approximate); names
present (H4); class period or break (H5). Controls: posting month as a categorical variable,
day of week, time of day in four blocks (00–08, 09–12, 13–17, 18–23), and an indicator for page
updates (profile and cover photo changes).

Post age and posting date cannot be separated, since age is the snapshot date minus the posting
date. The posting month therefore controls for both the time trend and the time a post has had
to collect engagement; within a month, ages differ by at most 31 days.

**Effect sizes and uncertainty.** Each coefficient is reported as a percentage difference in
(1 + engagement), exp(b) − 1, with a 95% confidence interval from a case-resampling bootstrap
(5,000 resamples, seed 20261129). p-values use heteroskedasticity-robust (HC3) standard errors.

**Decision rule.** A hypothesis is supported if its effect is in the expected direction and its
two-sided p-value is below 0.05 after Holm correction across H1–H5 (H6 is corrected separately
in Phase 5). Unadjusted group medians with bootstrap intervals are reported alongside, as a
description.

**Sensitivity analyses.**

1. Excluding posts under 7 days old.
2. The classification view: top 25% of engagement or not, by logistic regression with the same
   predictors.
3. A smooth time trend (spline of the posting date) in place of posting-month categories.
4. Original posts only, for H2–H4, since the media and captions of shared posts come from other
   pages.

## Exploratory questions

Reported with confidence intervals and labeled as exploratory, without a decision rule:

- Do videos receive more or less engagement than photo posts?
- Which days of the week and times of day are associated with higher engagement?
- How did engagement change over the period, beyond the decline already seen?
- Do caption features (length of the visible caption, hashtags, emojis, language mix) matter?
  These are built in Phase 3.

## Interpretation

The data are observational, so the hypotheses concern associations, not effects of the page's
choices. For example, the page may post large albums for its biggest events, which would draw
engagement whatever the format. Names can only be detected in the visible part of the caption,
which Facebook cut off in 1,711 of 1,850 posts, so H4 compares posts whose visible caption names
someone with the rest.
