"""Sensitivity analyses and exploratory effects for RQ1 (docs/report.md, "Coding of the RQ1 model").

Sensitivity analyses (1-4 pre-specified, 5-6 added and reported as additions):
  1. without posts under 7 days old
  2. logistic regression for total engagement above the 75th percentile of all posts
  3. a natural cubic spline of days since the first post (8 degrees of freedom) in place of
     posting month
  4. original posts only (H2-H4)
  5. without posts whose content is no longer available
  6. H5 with documented breaks only
Exploratory effects come from the confirmatory model and from an extended model with source type,
credited page and language; they carry HC3 intervals and no decision rule.

Usage:
    python src/rq1_sensitivity.py
"""

import json

import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

import plot_style as ps
import rq1_model as m
from data import ROOT

RESULTS = ROOT / "results" / "rq1_sensitivity.json"
SPLINE_DF = 8


def spline(table):
    basis = patsy.dmatrix(f"cr(x, df={SPLINE_DF}, constraints='center') - 1",
                          {"x": table["days_since_start"].to_numpy()}, return_type="dataframe")
    basis.columns = [f"spline[{i}]" for i in range(basis.shape[1])]
    basis.index = table.index
    return basis


def summarize(effects, confirmatory):
    """Effects in compact form, with the Holm conclusion for the confirmatory ones present."""
    return {h: {k: e[k] for k in ("percent", "percent_95ci", "p", "p_holm", "supported") if k in e}
            for h, e in effects.items()}


def logistic(table):
    """Logistic regression of high engagement; contrasts as odds ratios with HC0 intervals."""
    X, _ = m.design(table)
    high = (table["total_engagement"] > table["total_engagement"].quantile(0.75)).astype(float).to_numpy()
    model = sm.GLM(high, X, family=sm.families.Binomial()).fit(cov_type="HC0")
    vectors, _ = m.contrasts(X, table)
    out = {}
    for h, v in vectors.items():
        test = model.t_test(v)
        est, se = float(np.squeeze(test.effect)), float(np.squeeze(test.sd))
        out[h] = {"odds_ratio": round(float(np.exp(est)), 3),
                  "odds_ratio_95ci": [round(float(np.exp(est - 1.959964 * se)), 3),
                                      round(float(np.exp(est + 1.959964 * se)), 3)],
                  "p": float(np.squeeze(test.pvalue))}
    tested = [h for h in m.CONFIRMATORY if h in out]
    for h, p in zip(tested, multipletests([out[h]["p"] for h in tested], method="holm")[1]):
        out[h]["p_holm"] = float(p)
        out[h]["supported"] = bool(np.log(out[h]["odds_ratio"]) > 0 and p < m.ALPHA)
    return out, {"posts": int(len(table)), "threshold": float(table["total_engagement"].quantile(0.75)),
                 "high_share": round(float(high.mean()), 4)}


def wald(model, vector):
    test = model.t_test(vector)
    est, se = float(np.squeeze(test.effect)), float(np.squeeze(test.sd))
    return {"percent": round(float(np.expm1(est) * 100), 2),
            "percent_95ci": [round(float(np.expm1(est - 1.959964 * se) * 100), 2),
                             round(float(np.expm1(est + 1.959964 * se) * 100), 2)],
            "p": float(np.squeeze(test.pvalue))}


def exploratory(table):
    """Exploratory effects with HC3 Wald intervals (no decision rule)."""
    X, y = m.design(table)
    model = sm.OLS(y, X).fit(cov_type="HC3")
    columns = list(X.columns)
    vectors, weights = m.contrasts(X, table)

    def unit(name, sign=1.0):
        v = np.zeros(len(columns))
        v[columns.index(name)] = sign
        return v

    out = {"video vs photo posts": wald(model, unit("media[video]") - vectors["H2"])}
    for c in [c for c in columns if c.startswith("weekday[")]:
        out[f"{c[8:-1]} vs Monday"] = wald(model, unit(c))
    for c in [c for c in columns if c.startswith("block[")]:
        out[f"{c[6:-1]} vs 09-12"] = wald(model, unit(c))

    # extended model: source type in place of shared, plus credited page and language
    language = table["uses_filipino"].astype("object").map({True: "filipino", False: "english"}).fillna("too_short")
    Xe = X.drop(columns=["shared"]).join(m.dummies(table["source_type"], "not_shared", "source"))
    Xe["credited_page"] = table["credited_page"].astype(float)
    Xe = Xe.join(m.dummies(language, "english", "language"))
    extended = sm.OLS(y, Xe).fit(cov_type="HC3")
    ecols = list(Xe.columns)
    for c in [c for c in ecols if c.startswith(("source[", "language[")) or c == "credited_page"]:
        v = np.zeros(len(ecols))
        v[ecols.index(c)] = 1.0
        label = {"credited_page": "credited to STI's national page vs not"}.get(c, c)
        if c.startswith("source["):
            label = f"shared from {c[7:-1]} vs original"
        if c.startswith("language["):
            label = f"language {c[9:-1]} vs English"
        out[label] = wald(extended, v)
    return out


