"""The single test evaluation of RQ2 (docs/rq2_protocol.md and the addition declared in
docs/report.md before the test posts were used).

Models are refitted on all training posts and evaluated once on the test posts: the four
baselines, the selected models (original-or-shared baseline for regression, logistic regression
for classification) and the best cross-validated random forests (declared addition). Each metric
gets a 95% bootstrap interval over test posts; the pre-specified sensitivity analysis drops test
posts under 7 days old; permutation importance is computed on the test posts. The results file is
written once; a second run is refused unless --force is given.

Usage:
    python src/rq2_test.py
"""

import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.metrics import balanced_accuracy_score, mean_absolute_error, mean_squared_error, r2_score, roc_auc_score

import features
import plot_style as ps
import rq2_models as rm
from data import ROOT

RESULTS = ROOT / "results" / "rq2_test.json"
SEED = 20261129
BOOTSTRAP = 5000
REPEATS = 30
REGRESSION = {"selected": "B3 original or shared median", "addition": "M2 random forest depth=8 leaf=5"}
CLASSIFICATION = {"selected": "M1 logistic C=10", "addition": "M2 random forest depth=None leaf=1"}
REG_BASELINES = ["B1 training median", "B2 weekday median", "B3 original or shared median", "B4 linear trend"]
CLS_BASELINES = ["B1 training base rate", "B2 weekday rate", "B3 original or shared rate", "B4 logistic trend"]


def load_split():
    table = pd.read_csv(features.OUTPUT, parse_dates=["posted_at"], dtype={"uses_filipino": "boolean"})
    split = json.loads(rm.SPLIT.read_text(encoding="utf-8"))
    test_ids = set(split["test_ids"])
    data = rm.prepare(table.sort_values("posted_at").reset_index(drop=True))
    train, test = data[~data["post_id"].isin(test_ids)], data[data["post_id"].isin(test_ids)]
    if len(test) != len(test_ids) or test["posted_at"].min() < pd.Timestamp(split["test_start"]):
        raise ValueError("the test posts do not match configs/split.json")
    return train.reset_index(drop=True), test.reset_index(drop=True)


def regression_metrics(true, pred):
    return {"mae": mean_absolute_error(true, pred), "rmse": mean_squared_error(true, pred) ** 0.5,
            "r2": r2_score(true, pred), "mean_error": float(np.mean(pred - true)),
            # undefined (None) for a constant prediction, such as the training median
            "spearman": float(spearmanr(true, pred).statistic) if np.ptp(pred) > 1e-9 else None}


def classification_metrics(true, prob, cut):
    return {"auc": roc_auc_score(true, prob), "balanced_accuracy": balanced_accuracy_score(true, prob >= cut)}


def rounded(metrics):
    """Metrics rounded to 4 decimals; undefined values (None) are kept."""
    def r(v):
        return None if v is None else [round(float(x), 4) for x in v] if isinstance(v, list) else round(float(v), 4)
    return {k: r(v) for k, v in metrics.items()}


def bootstrap(metric_fn, arrays, rng):
    """95% percentile intervals of each metric over resampled test posts."""
    n = len(arrays[0])
    draws = []
    for _ in range(BOOTSTRAP):
        idx = rng.integers(0, n, n)
        sample = [a[idx] for a in arrays]
        if len(np.unique(sample[0])) < 2:
            continue
        draws.append(metric_fn(*sample))
    out = {}
    for k in draws[0]:
        values = [d[k] for d in draws]
        out[k] = None if any(v is None for v in values) else [float(np.percentile(values, 2.5)),
                                                             float(np.percentile(values, 97.5))]
    return out


