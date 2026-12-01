# How to read the figures

Each figure is written by `src/explore.py`; the numbers behind it are in
`results/exploration_summary.json`. All figures describe all 1,850 posts (October 2023 to November
2026). Engagement is total engagement (reactions + comments + shares) as of 29 November 2026.
Engagement axes use the log(1 + engagement) scale, labeled in plain counts, so that 0 can be shown
and equal distances mean equal ratios. Intervals are 95% bootstrap intervals (5,000 resamples,
seed 20261129), rounded to whole numbers. The figures are descriptive: the RQ1 hypotheses are
tested separately with a model that controls for time and other features.

## LinkedIn carousel

`figures/carousel/card_01.png` to `card_10.png` (and `carousel.pdf`) summarize the study in ten
cards drawn by `src/carousel.py`; the content of each card is listed in the
[technical report](report.md), under LinkedIn carousel. Read each card from top to bottom: the headline states
the finding, the subtitle gives the numbers, the chart shows them, and the yellow line is the
takeaway. Yellow marks the group or effect the card is about; blue-grey marks the comparison.
Medians describe the posts without adjustment; percentages "other things equal" are regression
effects that hold posting month, media and the other features fixed. On cards 6 and 7 a dot is an
effect and its line the 95% interval; a line that crosses "no difference" could be chance.

## Paper figures

The paper (`paper/main.pdf`) uses print-size versions of the figures below, drawn from the results
files by `src/plot_paper.py` (`paper/figures/`): `time.pdf` combines `posts_per_month.png` and
`engagement_over_time.png`; `groups.pdf` combines `original_vs_shared.png` and `media_type.png`;
`rq1_effects.pdf`, `rq2_test.pdf` and `categories.pdf` correspond to `rq1_effects.png`,
`rq2_test.png` and `rq3_h6.png`. They carry no titles; the captions are in the paper.

## Post categories

### `rq3_confusion.png`: How the classifier sorts the hand-labeled posts

**Shows.** For each hand-labeled category (rows), the share of its posts that the selected
classifier assigns to each category (columns), from cross-validated predictions.

**How to read it.** Each row sums to 100%; the diagonal is the share predicted correctly. The
number of labeled posts is shown with each row label.

**Key result.** Enrollment (82%), Event (73%) and Advisory (69%) are recognized well; Achievement
(51%), Greeting (43%), Feature (43%) and Other (20%) less so. Achievements are often predicted as
features.

**Caveat.** 200 labels from one coder; small categories (11 to 21 posts) give unstable shares.

### `rq3_categories.png`: What the page posts about

**Shows.** The share of each category among the 1,748 posts with at least three caption words,
with 95% Wilson intervals.

**How to read it.** Hand labels for the 200 labeled posts and classifier predictions for the rest.

**Key result.** Events are the largest category (39%), followed by features (19%) and enrollment
(16%); greetings are the smallest (4%).

**Caveat.** Shares from predicted labels inherit the classifier's errors (macro-F1 0.54).

### `rq3_h6.png`: Engagement by post category

**Shows.** The distribution of total engagement for each category, with the H6 groups colored:
achievement and event (blue), advisory and greeting (orange).

**How to read it.** Boxes cover the middle half of posts, whiskers the 5th to 95th percentile; the
label gives the median and its interval. The subtitle gives the adjusted H6 effect.

**Key result.** H6 is not supported (adjusted −5%, −19% to +11%). Advisories have among the
highest medians (52), enrollment posts the lowest (22).

**Caveat.** Hand labels for 200 posts and classifier predictions for the rest. "Other" mixes
condolences, partnerships and unclear posts.

## Models

### `rq1_effects.png`: Post features and engagement: the pre-registered test

**Shows.** The five effects of the confirmatory regression (H1–H4) and the exploratory H5, each
with its 95% bootstrap interval.

**How to read it.** Each effect is the difference in (1 + total engagement) between the two groups
with all other features of the model held constant (posting month, weekday, time of day, page
updates and the other hypotheses' features). The axis is logarithmic, so +100% (twice as much)
and −50% (half as much) are equally far from 0%. Blue rows are confirmatory and carry the verdict
of the pre-specified rule; the gray row is exploratory.

**Key result.** Original posts +330% over shared posts; photo posts +308% over posts without an
image or video; albums of 10 or more images +33% over single images; posts naming a person +32%.
All four confirmatory hypotheses are supported. No difference between class periods and breaks
(+4%, −13% to +23%).

**Caveat.** Associations, not effects of the page's choices. The H2 comparison group is small (91
posts) and mostly content that is no longer available (Q17).

### `rq1_sensitivity.png`: The confirmatory effects across sensitivity analyses

**Shows.** H1–H4 in the main analysis (blue) and in five sensitivity analyses (gray), one panel per
hypothesis.

**How to read it.** Each row changes one thing from the main analysis, named by its label. Rows are
the same in every panel; H1 has no estimate among original posts. The axis is logarithmic, as in
`rq1_effects.png`.

**Key result.** H1, H3 and H4 barely move. H2 stays well above 0% but falls to +123% without posts
whose content is no longer available, and rises among original posts only.

**Caveat.** The logistic analysis (top quarter of engagement) is not shown; there, H3 is not
supported.

### `rq2_cv.png`: Prediction on training posts: cross-validation

**Shows.** For each baseline and model (best grid setting), the mean cross-validated score on the
training posts with one standard error: mean absolute error of log engagement (left) and ROC AUC
for high engagement (right).

**How to read it.** Lower error and higher AUC are better; AUC 0.5 is guessing. Blue marks the
model chosen by the protocol's rule, which prefers a simpler model within one standard error of
the best. Light gray marks baselines. The test posts are not used.

