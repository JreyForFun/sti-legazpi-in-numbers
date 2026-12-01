"""H6 and engagement by post category (docs/codebook.md, "H6 analysis").

Least squares of log(1 + total engagement) on the post categories (reference: Other) with posting
month, weekday, time block, page update and shared as controls, on the 1,748 posts with at least
three caption words (hand labels where available, classifier predictions elsewhere). The H6
contrast compares the size-weighted mean of the Achievement and Event coefficients with that of
Advisory and Greeting and observance; 95% bootstrap interval (5,000 refits) and HC3 p-value.

Usage:
    python src/rq3_h6.py
"""

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm

import explore
import plot_style as ps
import rq1_model as m
import rq3_classifier as rc
from categories import CATEGORIES
from data import ROOT


RESULTS = ROOT / "results" / "rq3_h6.json"
SEED = 20261129
BOOTSTRAP = 5000
HIGH, LOW = ["Achievement", "Event"], ["Advisory", "Greeting and observance"]


def load_table():
    table = m.load_features()
    labels = pd.read_csv(rc.PREDICTIONS)
    merged = table.merge(labels[["post_id", "category", "hand_label"]], on="post_id")
    return merged.sort_values("posted_at").reset_index(drop=True)


def design(table, extended=False):
    X = pd.DataFrame({"const": 1.0}, index=table.index)
    X = X.join(m.dummies(table["category"], "Other", "category"))
    X["shared"] = table["is_shared"].astype(float)
    X["page_update"] = table["page_update"].astype(float)
    if extended:  # sensitivity analysis 2: the RQ1 features
        photo = table["media_type"] == "photos"
        X["media[photos]"] = photo.astype(float)
        X["media[video]"] = (table["media_type"] == "video").astype(float)
        X["band[2-9]"] = (photo & (table["image_band"] == "2-9")).astype(float)
        X["band[10+]"] = (photo & (table["image_band"] == "10+")).astype(float)
        X["names_present"] = table["names_present"].astype(float)
        X["break"] = (table["academic_period"] == "break").astype(float)
    first = sorted(table["posting_month"].unique())[0]
    X = X.join(m.dummies(table["posting_month"], first, "month"))
    X = X.join(m.dummies(table["weekday"], "Monday", "weekday"))
    X = X.join(m.dummies(table["time_block"], "09-12", "block"))
    empty = [c for c in X.columns if c != "const" and X[c].abs().sum() == 0]
    return X.drop(columns=empty), table["log_engagement"].to_numpy(dtype=float)


def h6_vector(X, table):
    counts = table["category"].value_counts()
    v = np.zeros(X.shape[1])
    weights = {}
    for group, sign in [(HIGH, 1.0), (LOW, -1.0)]:
        total = sum(counts.get(c, 0) for c in group)
        for c in group:
            w = counts.get(c, 0) / total
            weights[c] = round(float(w), 4)
            v[list(X.columns).index(f"category[{c}]")] = sign * w
    return v, weights