def evaluate(train, test, rng):
    reg_models = {name: est for _, name, est in rm.regression_candidates()}
    cls_models = {name: est for _, name, est in rm.classification_candidates()}
    y_train, y_test = train["log_engagement"].to_numpy(), test["log_engagement"].to_numpy()
    threshold = train["total_engagement"].quantile(rm.HIGH_QUANTILE)
    c_train = (train["total_engagement"] > threshold).astype(int).to_numpy()
    c_test = (test["total_engagement"] > threshold).astype(int).to_numpy()
    cut = float(c_train.mean())
    young = test["age_days"].to_numpy() >= 7
    out = {"regression": {}, "classification": {}, "fitted": {}}

    for name in dict.fromkeys(REG_BASELINES + [REGRESSION["addition"]]):
        model = clone(reg_models[name]).fit(train, y_train)
        pred = model.predict(test)
        out["fitted"][name] = (model, pred)
        out["regression"][name] = {
            "test": rounded(regression_metrics(y_test, pred)),
            "test_95ci": rounded(bootstrap(regression_metrics, [y_test, pred], rng)),
            "without_under_7_days": rounded(regression_metrics(y_test[young], pred[young])),
        }
    for name in dict.fromkeys(CLS_BASELINES + [CLASSIFICATION["selected"], CLASSIFICATION["addition"]]):
        model = clone(cls_models[name]).fit(train, c_train)
        prob = rm.probabilities(model, test)
        out["fitted"][name] = (model, prob)
        metric = lambda t, p: classification_metrics(t, p, cut)  # noqa: E731
        out["classification"][name] = {
            "test": {k: round(float(v), 4) for k, v in metric(c_test, prob).items()},
            "test_95ci": {k: [round(x, 4) for x in v] for k, v in bootstrap(metric, [c_test, prob], rng).items()},
            "without_under_7_days": {k: round(float(v), 4) for k, v in metric(c_test[young], prob[young]).items()},
        }

    # declared addition: difference between the best cross-validated model and the selected model
    sel, add = out["fitted"][REGRESSION["selected"]][1], out["fitted"][REGRESSION["addition"]][1]
    diff = lambda t, a, s: {"mae_difference": mean_absolute_error(t, a) - mean_absolute_error(t, s)}  # noqa: E731
    out["regression_difference"] = {"definition": "MAE(random forest) - MAE(selected baseline); negative favors the forest",
                                    "value": round(float(diff(y_test, add, sel)["mae_difference"]), 4),
                                    "95ci": [round(x, 4) for x in bootstrap(diff, [y_test, add, sel], rng)["mae_difference"]]}
    sel, add = out["fitted"][CLASSIFICATION["selected"]][1], out["fitted"][CLASSIFICATION["addition"]][1]
    adiff = lambda t, a, s: {"auc_difference": roc_auc_score(t, a) - roc_auc_score(t, s)}  # noqa: E731
    out["classification_difference"] = {"definition": "AUC(random forest) - AUC(selected logistic); positive favors the forest",
                                        "value": round(float(adiff(c_test, add, sel)["auc_difference"]), 4),
                                        "95ci": [round(x, 4) for x in bootstrap(adiff, [c_test, add, sel], rng)["auc_difference"]]}
    out["setup"] = {"training_posts": len(train), "test_posts": len(test), "test_under_7_days": int((~young).sum()),
                    "high_threshold": float(threshold), "test_high_share": round(float(c_test.mean()), 4),
                    "balanced_accuracy_cut": round(cut, 4)}
    out["data"] = (y_test, c_test)
    return out


def importance(out, test):
    """Permutation importance on the test posts: random forest regression (MAE) and logistic (AUC)."""
    y_test, c_test = out["data"]
    columns = rm.CATEGORICAL + rm.BINARY + rm.NUMERIC
    X = test[columns]
    result = {}
    for name, target, scoring in [(REGRESSION["addition"], y_test, "neg_mean_absolute_error"),
                                  (CLASSIFICATION["selected"], c_test, "roc_auc")]:
        model = out["fitted"][name][0]
        perm = permutation_importance(model, X, target, scoring=scoring, n_repeats=REPEATS, random_state=SEED, n_jobs=1)
        order = np.argsort(-perm.importances_mean)
        result[name] = {"scoring": "increase in MAE" if scoring.startswith("neg") else "decrease in ROC AUC",
                        "features": {columns[i]: {"mean": round(float(perm.importances_mean[i]), 4),
                                                  "sd": round(float(perm.importances_std[i]), 4)} for i in order}}
    return result