**Key result.** For regression the original-or-shared baseline is selected (MAE 0.889; best model
0.859); for classification, logistic regression (AUC 0.687; best 0.701).

**Caveat.** Standard errors are large because each fold covers a different period.

### `rq2_test.png`: Prediction on the test posts

**Shows.** Test mean absolute error (left) and ROC AUC (right) of the baselines, the models
selected by the protocol (blue) and the declared addition (orange), with 95% bootstrap intervals.

**How to read it.** The test posts (July to November 2026) were used once, after the models were
chosen on the training posts. Lower error and higher AUC are better; AUC 0.5 is guessing.

**Key result.** The selected original-or-shared baseline reaches MAE 0.897; the random forest
0.831. For classification, the selected logistic regression (AUC 0.688) matches the
original-or-shared rate (0.697); the random forest reaches 0.793.

**Caveat.** All models overestimate engagement in the test period, which was lower than the
training period.

### `rq2_importance.png`: What the random forest relies on

**Shows.** The increase in test error when one feature at a time is shuffled, for the ten most
important features of the random forest regression.

**How to read it.** A longer bar means the model leans more on that feature; the line is one
standard deviation over 30 shuffles.

**Key result.** Source type dominates (+0.42 MAE); media type follows far behind (+0.036); every
other feature adds less than 0.01.

**Caveat.** Importance describes what the model uses to predict, not what causes engagement.
Correlated features share importance.

## Exploration

### `posts_per_month.png`: Posts per month

**Shows.** The number of posts in each calendar month, split into original posts (blue) and
shares of other posts (orange).

**How to read it.** Bar height is the month's total; the orange part is the shared posts. November
2026 covers posts to the 27th.

**Key result.** 9 to 99 posts a month (median 45), most in July 2025. Volume grew over the period,
and the share of shared posts rose from 20% in 2024 to 30% in 2026.

**Caveat.** The first collection missed posts in six months; this figure uses the complete
re-collection (Revision 1 in the [report](report.md)).

### `engagement_over_time.png`: Engagement per post by month

**Shows.** For the posts of each month, the median engagement (line) and the middle half of posts,
from the 25th to the 75th percentile (band). The vertical line marks the start of the test period
for the prediction model (1 July 2026).

**How to read it.** Each point summarizes one month's posts, placed in the middle of the month.
A wider band means more spread between posts of the same month.

**Key result.** Median engagement per post fell from 45 in 2024 (95% CI 38–50) to 36 in 2025
(31–39) and 20 in 2026 (18–23).

**Caveat.** Months have 9 to 99 posts, so single months are noisy. The decline is not explained
by post age (posts collect most of their engagement within a week), but its causes cannot be
separated here: more posts per month, more shared posts, and changes in Facebook or the audience.

### `engagement_distribution.png`: Engagement is strongly skewed

**Shows.** A histogram of total engagement per post, with the median and the mean marked.

**How to read it.** Bins have equal widths on the log(1 + engagement) scale; zero has its own bin.

**Key result.** Median 31, mean 82, maximum 9,645. The top 10% of posts collect 56% of all
engagement. Reactions are 80% of engagement, shares 18% and comments 2%.

**Caveat.** The mean is pulled up by a few posts; medians are reported throughout, and models use
log(1 + engagement).

### `original_vs_shared.png`: Original and shared posts

**Shows.** The distribution of engagement for original and shared posts.

**How to read it.** The box covers the middle half of posts, the thick line is the median and the
whiskers reach from the 5th to the 95th percentile. The label gives the median and its interval.

**Key result.** Original posts: median 48 (44–51), 1,369 posts. Shared posts: median 9 (8–10),
481 posts.

**Caveat.** Not adjusted for time: shared posts became more common in later years, when
engagement was lower overall. Engagement on a shared post counts reactions to the share only, not
to the original post. Tested as H1 in the regression model.

### `media_type.png`: Media type

**Shows.** Engagement by media type (top) and, for photo posts, by number of images (bottom).

**How to read it.** Boxes as in the previous figure. Media come from the separately collected
media file; posts with a video count as video, including 5 that also have images.

**Key result.** No image or video: median 7 (5–9), 91 posts. Photos: 34 (32–38), 1,557 posts.
Video: 27 (21–33), 202 posts. Photo posts with 1 image: 30 (27–34); 2–9 images: 35 (29–43); 10 or
more: 49 (42–55).

**Caveat.** Of the 91 posts without an image or video, 58 show content that is no longer available
(28 of them page status updates), so their original media cannot be seen; their low engagement
says little about the effect of images. Large albums often cover large events. Image counts are
approximate (17 posts show exactly 81 images, a labeling artifact). Tested as H2 and H3 in the regression model.

### `posting_times.png`: When the page posts and when posts engage

**Shows.** Two grids of weekday (rows) by hour of posting (columns, Philippine time): the number of
posts (top) and their median engagement (bottom).

**How to read it.** Darker blue means more posts (top) or higher median engagement (bottom; log
color scale spanning the lowest to the highest cell median). White cells have no posts; gray
cells have fewer than five posts and no engagement color.

**Key result.** The page posts in office hours, mostly on weekdays from 8:00 to 11:00 and 13:00 to
16:00. Median engagement varies little by weekday (28.5 to 35 from Monday to Saturday; Sunday
49.5, 95% CI 29–78, 62 posts) or by time block (29 to 36), and the intervals overlap.

**Caveat.** 79 cells have five or more posts, and a cell's median rests on few posts, so some
cells look strong by chance. What the page posts also depends on when it posts. Posting time is
exploratory.
