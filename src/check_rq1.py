"""Checks of the RQ1 analysis: reproducible results, the recorded coding, the decision rule, and
the hypotheses file unchanged since it was fixed.

Usage:
    python src/check_rq1.py
"""

import json
import math
import subprocess
import sys

import numpy as np
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

import rq1_model as m
import rq1_sensitivity as rs
from data import ROOT

EXPECTED_COLUMNS = ["const", "shared", "media[photos]", "media[video]", "band[2-9]", "band[10+]",
                    "names_present", "break", "page_update"]


def commits(path):
    out = subprocess.run(["git", "log", "--format=%h", "--", path], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.split()


def has_nan(value):
    if isinstance(value, dict):
        return any(has_nan(v) for v in value.values())
    if isinstance(value, list):
        return any(has_nan(v) for v in value)
    return isinstance(value, float) and math.isnan(value)


def differences(fresh, saved, path=""):
    """Paths where two result structures differ, with both values."""
    if isinstance(fresh, dict) and isinstance(saved, dict):
        return [d for k in set(fresh) | set(saved) for d in differences(fresh.get(k), saved.get(k), f"{path}/{k}")]
    if isinstance(fresh, list) and isinstance(saved, list) and len(fresh) == len(saved):
        return [d for i, (a, b) in enumerate(zip(fresh, saved)) for d in differences(a, b, f"{path}/{i}")]
    return [] if fresh == saved else [(path, fresh, saved)]


def point_estimates(table, time_control="month"):
    """Effects (percent) and HC3 p-values without the bootstrap."""
    X, y = m.design(table, time_control)
    model = sm.OLS(y, X).fit(cov_type="HC3")
    vectors, _ = m.contrasts(X, table)
    out = {}
    for h, v in vectors.items():
        test = model.t_test(v)
        out[h] = (round(float(np.expm1(float(np.squeeze(test.effect))) * 100), 2), float(np.squeeze(test.pvalue)))
    return out


def main():
    saved = json.loads(m.RESULTS.read_text(encoding="utf-8"))
    sensitivity = json.loads(rs.RESULTS.read_text(encoding="utf-8"))
    table = m.load_features()
    effects, info, _ = m.fit(table)
    X, _ = m.design(table)

    holm_ok = True
    p_values = [saved["effects"][h]["p"] for h in m.CONFIRMATORY]
    for h, p in zip(m.CONFIRMATORY, multipletests(p_values, method="holm")[1]):
        e = saved["effects"][h]
        holm_ok &= math.isclose(e["p_holm"], p, rel_tol=1e-12) and e["supported"] == (e["estimate"] > 0 and p < m.ALPHA)

    subsets = {
        "1": (table[table["age_days"] >= 7], "month"),
        "3": (table, "spline"),
        "4": (table[~table["is_shared"]], "month"),
        "5": (table[~table["content_unavailable"]], "month"),
        "6": (table[(table["academic_period"] == "class") | (table["break_evidence"] == "documented")], "month"),
    }
    sens_ok, compared = True, 0
    for analysis in sensitivity["sensitivity"]:
        if analysis["number"] not in subsets:
            continue
        subset, control = subsets[analysis["number"]]
        subset = subset.reset_index(drop=True)
        estimates = point_estimates(subset, rs.spline(subset) if control == "spline" else "month")
        for h, (percent, p) in estimates.items():
            stored = analysis["effects"][h]
            sens_ok &= math.isclose(stored["percent"], percent, abs_tol=1e-9) and math.isclose(stored["p"], p, rel_tol=1e-9)
            compared += 1

    frozen = commits("docs/hypotheses.md")
    # p-values are stored unrounded and can differ in the last digits between environments
    # (linear algebra libraries); they are compared with a relative tolerance, everything else exactly
    found = differences(effects, saved["effects"]) + differences(info, saved["model"])
    real = [(path, a, b) for path, a, b in found
            if not (path.rsplit("/", 1)[-1] in ("p", "p_holm") and math.isclose(a, b, rel_tol=1e-9))]
    for path, fresh, stored in real:
        print(f"DIFF  {path}: fresh {fresh!r}, saved {stored!r}")
    results = [
        ("Main model reproduced", not real,
         f"a fresh fit with {m.BOOTSTRAP:,} bootstrap refits gives the saved effects and intervals "
         "(p-values to a relative 1e-9)"),
        ("Coding as recorded", list(X.columns[:len(EXPECTED_COLUMNS)]) == EXPECTED_COLUMNS
         and info["parameters"] == 55 and info["h2_band_weights"] == {"band[2-9]": round(346 / 1557, 4),
                                                                       "band[10+]": round(342 / 1557, 4)},
         "predictors and reference levels as in docs/report.md; H2 weights 346/1,557 and 342/1,557"),
        ("Decision rule applied", holm_ok, "Holm correction across H1-H4; supported = expected direction and adjusted p < 0.05"),
        ("Sensitivity estimates reproduced", sens_ok and compared > 0,
         f"{compared} effects and p-values of analyses 1 and 3-6 refitted (intervals not rerun)"),
        ("Hypotheses file unchanged", len(frozen) == 1, f"docs/hypotheses.md has {len(frozen)} commit ({', '.join(frozen)})"),
        ("Valid results files", not has_nan(saved) and not has_nan(sensitivity), "no undefined numbers stored as NaN"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    for h, e in saved["effects"].items():
        verdict = ("supported" if e["supported"] else "not supported") if "supported" in e else "exploratory"
        print(f"NOTE  {h} {e['label']}: {e['percent']:+.1f}% ({e['percent_95ci'][0]:+.1f}% to {e['percent_95ci'][1]:+.1f}%), {verdict}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