def fit(table, extended=False, draws=BOOTSTRAP):
    X, y = design(table, extended)
    model = sm.OLS(y, X).fit(cov_type="HC3")
    v, weights = h6_vector(X, table)
    test = model.t_test(v)
    estimate = float(np.squeeze(test.effect))
    boot = m.bootstrap(X, y, {"H6": v}, seed=SEED, draws=draws)["H6"]
    low, high = np.percentile(boot, [2.5, 97.5])
    p = float(np.squeeze(test.pvalue))
    leverage = model.get_influence().hat_matrix_diag
    p_note = None
    if not np.isfinite(p):  # HC3 divides by (1 - leverage)^2, undefined when a post is fitted exactly
        p = None
        p_note = (f"HC3 standard error undefined: {int((leverage > 1 - 1e-8).sum())} posts have leverage 1 "
                  "(the only labeled post of their month); the bootstrap interval is reported")
    categories = {}
    for c in CATEGORIES:
        name = f"category[{c}]"
        if name in X.columns:
            t = model.t_test(np.eye(X.shape[1])[list(X.columns).index(name)])
            e, se = float(np.squeeze(t.effect)), float(np.squeeze(t.sd))
            categories[c] = {"percent_vs_other": round(float(np.expm1(e) * 100), 2),
                             "percent_95ci_hc3": [round(float(np.expm1(e - 1.959964 * se) * 100), 2),
                                                  round(float(np.expm1(e + 1.959964 * se) * 100), 2)]
                             if np.isfinite(se) else None}
    return {"posts": int(len(y)), "parameters": int(X.shape[1]), "r_squared": round(float(model.rsquared), 4),
            "weights": weights, "estimate": round(estimate, 6), "percent": round(float(np.expm1(estimate) * 100), 2),
            "percent_95ci": [round(float(np.expm1(low) * 100), 2), round(float(np.expm1(high) * 100), 2)],
            "se_hc3": round(float(np.squeeze(test.sd)), 6) if p is not None else None, "p": p, "p_note": p_note,
            "supported": bool(estimate > 0 and p < 0.05) if p is not None else None,
            "category_effects_vs_other": categories}


def h6_figure(medians, result):
    fig, ax = ps.figure(height=3.8)
    rows = [(c, medians[c]) for c in CATEGORIES]
    colors = [ps.SERIES[0] if c in HIGH else ps.SERIES[1] if c in LOW else ps.AXIS for c in CATEGORIES]
    explore.box_rows(ax, rows, colors)
    explore.log1p_x(ax)
    ax.set_xlabel("Total engagement per post (log scale)")
    verdict = "supported" if result["supported"] else "not supported"
    ps.title(ax, "Engagement by post category",
             f"H6: achievement and event (blue) vs advisory and greeting (orange), adjusted {result['percent']:+.0f}% "
             f"({result['percent_95ci'][0]:+.0f}% to {result['percent_95ci'][1]:+.0f}%), {verdict}")
    ps.note(fig, "Boxes: middle half of posts; whiskers: 5th to 95th percentile. 1,748 posts; hand labels for 200, "
                 "classifier predictions for the rest.")
    return ps.save(fig, "rq3_h6")


def main():
    ps.apply()
    table = load_table()
    main_result = fit(table)
    labeled_only = fit(table[table["hand_label"].notna()].reset_index(drop=True))
    extended = fit(table, extended=True)
    rng = np.random.default_rng(SEED)
    medians = {}
    for c in CATEGORIES:
        values = table.loc[table["category"] == c, "total_engagement"].to_numpy()
        medians[c] = explore.describe(values, rng)
    figure = h6_figure(medians, main_result)
    RESULTS.write_text(json.dumps({
        "description": "H6 and engagement by category (docs/codebook.md); written by src/rq3_h6.py.",
        "h6": "achievement and event posts receive more engagement than advisories and greetings",
        "main": main_result,
        "sensitivity": {"1 hand-labeled posts only": labeled_only, "2 adding the RQ1 features": extended},
        "engagement_by_category": medians,
    }, indent=1) + "\n", encoding="utf-8")
    for name, r in [("Main", main_result), ("Labeled only", labeled_only), ("With RQ1 features", extended)]:
        print(f"{name:<18} posts {r['posts']:,}  H6 {r['percent']:+.1f}% ({r['percent_95ci'][0]:+.1f}% to "
              f"{r['percent_95ci'][1]:+.1f}%)  p {r['p'] if r['p'] is None else round(r['p'], 3)}  {r['supported']}  "
              f"weights {r['weights']}")
    print("Category effects vs Other (main):", {c: e["percent_vs_other"] for c, e in main_result["category_effects_vs_other"].items()})
    print("Median engagement:", {c: (d["median"], d["posts"]) for c, d in medians.items()})
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()} and {figure.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
