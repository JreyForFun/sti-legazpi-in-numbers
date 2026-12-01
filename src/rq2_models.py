"""RQ2 model selection on the training posts only (docs/rq2_protocol.md).

Baselines and models are compared with the five-fold expanding-window time series
cross-validation of configs/split.json; the test posts are removed before anything else and are
not used here. Preprocessing and the high-engagement threshold are fitted on the training part of
each fold. The selected models follow the protocol's rule (best mean score; a simpler model within
one standard error is preferred).

Usage:
    python src/rq2_models.py            # cross-validation, results and figure
    python src/rq2_models.py --figure   # redraw the figure from the saved results
"""

import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.base import BaseEstimator, RegressorMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor,
                              RandomForestClassifier, RandomForestRegressor)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import balanced_accuracy_score, mean_absolute_error, mean_squared_error, r2_score, roc_auc_score
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

import features
import plot_style as ps
from data import ROOT

RESULTS = ROOT / "results" / "rq2_cv.json"
SPLIT = ROOT / "configs" / "split.json"
SEED = 20261129
HIGH_QUANTILE = 0.75
CATEGORICAL = ["weekday", "time_block", "academic_period", "source_type", "media_type", "image_band", "language"]
BINARY = ["is_weekend", "is_shared", "credited_page", "has_video", "caption_truncated", "names_present", "page_update"]
NUMERIC = ["hour", "days_since_start", "posts_previous_7_days", "hours_since_previous_post", "log_image_count",
           "caption_chars", "caption_words", "hashtags", "links", "exclamations", "questions", "capital_share",
           "filipino_share"]
SIMPLICITY = {"B": 0, "M1": 1, "M4": 2, "M3": 3, "M2": 4}


def load_training():
    """Training posts in posting order, with the model inputs prepared; test posts are dropped."""
    table = pd.read_csv(features.OUTPUT, parse_dates=["posted_at"], dtype={"uses_filipino": "boolean"})
    test_ids = set(json.loads(SPLIT.read_text(encoding="utf-8"))["test_ids"])
    train = table[~table["post_id"].isin(test_ids)].sort_values("posted_at").reset_index(drop=True)
    return prepare(train)


def prepare(table):
    out = table.copy()
    out["language"] = out["uses_filipino"].astype("object").map({True: "filipino", False: "english"}).fillna("too_short")
    out["filipino_share"] = out["filipino_share"].fillna(0.0)
    out["log_image_count"] = np.log1p(out["image_count"])
    for column in BINARY:
        out[column] = out[column].astype(float)
    return out


def preprocessor(scale):
    numeric = [SimpleImputer(strategy="median")] + ([StandardScaler()] if scale else [])
    return ColumnTransformer([
        ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ("binary", "passthrough", BINARY),
        ("numeric", make_pipeline(*numeric), NUMERIC),
    ])


class GroupMedian(BaseEstimator, RegressorMixin):
    """Baseline: the training median (or share, for 0/1 targets) of each group; overall if no group."""

    def __init__(self, column=None):
        self.column = column

    def fit(self, X, y):
        y = pd.Series(np.asarray(y, dtype=float), index=X.index)
        self.overall_ = float(y.median()) if set(np.unique(y)) - {0.0, 1.0} else float(y.mean())
        binary = not (set(np.unique(y)) - {0.0, 1.0})
        self.groups_ = {} if self.column is None else (
            y.groupby(X[self.column]).mean() if binary else y.groupby(X[self.column]).median()).to_dict()
        return self

    def predict(self, X):
        if self.column is None:
            return np.full(len(X), self.overall_)
        return X[self.column].map(self.groups_).fillna(self.overall_).to_numpy(dtype=float)


class TrendPlusBoosting(BaseEstimator, RegressorMixin):
    """M4: least-squares trend on days since the first post, plus gradient boosting on its residuals."""

    def __init__(self, learning_rate=0.1, max_depth=3, max_iter=200):
        self.learning_rate, self.max_depth, self.max_iter = learning_rate, max_depth, max_iter

    def fit(self, X, y):
        days = X[["days_since_start"]].to_numpy(dtype=float)
        self.trend_ = LinearRegression().fit(days, y)
        self.boost_ = make_pipeline(preprocessor(scale=False), HistGradientBoostingRegressor(
            learning_rate=self.learning_rate, max_depth=self.max_depth, max_iter=self.max_iter,
            min_samples_leaf=20, random_state=SEED))
        self.boost_.fit(X, y - self.trend_.predict(days))
        return self

    def predict(self, X):
        return self.trend_.predict(X[["days_since_start"]].to_numpy(dtype=float)) + self.boost_.predict(X)


def trend_only(estimator):
    """A pipeline that uses only days since the first post."""
    select = FunctionTransformer(lambda X: X[["days_since_start"]].to_numpy(dtype=float))
    return make_pipeline(select, estimator)