def sensitivity_figure(main, analyses):
    order = [("Main analysis", main)] + [(a["label"], a["effects"]) for a in analyses if "effects" in a]
    fig, axes = ps.figure(height=4.6, nrows=2, ncols=2, gridspec_kw={"hspace": 0.55, "wspace": 0.08})
    labels = [label for label, _ in order]
    positions = {label: len(labels) - i for i, label in enumerate(labels)}  # same rows in every panel
    for ax, h in zip(axes.flat, m.CONFIRMATORY):
        for label, effects in order:
            if h not in effects:
                continue  # not estimated in this analysis (H1 among original posts)
            e = effects[h]
            pos = positions[label]
            low, high = [1 + c / 100 for c in e["percent_95ci"]]
            color = ps.SERIES[0] if label == "Main analysis" else ps.INK_SECONDARY
            ax.plot([low, high], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
            ax.plot(1 + e["percent"] / 100, pos, "o", color=color, markersize=6,
                    markeredgecolor=ps.SURFACE, markeredgewidth=1.2)
        ax.axvline(1, color=ps.AXIS, linewidth=0.8)
        ax.set_xscale("log")
        ticks = [0.75, 1, 2, 3, 5, 11]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{(t - 1) * 100:+,.0f}%" if t != 1 else "0%" for t in ticks], fontsize=7)
        ax.minorticks_off()
        ax.set_xlim(0.7, 13)
        ax.set_ylim(0.4, len(labels) + 0.6)
        ax.set_yticks(list(positions.values()))
        is_left = h in ("H1", "H3")
        ax.set_yticklabels(labels if is_left else [""] * len(labels), fontsize=7.5)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x")
        ax.set_title(f"{h}  {m.LABELS[h]}", fontsize=9, pad=6)
    fig.suptitle("The confirmatory effects across sensitivity analyses", x=0.02, ha="left",
                 fontsize=11, fontweight="semibold", color=ps.INK, y=1.02)
    ps.note(fig, "Effects with 95% bootstrap intervals (blue: main analysis). Each label names the change "
                 "from the main analysis; H1 cannot be estimated among original posts." + chr(10)
                 + "The logistic analysis is reported in odds ratios and not shown.")
    return ps.save(fig, "rq1_sensitivity")


def main():
    ps.apply()
    table = m.load_features()
    main_effects = json.loads(m.RESULTS.read_text(encoding="utf-8"))["effects"]
    runs = [
        ("1", "Without posts under 7 days old", table[table["age_days"] >= 7], "month"),
        ("3", "Spline of time in place of month", table, "spline"),
        ("4", "Original posts only", table[~table["is_shared"]], "month"),
        ("5", "Without unavailable content (added)", table[~table["content_unavailable"]], "month"),
        ("6", "Documented breaks only (added)",
         table[(table["academic_period"] == "class") | (table["break_evidence"] == "documented")], "month"),
    ]
    analyses = []
    for number, label, subset, control in runs:
        subset = subset.reset_index(drop=True)
        time_control = spline(subset) if control == "spline" else "month"
        effects, info, _ = m.fit(subset, time_control=time_control)
        analyses.append({"number": number, "label": label, "posts": info["posts"],
                         "effects": summarize(effects, m.CONFIRMATORY)})
        print(f"[{number}] {label}: {info['posts']:,} posts")
        for h, e in effects.items():
            verdict = (" supported" if e["supported"] else " NOT supported") if "supported" in e else ""
            print(f"     {h} {e['percent']:+7.1f}%  ({e['percent_95ci'][0]:+.1f}% to {e['percent_95ci'][1]:+.1f}%){verdict}")
    odds, info = logistic(table)
    analyses.insert(1, {"number": "2", "label": "Logistic, top 25% of engagement", **info, "odds_ratios": odds})
    print(f"[2] Logistic, top 25% (threshold {info['threshold']:g}):")
    for h, e in odds.items():
        verdict = (" supported" if e["supported"] else " NOT supported") if "supported" in e else ""
        print(f"     {h} OR {e['odds_ratio']:.2f} ({e['odds_ratio_95ci'][0]:.2f} to {e['odds_ratio_95ci'][1]:.2f}){verdict}")
    explore = exploratory(table)
    figure = sensitivity_figure(main_effects, [a for a in analyses if a["number"] != "2"])
    RESULTS.write_text(json.dumps({
        "description": "RQ1 sensitivity analyses (1-4 pre-specified, 5-6 added) and exploratory effects; "
                       "written by src/rq1_sensitivity.py.",
        "sensitivity": analyses,
        "exploratory": explore,
    }, indent=1) + "\n", encoding="utf-8")
    print("Exploratory (HC3 95% intervals):")
    for name, e in explore.items():
        print(f"     {name:<42} {e['percent']:+7.1f}%  ({e['percent_95ci'][0]:+.1f}% to {e['percent_95ci'][1]:+.1f}%)")
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()} and {figure.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
