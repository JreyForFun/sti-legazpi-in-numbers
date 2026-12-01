# Codebook: post categories (RQ3)

**Status:** fixed on 2026-12-01, before any post was labeled. This file is not changed after that
date; any departure from it is reported as a deviation in the [technical report](report.md).

RQ3 asks whether post categories can be classified automatically from captions, and which
categories engage most. It also tests H6 from [hypotheses.md](hypotheses.md): achievement and
event posts receive more engagement than advisories and greetings.

## Unit and rules

- **Unit:** one post.
- **Text:** the prepared, de-identified caption text (`data/processed/feature_text.csv`). The
  label is assigned from this text alone; images, engagement and the source page are not shown.
- **One label per post:** its main purpose, normally what the heading or first sentence is about.
- **Ties:** when two purposes are equally central, the first in this order applies: Achievement,
  Event, Enrollment and admissions, Advisory, Greeting and observance, Feature and engagement,
  Other.

## Categories

The examples are invented to illustrate each category; they are not taken from the data.

### Achievement

Recognizes an accomplishment: awards, placings and winners of competitions, passing a licensure or
board examination, honor and President's lists, rankings, completed certifications, records.
Applies to students, alumni, faculty and the school.

- *Example:* "Congratulations to our BSIT team for winning first place in the regional coding
  contest!"
- *Not:* a competition still in progress (Event); an alumni career story without a specific
  award (Feature and engagement).

### Event

Reports or announces a specific activity: live coverage ("happening now"), highlights and photos of
a past activity, invitations and countdowns to an upcoming activity, ceremonies (graduation,
oath-taking), orientations, seminars, competitions in progress, campus visits, outreach.

- *Example:* "Happening now: the Senior High Sports Fest opening parade at the campus grounds."
- *Not:* the results of a competition (Achievement); a call to enroll (Enrollment and admissions).

### Enrollment and admissions

Invites prospective students: enrollment periods and schedules, applications, admission
requirements, scholarships, discounts and assistance, scholarship examinations, promotion of
programs and strands to future students.

- *Example:* "Enrollment for the first semester is now open. Apply online and secure your slot!"
- *Not:* requirements or deadlines for current students (Advisory).

### Advisory

Gives practical information to current students, staff or the public: class suspensions and
resumptions, schedule changes, office hours and closures, deadlines, reminders, requirements,
safety and health notices, scam warnings, job openings.

- *Example:* "No face-to-face classes tomorrow in all levels due to the weather advisory."
- *Not:* encouragement for exams without practical information (Feature and engagement).

### Greeting and observance

Greets or commemorates: holidays, national and international days, weeks and months, religious
seasons, anniversaries.

- *Example:* "Happy Independence Day! Today we honor the heroes of our nation."
- *Not:* an event held for an observance, such as a program or contest (Event).

### Feature and engagement

Informs, entertains or engages without announcing anything: profiles and stories of students,
alumni and faculty, motivational messages, tips, trivia and facts, memes, polls, questions to
followers, trend formats.

- *Example:* "Which subject keeps you up at night? Tell us in the comments!"

### Other

Page updates without caption content, condolences, text whose purpose cannot be determined, and
shared posts whose visible text gives only a page name.

## Labeling procedure

1. **Sample.** 200 posts drawn at random (seed 20261129) from the 1,748 posts whose prepared caption
   has at least three words; the posts are read in random order.
2. **Primary coding.** One coder labels all 200 posts by this codebook.
3. **Second coding.** A second coder labels a random 60 of the 200 (seed 20261129) without seeing
   the primary labels.
4. **Agreement.** Cohen's kappa between the two coders on the 60 posts, with a 95% bootstrap
   interval (5,000 resamples), raw agreement and the confusion table.
5. **Labels used.** The primary coder's labels are used for training and analysis; disagreements
   are reported, not adjudicated.

Labels are stored as post ids and categories (`configs/category_labels.json`); no caption text is
committed.

## Classifier

- **Features:** TF-IDF of word unigrams and bigrams and of character 3- to 5-grams within words
  (sublinear term frequency; terms in at least two captions), joined.
- **Model:** logistic regression with balanced class weights; C in {0.1, 1, 10, 100}.
- **Baselines:**
  - the most common category of the training part
  - keyword rules: the first category, in the tie-break order, whose keywords occur in the
    lower-cased caption; the most common category if none match. Keywords:

| Category | Keywords |
|---|---|
| Achievement | congratulat, passer, passed, winner, champion, award, honor, lister, runner-up, gold, silver, bronze, medal, proud |
| Event | happening now, highlights, look:, in photos, live, ceremony, orientation, seminar, workshop, competition, festival, fest, celebration, visit, outreach, it's a wrap |
| Enrollment and admissions | enrol, apply, admission, scholarship, application, tuition, discount, slot |
| Advisory | advisory, announcement, suspension, no classes, walang pasok, resumption, reminder, schedule, office, deadline, notice, hiring, please be informed, scam |
| Greeting and observance | happy, merry, greetings, maligayang, holiday, christmas, new year |
| Feature and engagement | stories that inspire, meet our, did you know, trivia, pov, quiz, comment, motivation, tip |

- **Evaluation:** stratified five-fold cross-validation repeated ten times (seed 20261129) on the
  labeled posts.
  - **Primary metric:** macro-averaged F1, which weighs every category equally.
  - **Also reported:** accuracy, per-category F1 and the confusion table.
  - A category with fewer than five labeled posts is merged into Other before training.
- **Selection:** the C with the best mean macro-F1; a smaller C (stronger regularization) within
  one standard error is preferred.
- **Final model:** fitted on all labeled posts, then used to predict the category of every post
  with at least three caption words.
- **Not used:** a multilingual transformer. With 200 labels, fine-tuning tends to overfit, and the
  captions carry strong keyword signals; the model would also add a large dependency and weaken
  exact reproducibility.

## H6 analysis

- **Posts and labels:** all 1,748 posts with at least three caption words. Hand labels are used for
  the labeled posts and the final classifier's predictions elsewhere. The 102 posts with shorter
  captions cannot be categorized and are left out.
- **Model:** least squares of log(1 + total engagement) on the categories (reference: Other), with
  posting month, weekday, time block, page update and shared as controls.
- **H6 contrast:** the mean of the Achievement and Event coefficients, weighted by the numbers of
  posts in the two categories, minus the same weighted mean of the Advisory and Greeting and
  observance coefficients. Reported as exp(contrast) − 1.
- **Inference:** 95% percentile interval from 5,000 case-resampling bootstrap refits (seed
  20261129); two-sided p-value from HC3 standard errors.
- **Decision rule:** H6 is supported if the contrast is positive and p < 0.05. H6 is the only
  confirmatory test in Phase 5, so no correction applies.
- **Sensitivity analyses:**
  1. hand-labeled posts only
  2. adding the RQ1 features (media type, image band, names present, academic period)
- **Descriptive:** the share of each category (Wilson intervals) and median engagement by category
  (bootstrap intervals).