def regression_candidates():
    c = [("B", "B1 training median", GroupMedian()),
         ("B", "B2 weekday median", GroupMedian("weekday")),
         ("B", "B3 original or shared median", GroupMedian("is_shared")),
         ("B", "B4 linear trend", trend_only(LinearRegression()))]
    c += [("M1", f"M1 ridge alpha={a}", make_pipeline(preprocessor(True), Ridge(alpha=a))) for a in (0.1, 1, 10, 100)]
    c += [("M2", f"M2 random forest depth={d} leaf={leaf}",
           make_pipeline(preprocessor(False), RandomForestRegressor(n_estimators=500, max_depth=d, min_samples_leaf=leaf,
                                                                    n_jobs=-1, random_state=SEED)))
          for d in (None, 8, 16) for leaf in (1, 5, 20)]
    grid = [(lr, d, it) for lr in (0.03, 0.1) for d in (3, 6) for it in (200, 500)]
    c += [("M3", f"M3 boosting lr={lr} depth={d} iter={it}",
           make_pipeline(preprocessor(False), HistGradientBoostingRegressor(learning_rate=lr, max_depth=d, max_iter=it,
                                                                            min_samples_leaf=20, random_state=SEED)))
          for lr, d, it in grid]
    c += [("M4", f"M4 trend + boosting lr={lr} depth={d} iter={it}", TrendPlusBoosting(lr, d, it)) for lr, d, it in grid]
    return c


def classification_candidates():
    c = [("B", "B1 training base rate", GroupMedian()),
         ("B", "B2 weekday rate", GroupMedian("weekday")),
         ("B", "B3 original or shared rate", GroupMedian("is_shared")),
         ("B", "B4 logistic trend", trend_only(LogisticRegression(max_iter=2000)))]
    c += [("M1", f"M1 logistic C={C}", make_pipeline(preprocessor(True), LogisticRegression(C=C, max_iter=5000)))
          for C in (0.01, 0.1, 1, 10)]
    c += [("M2", f"M2 random forest depth={d} leaf={leaf}",
           make_pipeline(preprocessor(False), RandomForestClassifier(n_estimators=500, max_depth=d, min_samples_leaf=leaf,
                                                                     n_jobs=-1, random_state=SEED)))
          for d in (None, 8, 16) for leaf in (1, 5, 20)]
    c += [("M3", f"M3 boosting lr={lr} depth={d} iter={it}",
           make_pipeline(preprocessor(False), HistGradientBoostingClassifier(learning_rate=lr, max_depth=d, max_iter=it,
                                                                             min_samples_leaf=20, random_state=SEED)))
          for lr in (0.03, 0.1) for d in (3, 6) for it in (200, 500)]
    return c


def probabilities(model, X):
    return model.predict_proba(X)[:, 1] if hasattr(model, "predict_proba") else model.predict(X)


def cross_validate(train, folds):
    """Fold scores of every regression and classification candidate."""
    regression, classification = {}, {}
    for family, name, estimator in regression_candidates():
        scores = []
        for fit_idx, val_idx in folds:
            fit_part, val_part = train.iloc[fit_idx], train.iloc[val_idx]
            model = clone(estimator).fit(fit_part, fit_part["log_engagement"])
            pred, true = model.predict(val_part), val_part["log_engagement"].to_numpy()
            scores.append({"mae": mean_absolute_error(true, pred), "rmse": mean_squared_error(true, pred) ** 0.5,
                           "r2": r2_score(true, pred),
                           # undefined (None) for a constant prediction, such as the training median
                           "spearman": float(spearmanr(true, pred).statistic) if np.ptp(pred) > 1e-9 else None})
        regression[name] = {"family": family, "folds": scores}
        print(f"  {name:<44} MAE {np.mean([s['mae'] for s in scores]):.4f}")
    for family, name, estimator in classification_candidates():
        scores = []
        for fit_idx, val_idx in folds:
            fit_part, val_part = train.iloc[fit_idx], train.iloc[val_idx]
            threshold = fit_part["total_engagement"].quantile(HIGH_QUANTILE)
            y_fit = (fit_part["total_engagement"] > threshold).astype(int)
            y_val = (val_part["total_engagement"] > threshold).astype(int)
            model = clone(estimator).fit(fit_part, y_fit)
            prob = probabilities(model, val_part)
            auc = roc_auc_score(y_val, prob) if y_val.nunique() == 2 else float("nan")
            scores.append({"auc": auc, "balanced_accuracy": balanced_accuracy_score(y_val, prob >= y_fit.mean()),
                           "threshold": float(threshold), "validation_high_share": float(y_val.mean())})
        classification[name] = {"family": family, "folds": scores}
        print(f"  {name:<44} AUC {np.nanmean([s['auc'] for s in scores]):.4f}")
    return regression, classification


