# Ethics, privacy and data use

## Permission and terms

STI College Legazpi gave permission to use the posts of its public Facebook page for this
analysis, to name the institution, and to publish the results. The posts were collected by
automated extraction in a web browser. Meta's Terms of Service restrict automated collection of
data from its platforms; this is acknowledged as a limitation, and the collected data are used
only for this non-commercial research analysis and are not redistributed.

## Personal information in the data

The page's posts are official communications of the institution, but their rendered text can
contain personal information:

- names of students, faculty, alumni and other individuals mentioned in captions (for example in
  achievement announcements);
- comments by members of the public, with their authors' names, which the extraction captured
  after the caption when Facebook truncated it;
- names of personal pages (for example individual creators) from which posts were shared.

Engagement counts are aggregates and contain no information about individual users.

## De-identification

`src/deidentify.py` produces `data/processed/posts_clean.csv`, the only table used for analysis
after cleaning:

1. **Removal of non-caption text.** Each caption is cut at Facebook's cut-off mark ("…"), and
   at markers that start a link preview, a video player, a reel audio credit or an unavailable
   notice. Four captions without such a marker that still continued into a comment were cut by
   hand (`configs/caption_cuts.json`, tied to each post's posting time); captions of posts with
   no comments cannot contain comment text, so only the 70 captions of posts with comments that
   do not continue after a mark needed this reading.
2. **Normalization.** Styled Unicode letters are converted to plain letters (NFKC), and
   obfuscation characters inserted by Facebook are removed.
3. **Name masking.** Personal names are replaced by `[NAME]`, using (a) a title followed by a
   capitalized name ("Sir", "Ms.", "Engr.", "Ginoo"...), with the title kept, and (b) runs of name
   words from a reviewed list. Candidate words are capitalized or upper-case words that never
   appear in lower case in the captions; every candidate (1,424 distinct words) was reviewed by
   hand as a name or a non-name. The run stops if any candidate is unreviewed. The same masking
   is applied to source page names. Living public figures are masked like private individuals;
   historical figures and the names of organizations, places and business pages are kept.
4. **Raw captions are dropped** from the processed table.

The word lists contain personal names and are kept private (`data/private/`, not in the
repository), as are the raw and processed data.

## Evaluation

A manual review of 100 randomly sampled cleaned captions (`src/review_sample.py`,
`configs/deid_review.json`) found:

| Outcome | Captions | Share (95% Wilson interval) |
|---|---:|---|
| A personal name remained | 0 | 0.0% (0.0–3.7%) |
| A non-name was masked | 0 | 0.0% (0.0–3.7%) |

Only 7 of the 100 captions contained a masked name, so the review mainly shows that captions
without names stay clean. Partial masks were checked separately by listing every capitalized
word next to a mask across all captions; the remaining cases are kept titles ("Sir [NAME]"),
public figures, initials at the cut-off, and over-masks of saints and schools named after
people.

An earlier review, on the first collection, found 1 remaining name and 4 masked non-names in
100 captions. It did not detect that single upper-case words were never name candidates, which
left some surnames unmasked; this was found and fixed when the data were re-collected (see the
[technical report](report.md), Revision 1). The masking errs towards over-masking: a masked place
or campus name costs little for the analysis, whereas a missed name is a privacy risk. Masking
cannot be guaranteed complete, which is why no caption text is released.

## Data availability

The raw data, the cleaned captions and the private word lists are not published. The released
dataset, `data/release/sti_legazpi_posts_features.csv` (CC BY 4.0; columns in
[data_dictionary.md](data_dictionary.md)), contains only derived, non-textual features per post
(timing, post type, media, caption measurements, engagement counts and post categories), with no
caption text, no comment text and no page names. `src/check_release.py` verifies that it holds no
free text, and the privacy scan of `src/check_explore.py` covers it. Results are reported in
aggregate; no caption is quoted.
