# Design decisions and open questions

The questions behind each design choice, with the answer and the supporting evidence. Open
questions name the part of the analysis expected to answer them. The full record is in the
[technical report](report.md).

Status: **Answered**, **Partly answered**, or **Open (part of the analysis)**.

## Data

**Q1. Is the raw file internally consistent?** *Answered.*
Yes, for every rule that can be checked from the file itself: unique ids, dates in range,
engagement sums, weekdays and value types all pass. Completeness is a separate question (Q13).
Evidence: `src/check_raw.py`.

**Q2. How is it ensured that every analysis uses the same raw file?** *Answered.*
Its SHA-256 is stored in `configs/raw_manifest.json`, and the loader refuses any file that does
not match. The manifest is not overwritten without `--force` and a stated reason; replaced
versions stay on record in the manifest.
Evidence: `src/data.py`, `src/make_manifest.py`, `src/check_raw.py` (changed-file test).

**Q3. Which data are explored, and which are held out?** *Answered.*
Exploration and the association analyses (RQ1, category engagement in RQ3) use all posts. For
the prediction task (RQ2), the newest posts are held out by a time cutoff and used once for the
final evaluation; model choices are made on the earlier posts only. Because exploration covers
all posts, the paper states this explicitly.

**Q16. Which RQ1 results count as confirmatory?** *Answered.*
The hypotheses fixed before exploration ([hypotheses.md](hypotheses.md)), tested in one
regression with Holm correction. Because the academic calendars could not be obtained, H5
(class periods) is exploratory under the pre-specified rule, so the confirmatory set is H1–H4.
Everything else, including the time trend (already seen before the hypotheses were written),
video, days and times, is exploratory.

**Q4. In which time zone are the posting times?** *Answered.*
Philippine time (UTC+8): the collecting browser was set to Philippine time, and Facebook displays
times in the browser's time zone.

**Q5. Are the shared posts without a source page re-shares of the page's own posts?**
*Answered.*
Yes: the 62 such posts list only STI College Legazpi, their originals are 24 days older on
median, and 59 of the 62 originals are posts in the data (within two minutes). In the first
collection, 13 of 28 originals were missing, which revealed incomplete months (Q13).

**Q6. Are photo counts reliable enough to use as a feature?** *Answered (after Revision 2).*
The post file's count is not: it records single images as 0 photos (all 17 cover-photo updates
have a count of 0, and no post has a count of 1), so it detects albums only. The media were
re-collected in a separate file that records single images (871), albums (691) and posts
without an image (288); it replaces the post file's count. Image counts remain approximate, and
17 unrelated posts show exactly 81 images, a labeling artifact; the album bands used for H3 (1,
2–9, 10 or more) are not affected by it. Found during the exploration, before any engagement comparison by
media type. Evidence: `src/check_raw.py` (media checks), [report.md](report.md) (Revision 2).

**Q7. Do the newest posts have complete engagement?** *Answered (models).*
Close enough not to matter: without posts under 7 days old, the RQ1 effects and the RQ2 test
results are nearly unchanged. Originally:
Under the rule fixed in advance, yes: posts aged 0–6 and 7–13 days have medians at 100% and 120%
of posts aged 14–60 days, so none is excluded. With 19 and 11 posts, the comparison cannot rule
out a modest shortfall; a sensitivity analysis without posts under 7 days is planned with the models.
Evidence: `src/split.py`, `configs/split.json`.

**Q12. Is the test period comparable to the training period?** *Answered (models).*
No. Engagement was lower from July 2026: 11.1% of test posts exceed the training threshold for
high engagement (25% of training posts), and every model overestimated the test period (mean
errors +0.12 to +0.70 on the log scale). Originally:
Not in engagement level: the median is 18 in the test period and 36 in training. The test set
therefore measures prediction under a shift, and time trends must be modeled.

**Q13. Is the collection complete?** *Answered (after Revision 1).*
The first collection was not: in six months the first collected post fell late in the month
(105 posts), and 13 of 28 re-shared own posts were missing. The collection tool ended a month
when it read an older date, including the original dates shown inside shared posts. After the
tool was corrected and the page re-collected (1,850 posts, 381 added), every month starts on day
1 to 6 and 59 of 62 re-shared originals are in the data; the three missing originals (13–14
September 2025) may have been deleted. Evidence: `src/check_raw.py` (completeness notes),
[report.md](report.md) (Revision 1).

**Q14. What text clean-up is still needed for features?** *Answered (features).*
Done for captions: 24 repeated caption copies, 13 closing page credits and 1 page-suggestion
block removed, 4 letter-spaced headings collapsed, 39 links replaced by `[LINK]`
(`src/text_features.py`, `src/check_text.py`). The remaining items are handled as features:
repeated captions removed, re-shares of the page's own posts as a source type,
image counts from the media file (Q6). Emojis cannot be measured: Facebook renders them as images, and only 37 raw captions
contain emoji characters, so they are not a feature. Originally listed:
Letter-spaced headings ("A D V I S O R Y", 4 captions), links (38 captions, to replace by a
token), captions repeated within the text of shared posts, re-shares of own posts (62), the
photo-count artifact (Q6), and one caption with leftover interface text from a page suggestion
("· Follow"). Caption length is limited by Facebook's cut-off in 1,711 captions, so a length
feature measures the visible caption only.

