"""Confirmatory RQ1 model: the regression fixed in docs/hypotheses.md, coded as recorded in
docs/report.md ("Coding of the RQ1 model") before it was fitted.

Ordinary least squares of log(1 + total engagement) on all posts. Effects are reported as
exp(effect) - 1 with 95% percentile intervals from 5,000 case-resampling bootstrap refits;
p-values are two-sided from HC3 standard errors, Holm-corrected across H1-H4. A hypothesis is
supported if its effect is in the expected direction and its Holm-adjusted p-value is below 0.05.

Usage:
    python src/rq1_model.py
"""

import json

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

import features
import plot_style as ps
from data import ROOT

RESULTS = ROOT / "results" / "rq1_results.json"
SEED = 20261129
BOOTSTRAP = 5000
ALPHA = 0.05
CONFIRMATORY = ["H1", "H2", "H3", "H4"]
LABELS = {
    "H1": "Original vs shared",
    "H2": "Photos vs no image or video",
    "H3": "10 or more images vs 1 image",
    "H4": "Names a person vs not",
    "H5": "Class period vs break",
}


def load_features():
    return pd.read_csv(features.OUTPUT, parse_dates=["posted_at"], dtype={"uses_filipino": "boolean"})


def dummies(values, reference, prefix):
    """Indicator columns for every level except the reference."""
    levels = [v for v in sorted(values.dropna().unique()) if v != reference]
    return pd.DataFrame({f"{prefix}[{v}]": (values == v).astype(float) for v in levels}, index=values.index)


def design(table, time_control="month"):
    """Design matrix and outcome. time_control is 'month' (categories) or a DataFrame of trend
    columns (used by the spline sensitivity analysis)."""
    photo = table["media_type"] == "photos"
    X = pd.DataFrame({
        "const": 1.0,
        "shared": table["is_shared"].astype(float),
        "media[photos]": photo.astype(float),
        "media[video]": (table["media_type"] == "video").astype(float),
        "band[2-9]": (photo & (table["image_band"] == "2-9")).astype(float),
        "band[10+]": (photo & (table["image_band"] == "10+")).astype(float),
        "names_present": table["names_present"].astype(float),
        "break": (table["academic_period"] == "break").astype(float),
        "page_update": table["page_update"].astype(float),
    }, index=table.index)
    if isinstance(time_control, str):
        first = sorted(table["posting_month"].unique())[0]
        X = X.join(dummies(table["posting_month"], first, "month"))
    else:
        X = X.join(time_control)
    X = X.join(dummies(table["weekday"], "Monday", "weekday"))
    X = X.join(dummies(table["time_block"], "09-12", "block"))
    empty = [c for c in X.columns if c != "const" and X[c].abs().sum() == 0]
    return X.drop(columns=empty), table["log_engagement"].to_numpy(dtype=float)


def contrasts(X, table):
    """Contrast vector of each hypothesis over the columns of X (effects in the expected direction)."""
    photo = table["media_type"] == "photos"
    band = table.loc[photo, "image_band"].value_counts()
    weights = {"band[2-9]": band.get("2-9", 0) / photo.sum(), "band[10+]": band.get("10+", 0) / photo.sum()}
    columns = list(X.columns)

    def vector(terms):
        v = np.zeros(len(columns))
        for name, w in terms.items():
            v[columns.index(name)] = w
        return v

    terms = {
        "H1": {"shared": -1.0},
        "H2": {"media[photos]": 1.0, **weights},
        "H3": {"band[10+]": 1.0},
        "H4": {"names_present": 1.0},
        "H5": {"break": -1.0},
    }
    # a hypothesis whose terms are absent from the design (for example H1 among original posts) is skipped
    return ({h: vector(t) for h, t in terms.items() if all(name in columns for name in t)},
            {k: round(float(v), 4) for k, v in weights.items()})


def bootstrap(X, y, vectors, seed=SEED, draws=BOOTSTRAP):
    """Contrast estimates from case-resampling refits (least squares on the fixed design)."""
    rng = np.random.default_rng(seed)
    Xa = X.to_numpy(dtype=float)
    C = np.vstack(list(vectors.values()))
    out = np.empty((draws, len(vectors)))
    for i in range(draws):
        idx = rng.integers(0, len(y), len(y))
        beta = np.linalg.lstsq(Xa[idx], y[idx], rcond=None)[0]
        out[i] = C @ beta
    return dict(zip(vectors, out.T))