def summarize(results, metric, lower_is_better):
    for r in results.values():
        values = np.array([s[metric] for s in r["folds"]], dtype=float)
        r["mean"] = {}
        for k in r["folds"][0]:
            if k in ("threshold", "validation_high_share"):
                continue
            defined = [s[k] for s in r["folds"] if s[k] is not None]
            r["mean"][k] = round(float(np.nanmean(defined)), 4) if defined else None
        r["se"] = round(float(np.nanstd(values, ddof=1) / np.sqrt(np.sum(~np.isnan(values)))), 4)
    sign = 1 if lower_is_better else -1
    best = min(results, key=lambda n: sign * results[n]["mean"][metric])
    limit = results[best]["mean"][metric] + sign * results[best]["se"]
    eligible = [n for n in results if sign * results[n]["mean"][metric] <= sign * limit]
    chosen = min(eligible, key=lambda n: (SIMPLICITY[results[n]["family"]], sign * results[n]["mean"][metric]))
    return best, chosen


def cv_figure(regression, classification, chosen_reg, chosen_cls):
    fig, (left, right) = ps.figure(height=3.6, ncols=2, gridspec_kw={"wspace": 0.55})
    for ax, results, metric, chosen, label in [(left, regression, "mae", chosen_reg, "Mean absolute error, log scale (lower is better)"),
                                               (right, classification, "auc", chosen_cls, "ROC AUC (higher is better)")]:
        best = {}
        for name, r in results.items():
            key = name.split(" ")[0] if r["family"] != "B" else name
            if key not in best:
                best[key] = (name, r)
                continue
            current = best[key][1]["mean"][metric]
            if (r["mean"][metric] < current) if metric == "mae" else (r["mean"][metric] > current):
                best[key] = (name, r)
        rows = list(best.values())
        for i, (name, r) in enumerate(rows):
            pos = len(rows) - i
            color = ps.SERIES[0] if name == chosen else (ps.INK_SECONDARY if r["family"] != "B" else ps.AXIS)
            m, se = r["mean"][metric], r["se"]
            ax.plot([m - se, m + se], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
            ax.plot(m, pos, "o", color=color, markersize=6, markeredgecolor=ps.SURFACE, markeredgewidth=1.2)
        ax.set_yticks([len(rows) - i for i in range(len(rows))])
        names = {"M1": "M1 ridge" if metric == "mae" else "M1 logistic", "M2": "M2 random forest",
                 "M3": "M3 boosting", "M4": "M4 trend + boosting"}
        ax.set_yticklabels([n if r["family"] == "B" else names[r["family"]] for n, r in rows], fontsize=7.5)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x")
        ax.set_xlabel(label, fontsize=8)
    ps.title(left, "Prediction on training posts: cross-validation",
             "Mean over five time-ordered folds, with one standard error; blue: selected by the protocol's rule")
    ps.note(fig, "Each model shows its best grid setting. Baselines in light gray. Test posts are not used.")
    return ps.save(fig, "rq2_cv")


def main():
    ps.apply()
    if "--figure" in sys.argv:  # redraw the figure from the saved results
        saved = json.loads(RESULTS.read_text(encoding="utf-8"))
        figure = cv_figure(saved["regression"], saved["classification"],
                           saved["selected"]["regression"]["name"], saved["selected"]["classification"]["name"])
        print(f"Saved {figure.relative_to(ROOT).as_posix()}")
        return
    train = load_training()
    config = json.loads(SPLIT.read_text(encoding="utf-8"))["cross_validation"]
    folds = list(TimeSeriesSplit(n_splits=config["splits"]).split(train))
    print(f"Training posts {len(train):,}; folds: " + ", ".join(f"{len(a)}->{len(b)}" for a, b in folds))
    regression, classification = cross_validate(train, folds)
    best_reg, chosen_reg = summarize(regression, "mae", lower_is_better=True)
    best_cls, chosen_cls = summarize(classification, "auc", lower_is_better=False)
    RESULTS.write_text(json.dumps({
        "description": "RQ2 cross-validation on the training posts (docs/rq2_protocol.md); written by src/rq2_models.py.",
        "training_posts": len(train),
        "folds": [{"fit": len(a), "validate": len(b)} for a, b in folds],
        "balanced_accuracy_rule": "a post is predicted high when its predicted probability is at least the "
                                  "training share of high posts (fixed before computing; not used for selection)",
        "selected": {"regression": {"name": chosen_reg, "best_mean": best_reg},
                     "classification": {"name": chosen_cls, "best_mean": best_cls}},
        "regression": regression,
        "classification": classification,
    }, indent=1) + "\n", encoding="utf-8")
    figure = cv_figure(regression, classification, chosen_reg, chosen_cls)
    print(f"Regression: best mean {best_reg}; selected {chosen_reg} "
          f"(MAE {regression[chosen_reg]['mean']['mae']} +/- {regression[chosen_reg]['se']})")
    print(f"Classification: best mean {best_cls}; selected {chosen_cls} "
          f"(AUC {classification[chosen_cls]['mean']['auc']} +/- {classification[chosen_cls]['se']})")
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()} and {figure.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
