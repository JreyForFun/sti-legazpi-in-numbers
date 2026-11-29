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
after Phase 1:

1. **Removal of non-caption text.** Each caption is cut at Facebook's "See more" mark ("…"), and
   at markers that start a link preview, a video player, a reel audio credit or an unavailable
   notice. Four captions without such a marker that still continued into a comment were cut by
   hand (`configs/caption_cuts.json`); captions of posts with no comments cannot contain comment
   text, so only the 51 untruncated captions of posts with comments needed this review.
2. **Normalization.** Styled Unicode letters are converted to plain letters (NFKC), and
   obfuscation characters inserted by Facebook are removed.
3. **Name masking.** Personal names are replaced by `[NAME]`, using (a) a title followed by a
   capitalized name ("Sir", "Ms.", "Engr.", "Ginoo"...), with the title kept, and (b) runs of name
   words from a reviewed list. Candidate words are capitalized words that never appear in lower
   case in the captions; every candidate was reviewed by hand as a name or a non-name. The run
   stops if any candidate is unreviewed. The same masking is applied to source page names.
4. **Raw captions are dropped** from the processed table.

The word lists contain personal names and are kept private (`data/private/`, not in the
repository), as are the raw and processed data.

## Evaluation

A manual review of 100 randomly sampled cleaned captions (`src/review_sample.py`,
`configs/deid_review.json`) found:

| Outcome | Captions | Share (95% Wilson interval) |
|---|---:|---|
| A personal name remained | 1 | 1.0% (0.2–5.4%) |
| A non-name was masked | 4 | 4.0% (1.6–9.8%) |

The remaining name and three of the four over-masks were corrected in the word lists after the
review; the rates describe the method before these corrections. The masking errs towards
over-masking: a masked place or campus name costs little for the analysis, whereas a missed name
is a privacy risk. Masking cannot be guaranteed complete, which is why no caption text is
released.

## Data availability

The raw data, the cleaned captions and the private word lists are not published. The released
data (Phase 6) will contain only derived, non-textual features per post (timing, post type,
media, engagement counts and model-derived categories), with no caption text and no page names
of individuals. Results are reported in aggregate; captions are not quoted with names.
