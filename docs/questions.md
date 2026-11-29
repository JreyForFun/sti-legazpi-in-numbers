# Design decisions and open questions

The questions behind each design choice, with the answer and the supporting evidence. Open
questions name the phase expected to answer them. The full record is in the
[technical report](report.md).

Status: **Answered**, **Partly answered**, or **Open (phase)**.

## Data

**Q1. Is the raw file complete and internally consistent?** *Answered.*
Yes, for every rule that can be checked from the file itself: unique ids, dates in range,
engagement sums, weekdays and value types all pass.
Evidence: `src/check_raw.py`.

**Q2. How is it ensured that every analysis uses the same raw file?** *Answered.*
Its SHA-256 is stored in `configs/raw_manifest.json`, and the loader refuses any file that does
not match. The manifest is written once and is not overwritten without `--force`.
Evidence: `src/data.py`, `src/check_raw.py` (changed-file test).

**Q3. Which data are explored, and which are held out?** *Answered.*
Exploration and the association analyses (RQ1, category engagement in RQ3) use all posts. For
the prediction task (RQ2), the newest posts are held out by a time cutoff and used once for the
final evaluation; model choices are made on the earlier posts only. Because exploration covers
all posts, the paper states this explicitly.

**Q4. In which time zone are the posting times?** *Answered.*
Philippine time (UTC+8): the collecting browser was set to Philippine time, and Facebook displays
times in the browser's time zone.

**Q5. Are the 28 shared posts without a source page re-shares of the page's own posts?**
*Open (Phase 1, cleaning).*
They list only STI College Legazpi and have original times weeks to months earlier.

**Q6. Are photo counts reliable enough to use as a feature?** *Partly answered.*
Approximate by design; 16 unrelated posts show exactly 81 photos, a likely artifact. A coarse
version (none, few, many) may be more robust than the raw count. To be decided in Phase 3.

**Q7. Do the newest posts have complete engagement?** *Partly answered.*
Under the rule fixed in advance, yes: posts aged 0–6 and 7–13 days have medians at 93% and 120%
of posts aged 14–60 days, so none is excluded. With 19 and 11 posts, the comparison cannot rule
out a modest shortfall; a sensitivity analysis without posts under 7 days is planned (Phase 4).
Evidence: `src/split.py`, `configs/split.json`.

**Q12. Is the test period comparable to the training period?** *Partly answered.*
Not in engagement level: the median is 19 in the test period and 37 in training. The test set
therefore measures prediction under a shift, and time trends must be modeled (Phases 2–4).

## Privacy

**Q8. Does the caption field contain text other than the caption?** *Answered.*
Yes. After Facebook's "See more" mark, the extraction captured page labels, link previews, video
player times, caption repeats and comments with their authors' names. All text after the mark is
removed, plus four manual cuts. Evidence: [ethics.md](ethics.md), `src/check_deidentify.py`.

**Q9. Why cut by structure instead of detecting comments?** *Answered.*
A name or comment detector misses some cases, especially in mixed English and Filipino text.
Cutting at the mark removes every comment regardless of its wording. Only posts with comments
can contain comment text, which limited the manual review to 51 untruncated captions.

**Q10. How complete is the name masking?** *Answered.*
In 100 random cleaned captions, 1 still contained a name (1.0%, 95% CI 0.2–5.4%) and 4 had a
non-name masked (4.0%, 1.6–9.8%), before the corrections made after the review. Because masking
cannot be guaranteed complete, no caption text is released.
Evidence: `src/review_sample.py --summary`, `configs/deid_review.json`.

**Q11. Does masking affect the text analysis (RQ3)?** *Open (Phase 5).*
Masked names become the token `[NAME]`, which itself marks posts that name individuals (for
example achievements). The effect on classification is to be checked in Phase 5.