def fit(table, time_control="month", draws=BOOTSTRAP, holm=CONFIRMATORY):
    """Fit the model; returns the effects of all contrasts and model information."""
    X, y = design(table, time_control)
    model = sm.OLS(y, X).fit(cov_type="HC3")
    vectors, weights = contrasts(X, table)
    boot = bootstrap(X, y, vectors, draws=draws)
    effects = {}
    for name, v in vectors.items():
        test = model.t_test(v)
        estimate = float(np.squeeze(test.effect))
        low, high = np.percentile(boot[name], [2.5, 97.5])
        effects[name] = {"label": LABELS[name], "estimate": round(estimate, 6),
                         "percent": round(float(np.expm1(estimate) * 100), 2),
                         "percent_95ci": [round(float(np.expm1(low) * 100), 2), round(float(np.expm1(high) * 100), 2)],
                         "se_hc3": round(float(np.squeeze(test.sd)), 6),
                         "p": float(np.squeeze(test.pvalue))}
    tested = [h for h in holm if h in effects]
    adjusted = multipletests([effects[h]["p"] for h in tested], method="holm")[1]
    for h, p in zip(tested, adjusted):
        effects[h]["p_holm"] = float(p)
        effects[h]["supported"] = bool(effects[h]["estimate"] > 0 and p < ALPHA)
    info = {"posts": int(len(y)), "parameters": int(X.shape[1]), "r_squared": round(float(model.rsquared), 4),
            "h2_band_weights": weights}
    return effects, info, model


def effects_figure(effects):
    fig, ax = ps.figure(height=3.2)
    names = list(LABELS)
    rows = list(range(len(names), 0, -1))
    for pos, name in zip(rows, names):
        e = effects[name]
        confirmatory = name in CONFIRMATORY
        color = ps.SERIES[0] if confirmatory else ps.INK_SECONDARY
        ratio, (low, high) = 1 + e["percent"] / 100, [1 + c / 100 for c in e["percent_95ci"]]
        ax.plot([low, high], [pos, pos], color=color, linewidth=ps.LINE_WIDTH, solid_capstyle="butt")
        ax.plot(ratio, pos, "o", color=color, markersize=7, markeredgecolor=ps.SURFACE, markeredgewidth=1.5)
        verdict = ("supported" if e.get("supported") else "not supported") if confirmatory else "exploratory"
        ax.annotate(f"{e['percent']:+.0f}% ({e['percent_95ci'][0]:+.0f}% to {e['percent_95ci'][1]:+.0f}%), {verdict}",
                    (high, pos), xytext=(8, 0), textcoords="offset points", va="center", color=ps.INK, fontsize=8)
    ax.axvline(1, color=ps.AXIS, linewidth=0.8)
    ax.set_xscale("log")
    ticks = [0.5, 0.75, 1, 1.5, 2, 3, 4]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{(t - 1) * 100:+.0f}%" if t != 1 else "0%" for t in ticks])
    ax.minorticks_off()
    ax.set_xlim(0.45, 6)
    ax.set_yticks(rows)
    ax.set_yticklabels([f"{n}  {LABELS[n]}" for n in names])
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x")
    ax.set_xlabel("Difference in (1 + engagement), adjusted (log scale)")
    ps.title(ax, "Post features and engagement: the pre-registered test",
             "Effects with 95% bootstrap intervals; H1-H4 confirmatory (Holm-corrected), H5 exploratory")
    ps.note(fig, "One regression on all 1,850 posts, controlling for posting month, weekday, time of day and page "
                 "updates; each effect holds the other features constant.")
    return ps.save(fig, "rq1_effects")


def main():
    ps.apply()
    table = load_features()
    effects, info, _ = fit(table)
    figure = effects_figure(effects)
    result = {
        "description": "Confirmatory RQ1 model (docs/hypotheses.md; coding in docs/report.md); written by src/rq1_model.py.",
        "outcome": "log(1 + total engagement)",
        "method": "OLS; HC3 two-sided p-values; Holm across H1-H4; 95% percentile bootstrap intervals",
        "bootstrap": {"draws": BOOTSTRAP, "seed": SEED},
        "model": info,
        "effects": effects,
    }
    RESULTS.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {RESULTS.relative_to(ROOT).as_posix()} and {figure.relative_to(ROOT).as_posix()}")
    print(f"Posts {info['posts']:,}; parameters {info['parameters']}; R-squared {info['r_squared']}; "
          f"H2 band weights {info['h2_band_weights']}")
    for name, e in effects.items():
        holm = f"  p_holm {e['p_holm']:.2g}  {'SUPPORTED' if e['supported'] else 'not supported'}" if "p_holm" in e else "  (exploratory)"
        print(f"  {name} {e['label']:<30} {e['percent']:+7.1f}%  95% CI {e['percent_95ci'][0]:+.1f}% to "
              f"{e['percent_95ci'][1]:+.1f}%  p {e['p']:.2g}{holm}")


if __name__ == "__main__":
    main()
