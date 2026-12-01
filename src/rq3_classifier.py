"""RQ3 category classifier (docs/codebook.md): TF-IDF of words and characters with logistic
regression, compared with a most-common-category baseline and keyword rules by repeated stratified
cross-validation on the hand-labeled posts; the selected model then predicts the category of every
post with at least three caption words.

Writes results/rq3_classifier.json, data/processed/categories.csv (post ids and labels only),
figures/rq3_confusion.png and figures/rq3_categories.png.

Usage:
    python src/rq3_classifier.py
"""

import json

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline, make_union

import categories as cat
import plot_style as ps
from data import PROCESSED, ROOT
from stats import wilson

RESULTS = ROOT / "results" / "rq3_classifier.json"
PREDICTIONS = PROCESSED / "categories.csv"
SEED = 20261129
C_GRID = [0.1, 1, 10, 100]
KEYWORDS = {
    "Achievement": ["congratulat", "passer", "passed", "winner", "champion", "award", "honor", "lister",
                    "runner-up", "gold", "silver", "bronze", "medal", "proud"],
    "Event": ["happening now", "highlights", "look:", "in photos", "live", "ceremony", "orientation", "seminar",
              "workshop", "competition", "festival", "fest", "celebration", "visit", "outreach", "it's a wrap"],
    "Enrollment and admissions": ["enrol", "apply", "admission", "scholarship", "application", "tuition",
                                  "discount", "slot"],
    "Advisory": ["advisory", "announcement", "suspension", "no classes", "walang pasok", "resumption", "reminder",
                 "schedule", "office", "deadline", "notice", "hiring", "please be informed", "scam"],
    "Greeting and observance": ["happy", "merry", "greetings", "maligayang", "holiday", "christmas", "new year"],
    "Feature and engagement": ["stories that inspire", "meet our", "did you know", "trivia", "pov", "quiz",
                               "comment", "motivation", "tip"],
}


class KeywordRules(BaseEstimator, ClassifierMixin):
    """First category, in the tie-break order, whose keywords occur; the training majority otherwise."""

    def fit(self, X, y):
        self.default_ = pd.Series(y).mode().iloc[0]
        self.classes_ = np.array(cat.CATEGORIES)
        return self

    def predict(self, X):
        out = []
        for text in X:
            lower = text.lower()
            out.append(next((c for c, words in KEYWORDS.items() if any(w in lower for w in words)), self.default_))
        return np.array(out)


def tfidf_model(C):
    features = make_union(
        TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, min_df=2),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2))
    return make_pipeline(features, LogisticRegression(C=C, class_weight="balanced", max_iter=5000))


def candidates():
    c = [("most common category", DummyClassifier(strategy="most_frequent")), ("keyword rules", KeywordRules())]
    return c + [(f"TF-IDF logistic C={C}", tfidf_model(C)) for C in C_GRID]


def labeled():
    record = json.loads(cat.LABELS.read_text(encoding="utf-8"))
    posts = cat.eligible_posts().set_index("post_id")
    text = posts.loc[record["post_ids"], "feature_text"].fillna("").to_numpy()
    return np.array(record["post_ids"]), text, np.array(record["primary"])


def cross_validate(text, y):
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    splits = list(cv.split(text, y))
    results = {}
    for name, estimator in candidates():
        folds, confusion = [], np.zeros((len(cat.CATEGORIES), len(cat.CATEGORIES)))
        for fit_idx, val_idx in splits:
            model = clone(estimator).fit(text[fit_idx], y[fit_idx])
            pred = model.predict(text[val_idx])
            folds.append({"macro_f1": f1_score(y[val_idx], pred, labels=cat.CATEGORIES, average="macro", zero_division=0),
                          "accuracy": accuracy_score(y[val_idx], pred),
                          "f1": dict(zip(cat.CATEGORIES, f1_score(y[val_idx], pred, labels=cat.CATEGORIES,
                                                                  average=None, zero_division=0)))})
            confusion += confusion_matrix(y[val_idx], pred, labels=cat.CATEGORIES)
        macro = np.array([f["macro_f1"] for f in folds])
        results[name] = {
            "macro_f1": round(float(macro.mean()), 4), "se": round(float(macro.std(ddof=1) / np.sqrt(len(macro))), 4),
            "accuracy": round(float(np.mean([f["accuracy"] for f in folds])), 4),
            "f1_by_category": {c: round(float(np.mean([f["f1"][c] for f in folds])), 4) for c in cat.CATEGORIES},
            "confusion_per_repeat": (confusion / cv.get_n_splits() * 5).round(2).tolist(),
        }
        print(f"  {name:<24} macro-F1 {results[name]['macro_f1']:.3f} (se {results[name]['se']:.3f})  "
              f"accuracy {results[name]['accuracy']:.3f}")
    return results


def select(results):
    tfidf = [n for n in results if n.startswith("TF-IDF")]
    best = max(tfidf, key=lambda n: results[n]["macro_f1"])
    limit = results[best]["macro_f1"] - results[best]["se"]
    chosen = min((n for n in tfidf if results[n]["macro_f1"] >= limit), key=lambda n: float(n.split("=")[1]))
    return best, chosen


