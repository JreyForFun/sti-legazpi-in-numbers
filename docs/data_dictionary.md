# Data dictionary: released dataset

`data/release/sti_legazpi_posts_features.csv` has one row per post (1,850 posts published by the
public Facebook page of STI College Legazpi from October 2023 to November 2026), built by
`src/release.py` and checked by `src/check_release.py`. It contains derived features and
outcomes only: no caption text, no page names and no comment text. License: CC BY 4.0.

Times are Philippine time (UTC+8). Engagement counts were read on 2026-11-29. Missing values are
empty cells. Boolean columns hold `True` or `False`.

| Column | Type | Description |
|---|---|---|
| `post_id` | integer | Post number in posting order (1 = oldest); assigned by the project, not a Facebook identifier |
| `posted_at` | timestamp | Posting time, to the minute |
| `split` | `train`, `test` | Assignment for the prediction analysis: `test` = posts from 2026-07-01 |
| `year` | integer | Year of posting |
| `posting_month` | `YYYY-MM` | Month of posting |
| `weekday` | Monday to Sunday | Day of the week |
| `is_weekend` | boolean | Saturday or Sunday |
| `hour` | 0 to 23 | Hour of posting |
| `time_block` | `00-08`, `09-12`, `13-17`, `18-23` | Part of the day |
| `academic_period` | `class`, `break` | Class period or break of the college calendar, reconstructed from the page's posts (`configs/calendar_periods.json`) |
| `break_evidence` | `documented`, `approximate`, `assumed`, empty | Evidence for the break a post falls in; empty in class periods |
| `days_since_start` | number | Days since the first post (2023-10-05 09:25) |
| `age_days` | number | Days from posting to the engagement snapshot (2026-11-29 00:00) |
| `posts_previous_7_days` | integer | Posts published in the seven days before this one |
| `hours_since_previous_post` | number | Hours since the previous post; empty for the first post |
| `is_shared` | boolean | A share of another post (including the page's own earlier posts) |
| `source_type` | `not_shared`, `own`, `sti_legazpi`, `sti_network`, `other` | Kind of page a shared post came from, assigned from the source page name |
| `credited_page` | boolean | An original post credited to STI's national page in its displayed text |
| `media_type` | `none`, `photos`, `video` | Media of the post (posts with a video count as video) |
| `image_band` | `no_photos`, `1`, `2-9`, `10+` | Number of images, for photo posts |
| `image_count` | integer | Number of images (approximate, read from image accessibility labels) |
| `has_video` | boolean | The post contains a video |
| `caption_chars` | integer | Characters of the visible caption after preparation |
| `caption_words` | integer | Words of the visible caption |
| `caption_truncated` | boolean | Facebook cut the caption off at "See more" |
| `hashtags` | integer | Hashtags in the visible caption |
| `links` | integer | Links in the visible caption |
| `names_present` | boolean | The caption named a person (the name itself was masked) |
| `exclamations` | integer | Exclamation marks in the visible caption |
| `questions` | integer | Question marks in the visible caption |
| `capital_share` | 0 to 1 | Share of capital letters among letters |
| `uses_filipino` | boolean, empty | The caption uses Filipino or Bikol (two or more listed words); empty for captions under three words |
| `filipino_share` | 0 to 1, empty | Share of listed Filipino and Bikol words; empty for captions under three words |
| `page_update` | boolean | A profile, cover photo or status update without caption content |
| `content_unavailable` | boolean | The post shows content that is no longer available |
| `category` | category name, empty | Post category by `docs/codebook.md`: `Achievement`, `Event`, `Enrollment and admissions`, `Advisory`, `Greeting and observance`, `Feature and engagement`, `Other`; empty for captions under three words |
| `category_source` | `hand`, `predicted`, `none` | `hand` = labeled by hand (200 posts), `predicted` = assigned by the classifier, `none` = not categorized |
| `reactions` | integer | Reactions on 2026-11-29 |
| `comments` | integer | Comments on 2026-11-29 |
| `shares` | integer | Shares on 2026-11-29 |
| `total_engagement` | integer | Reactions + comments + shares |
| `log_engagement` | number | log(1 + total engagement), the outcome of the analyses |

## Caveats

- Engagement is a single snapshot; older posts had longer to collect engagement, and the page's
  audience changed over the period.
- Caption features describe the visible text only: Facebook cut off most captions, and emojis
  were not captured.
- Image counts are approximate; 17 posts show exactly 81 images, a labeling artifact of large
  albums.
- Categories come from one coder (hand labels) and a classifier with a cross-validated macro-F1
  of 0.54 (predictions).
- The page did not post between July 2021 and October 2023.

## Citation

Quizon, J. R. I. (2026). *STI Legazpi in Numbers: derived features of 1,850 Facebook posts of STI
College Legazpi* [Data set]. https://github.com/JreyForFun/sti-legazpi-in-numbers
