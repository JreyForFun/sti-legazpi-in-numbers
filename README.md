# STI Legazpi in Numbers

What drives engagement on a college Facebook page? This project studies 1,469 public posts
published by the Facebook page of STI College Legazpi between October 2023 and November 2026. It
examines which post features are associated with higher engagement, how well engagement can be
predicted from information available at posting time, and whether post categories can be
classified automatically from captions.

**Status:** in progress (Phase 1: setup and data checks).

## Research questions

1. Which post features (original or shared, content type, media, posting time, academic-calendar
   period) are associated with higher engagement?
2. How well can a machine-learning model predict a post's engagement level from features
   available at posting time?
3. Can post categories (events, achievements, enrollment, advisories, greetings) be classified
   automatically from captions, and which categories engage most?

## Data and privacy

The raw post data include captions, which may contain names of private individuals. Raw data are
not stored in this repository. Captions are de-identified by a script before analysis, and only
de-identified data or derived features will be released.

## Folders

| Folder | Contents |
|---|---|
| `data/raw/` | Collected posts (not stored in Git) |
| `data/processed/` | Cleaned, de-identified data produced by scripts (not stored in Git) |
| `configs/` | Settings, seeds and checksums |
| `src/` | Analysis and figure code |
| `notebooks/` | Walkthroughs |
| `figures/` | Charts |
| `docs/` | Technical report, design decisions, figure guide, glossary |
| `results/` | Final model results |
| `paper/` | Paper source and PDF |