def confusion_figure(matrix, name):
    from matplotlib.colors import LinearSegmentedColormap
    m = np.array(matrix)
    shares = m / m.sum(axis=1, keepdims=True)
    fig, ax = ps.figure(width=7.0, height=5.2)
    ramp = LinearSegmentedColormap.from_list("blue", ["#ffffff"] + ps.SEQUENTIAL)
    image = ax.imshow(shares, cmap=ramp, vmin=0, vmax=1)
    short = ["Achievement", "Event", "Enrollment", "Advisory", "Greeting", "Feature", "Other"]
    ax.set_xticks(range(len(short)))
    ax.set_xticklabels(short, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(short)))
    ax.set_yticklabels([f"{s} ({int(round(m[i].sum()))})" for i, s in enumerate(short)], fontsize=8)
    for i in range(len(short)):
        for j in range(len(short)):
            if shares[i, j] >= 0.05:
                ax.text(j, i, f"{shares[i, j]:.0%}", ha="center", va="center", fontsize=7.5,
                        color="#ffffff" if shares[i, j] > 0.55 else ps.INK)
    ax.set_xlabel("Predicted category")
    ax.set_ylabel("Hand label (posts)")
    ax.grid(False)
    ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    bar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02, format=lambda v, _: f"{v:.0%}")
    bar.outline.set_visible(False)
    bar.ax.tick_params(color=ps.AXIS, labelcolor=ps.INK_SECONDARY, length=2)
    ps.title(ax, "How the classifier sorts the hand-labeled posts",
             f"Share of each hand-labeled category assigned to each prediction; cross-validated, {name}")
    ps.note(fig, "Each row sums to 100%; the diagonal is correct. Out-of-fold predictions, averaged over 10 repeats.")
    return ps.save(fig, "rq3_confusion")


def shares_figure(shares):
    fig, ax = ps.figure(height=3.4)
    names = list(shares)
    for i, name in enumerate(names):
        pos = len(names) - i
        s = shares[name]
        ax.barh(pos, s["share"] * 100, height=0.55, color=ps.SERIES[0])
        ax.plot([s["share_95ci"][0] * 100, s["share_95ci"][1] * 100], [pos, pos], color=ps.INK_SECONDARY, linewidth=1)
        ax.annotate(f"{s['share']:.0%} ({s['posts']:,})", (s["share_95ci"][1] * 100, pos), xytext=(6, 0),
                    textcoords="offset points", va="center", color=ps.INK, fontsize=8)
    ax.set_yticks([len(names) - i for i in range(len(names))])
    ax.set_yticklabels(names, fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x")
    ax.set_xlabel("Share of posts (%)")
    total = sum(s["posts"] for s in shares.values())
    ps.title(ax, "What the page posts about", f"{total:,} posts with at least three caption words; 95% Wilson intervals")
    ps.note(fig, "Hand labels for the 200 labeled posts, classifier predictions for the rest; shares of predicted "
                 "labels inherit the classifier's errors.")
    return ps.save(fig, "rq3_categories")


def main():
    ps.apply()
    ids, text, y = labeled()
    print(f"Labeled posts {len(y)}; repeated stratified 5-fold cross-validation, 10 repeats")
    results = cross_validate(text, y)
    best, chosen = select(results)
    final = tfidf_model(float(chosen.split("=")[1])).fit(text, y)
    posts = cat.eligible_posts()
    predicted = final.predict(posts["feature_text"].fillna("").to_numpy())
    hand = dict(zip(ids.tolist(), y.tolist()))
    table = pd.DataFrame({"post_id": posts["post_id"], "predicted": predicted,
                          "hand_label": posts["post_id"].map(hand)})
    table["category"] = table["hand_label"].fillna(table["predicted"])
    table.to_csv(PREDICTIONS, index=False, encoding="utf-8")
    counts = table["category"].value_counts()
    shares = {}
    for c in cat.CATEGORIES:
        n = int(counts.get(c, 0))
        low, high = wilson(n, len(table))
        shares[c] = {"posts": n, "share": round(n / len(table), 4), "share_95ci": [round(low, 4), round(high, 4)]}
    figures = [confusion_figure(results[chosen]["confusion_per_repeat"], chosen), shares_figure(shares)]
    RESULTS.write_text(json.dumps({
        "description": "RQ3 category classifier (docs/codebook.md); written by src/rq3_classifier.py.",
        "labeled_posts": int(len(y)), "cross_validation": "stratified 5-fold, 10 repeats, seed 20261129",
        "selection": {"best_mean": best, "selected": chosen,
                      "rule": "best mean macro-F1; smaller C within one standard error preferred"},
        "models": results,
        "predicted_posts": int(len(table)),
        "agreement_of_predictions_with_hand_labels_on_labeled_posts":
            round(float((table.dropna(subset=["hand_label"])["predicted"]
                         == table.dropna(subset=["hand_label"])["hand_label"]).mean()), 4),
        "category_shares": shares,
    }, indent=1) + "\n", encoding="utf-8")
    print(f"Best mean {best}; selected {chosen}")
    print("Per-category F1 (selected):", results[chosen]["f1_by_category"])
    print("Shares:", {c: (s["posts"], s["share"]) for c, s in shares.items()})
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()}, {PREDICTIONS.relative_to(ROOT).as_posix()}, "
          + ", ".join(f.relative_to(ROOT).as_posix() for f in figures))


if __name__ == "__main__":
    main()