**Q15. Does the collection tool's "…" mean that Facebook truncated the caption?** *Answered.*
Yes. Captions ending in a bare "…" match truncated captions in length and in how often they end
mid-word, and differ from captions without a mark, so every caption with a mark counts as
truncated (1,711). The first collection dropped the mark from 454 of these captions.
Evidence: [report.md](report.md) (De-identification).

**Q17. Does unavailable content distort the media comparison (H2)?** *Answered (models).*
Partly. Without the 60 posts whose content is no longer available, the H2 effect falls from +308%
to +123% (+40% to +251%); H2 remains supported. Originally:
Of the 91 posts without an image or video, 58 show content that is no longer available (28 of
them page status updates), so their original media are unknown. H2 compares photo posts with
this group. A sensitivity analysis excluding posts with unavailable content will be reported
with the models as an addition to the pre-specified analyses.

**Q18. How is H2 tested when the model also contains image band?** *Answered.*
Image band is nested in media type, so the photos coefficient alone compares single-image posts
with posts without media. H2 is tested as the average photo effect, weighting the bands by their
share of photo posts, which matches the wording of the hypothesis. Decided before any model was
fitted; see [report.md](report.md) (Coding of the RQ1 model).

**Q19. Which RQ2 result should the paper lead with?** *Answered.*
Both, in order. The pre-specified rule selected the original-or-shared baseline (regression) and
logistic regression (classification), because no model beat them by more than one standard error
in cross-validation. The random forests, declared as an addition before the test, did better on
the test posts (MAE 0.831 against 0.897; AUC 0.793 against 0.688), with intervals for the
differences that exclude zero. The paper reports the selected models as the protocol's answer and
the declared comparison as evidence that the extra flexibility helps on new posts.
Evidence: `results/rq2_test.json`, [report.md](report.md).

**Q20. Why no transformer for the category classifier?** *Answered.*
With about 200 labels, fine-tuning a transformer tends to overfit; institutional captions carry
strong keyword signals that TF-IDF captures; multilingual models barely cover Bikol; and the model
would add a large dependency and weaken the exact reproducibility of the other results. A small
sentence-embedding model would have been a fair middle option and is named as further work.
Decided before labeling; see [codebook.md](codebook.md).

**Q21. Was agreement between coders measured?** *Answered.*
No. The planned blind second coding of 60 posts was not carried out, so all 200 category labels
come from one coder and Cohen's kappa is not available. This is a deviation from the codebook and a
limitation of RQ3: the categories reflect one reading of the definitions.
Evidence: `configs/category_labels.json`, [report.md](report.md).

## Privacy

**Q8. Does the caption field contain text other than the caption?** *Answered.*
Yes. After Facebook's cut-off mark ("…"), the extraction captured page labels, link previews,
video player times, caption repeats and comments with their authors' names. All text after the
mark is removed, plus four manual cuts. Evidence: [ethics.md](ethics.md),
`src/check_deidentify.py`.

**Q9. Why cut by structure instead of detecting comments?** *Answered.*
A name or comment detector misses some cases, especially in mixed English and Filipino text.
Cutting at the mark removes every comment regardless of its wording. Only posts with comments
can contain comment text, which limited the manual reading to the 70 captions of posts with
comments that do not continue after a mark.

**Q10. How complete is the name masking?** *Answered.*
In 100 random cleaned captions of the current data, none still contained a name and none had a
non-name masked (0 of 100 each; 95% CI 0.0–3.7%). Only 7 of the 100 contained a masked name, so
the sample mainly shows that captions without names stay clean; a scan of every capitalized word
next to a mask, across all captions, covers partial masks. The first review (1 name and 4
over-masks in 100, first collection) missed a gap in the candidate search that Revision 1 fixed.
Because masking cannot be guaranteed complete, no caption text is released.
Evidence: `src/review_sample.py --summary`, `configs/deid_review.json`.

**Q11. Does masking affect the text analysis (RQ3)?** *Answered (post categories).*
Little. A name mask appears in 14 of the 200 labeled posts (7%) and in 125 of the 1,748
categorized posts, mostly events (60), features (31) and achievements (26), never in advisories or
enrollment posts. The classifier sees the mask as one more word, which marks that someone is named
without revealing who. The overlap between names and categories is examined in the H6 sensitivity
analysis that adds names present to the model (−11%). Originally:
Masked names become the token `[NAME]`, which itself marks posts that name individuals (for
example achievements). The effect on classification is to be checked with the post categories.