def test_figure(out):
    fig, (left, right) = ps.figure(height=3.4, ncols=2, gridspec_kw={"wspace": 0.6})
    for ax, block, metric, chosen, extra, label in [
            (left, out["regression"], "mae", REGRESSION["selected"], REGRESSION["addition"], "Mean absolute error, log scale (lower is better)"),
            (right, out["classification"], "auc", CLASSIFICATION["selected"], CLASSIFICATION["addition"], "ROC AUC (higher is better)")]:
        names = list(block)
        for i, name in enumerate(names):
            pos = len(names) - i
            r = block[name]
            low, high = r["test_95ci"][metric]
            color = ps.SERIES[0] if name == chosen else (ps.SERIES[1] if name == extra else ps.AXIS)
            ax.plot([low, high], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
            ax.plot(r["test"][metric], pos, "o", color=color, markersize=6, markeredgecolor=ps.SURFACE, markeredgewidth=1.2)
        tidy = {"M2 random forest depth=8 leaf=5": "Random forest (addition)", "M2 random forest depth=None leaf=1": "Random forest (addition)",
                "M1 logistic C=10": "Logistic regression (selected)"}
        ax.set_yticks([len(names) - i for i in range(len(names))])
        ax.set_yticklabels([tidy.get(n, n[3:] + (" (selected)" if n == chosen else "")) for n in names], fontsize=7.5)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x")
        ax.set_xlabel(label, fontsize=8)
    ps.title(left, "Prediction on the test posts (July to November 2026)",
             "334 posts, used once; 95% bootstrap intervals. Blue: selected by the protocol; orange: declared addition")
    ps.note(fig, "All models were fitted on the 1,516 training posts. The trend baseline extrapolates the training trend.")
    return ps.save(fig, "rq2_test")


def importance_figure(imp):
    name = REGRESSION["addition"]
    feats = imp[name]["features"]
    top = list(feats.items())[:10]
    fig, ax = ps.figure(height=3.4)
    for i, (f, v) in enumerate(top):
        pos = len(top) - i
        ax.barh(pos, v["mean"], height=0.55, color=ps.SERIES[0])
        ax.plot([v["mean"] - v["sd"], v["mean"] + v["sd"]], [pos, pos], color=ps.INK_SECONDARY, linewidth=1)
    ax.set_yticks([len(top) - i for i in range(len(top))])
    ax.set_yticklabels([f.replace("_", " ") for f, _ in top], fontsize=8)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x")
    ax.axvline(0, color=ps.AXIS, linewidth=0.8)
    ax.set_xlabel("Increase in test MAE when the feature is shuffled (log scale units)")
    ps.title(ax, "What the random forest relies on", "Permutation importance on the test posts, ten largest; line: one SD over 30 repeats")
    ps.note(fig, "Importance shows what the model uses to predict, not what causes engagement.")
    return ps.save(fig, "rq2_importance")


def main():
    if RESULTS.exists() and "--force" not in sys.argv:
        print(f"{RESULTS.name} already exists: the test posts are used once. Use --force only to reproduce it.")
        sys.exit(1)
    ps.apply()
    train, test = load_split()
    rng = np.random.default_rng(SEED)
    out = evaluate(train, test, rng)
    imp = importance(out, test)
    result = {
        "description": "Single RQ2 test evaluation (docs/rq2_protocol.md plus the addition declared in docs/report.md); "
                       "written by src/rq2_test.py.",
        "selected": {"regression": REGRESSION["selected"], "classification": CLASSIFICATION["selected"]},
        "declared_addition": {"regression": REGRESSION["addition"], "classification": CLASSIFICATION["addition"]},
        "setup": out["setup"], "bootstrap": {"draws": BOOTSTRAP, "seed": SEED},
        "regression": out["regression"], "classification": out["classification"],
        "regression_difference": out["regression_difference"],
        "classification_difference": out["classification_difference"],
        "permutation_importance": imp,
    }
    RESULTS.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    figures = [test_figure(out), importance_figure(imp)]
    print(f"Setup: {out['setup']}")
    for task in ("regression", "classification"):
        metric = "mae" if task == "regression" else "auc"
        for name, r in result[task].items():
            print(f"  {name:<36} {metric} {r['test'][metric]:.4f}  ({r['test_95ci'][metric][0]:.4f}-{r['test_95ci'][metric][1]:.4f})"
                  f"  without <7d {r['without_under_7_days'][metric]:.4f}"
                  + (f"  R2 {r['test']['r2']:.3f} bias {r['test']['mean_error']:+.3f}" if task == "regression" else
                     f"  bal.acc {r['test']['balanced_accuracy']:.3f}"))
    print("Differences:", result["regression_difference"], result["classification_difference"])
    for name, d in imp.items():
        print(f"  importance ({d['scoring']}) {name}: " + ", ".join(f"{f} {v['mean']:.3f}" for f, v in list(d["features"].items())[:6]))
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()}, " + ", ".join(f.relative_to(ROOT).as_posix() for f in figures))


if __name__ == "__main__":
    main()
