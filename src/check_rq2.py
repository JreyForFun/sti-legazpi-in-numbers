"""Checks of the RQ2 analysis: protocol unchanged, no test post in model selection, selection rule
reproduced, the addition declared before the test results, the test run once, and the test
metrics reproduced from fresh fits (without the bootstrap and permutation importance).

Usage:
    python src/check_rq2.py
"""

import copy
import json
import math
import subprocess
import sys

import numpy as np
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, roc_auc_score

import rq2_models as rm
import rq2_test as rt
from data import ROOT

DECLARATION = "Addition declared before the test evaluation"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.split()


def has_nan(value):
    if isinstance(value, dict):
        return any(has_nan(v) for v in value.values())
    if isinstance(value, list):
        return any(has_nan(v) for v in value)
    return isinstance(value, float) and math.isnan(value)


def main():
    cv = json.loads(rm.RESULTS.read_text(encoding="utf-8"))
    test_results = json.loads(rt.RESULTS.read_text(encoding="utf-8"))
    split = json.loads(rm.SPLIT.read_text(encoding="utf-8"))

    train = rm.load_training()
    leak = set(train["post_id"]) & set(split["test_ids"])
    folds = [{"fit": len(a), "validate": len(b)} for a, b in
             rm.TimeSeriesSplit(n_splits=split["cross_validation"]["splits"]).split(train)]

    regression, classification = copy.deepcopy(cv["regression"]), copy.deepcopy(cv["classification"])
    best_reg, chosen_reg = rm.summarize(regression, "mae", lower_is_better=True)
    best_cls, chosen_cls = rm.summarize(classification, "auc", lower_is_better=False)
    rule_ok = (chosen_reg == cv["selected"]["regression"]["name"] == rt.REGRESSION["selected"]
               and chosen_cls == cv["selected"]["classification"]["name"] == rt.CLASSIFICATION["selected"]
               and best_reg == rt.REGRESSION["addition"] and best_cls == rt.CLASSIFICATION["addition"])

    declared = git("log", "--reverse", "-S", DECLARATION, "--format=%ct", "--", "docs/report.md")
    tested = git("log", "--reverse", "--diff-filter=A", "--format=%ct", "--", "results/rq2_test.json")
    order_ok = bool(declared) and bool(tested) and int(declared[0]) < int(tested[0])
    refused = subprocess.run([sys.executable, str(ROOT / "src" / "rq2_test.py")], cwd=ROOT,
                             capture_output=True).returncode != 0

    fit_train, test = rt.load_split()
    reg_models = {n: e for _, n, e in rm.regression_candidates()}
    cls_models = {n: e for _, n, e in rm.classification_candidates()}
    y_train, y_test = fit_train["log_engagement"].to_numpy(), test["log_engagement"].to_numpy()
    threshold = fit_train["total_engagement"].quantile(rm.HIGH_QUANTILE)
    c_train = (fit_train["total_engagement"] > threshold).astype(int).to_numpy()
    c_test = (test["total_engagement"] > threshold).astype(int).to_numpy()
    metrics_ok, compared = True, 0
    for name, stored in test_results["regression"].items():
        pred = clone(reg_models[name]).fit(fit_train, y_train).predict(test)
        metrics_ok &= math.isclose(round(mean_absolute_error(y_test, pred), 4), stored["test"]["mae"], abs_tol=1e-9)
        compared += 1
    for name, stored in test_results["classification"].items():
        prob = rm.probabilities(clone(cls_models[name]).fit(fit_train, c_train), test)
        metrics_ok &= math.isclose(round(roc_auc_score(c_test, prob), 4), stored["test"]["auc"], abs_tol=1e-9)
        compared += 1

    protocol = git("log", "--format=%h", "--", "docs/rq2_protocol.md")
    results = [
        ("Protocol unchanged", len(protocol) == 1, f"docs/rq2_protocol.md has {len(protocol)} commit ({', '.join(protocol)})"),
        ("No test post in model selection", not leak and len(train) == split["counts"]["train"] and folds == cv["folds"],
         f"{len(train):,} training posts, none of the {len(split['test_ids'])} test posts; folds as saved"),
        ("Selection rule reproduced", rule_ok,
         f"selected {chosen_reg} and {chosen_cls}; best means {best_reg} and {best_cls}"),
        ("Addition declared before the test", order_ok,
         "the declaration in docs/report.md was committed before results/rq2_test.json"),
        ("Test run once", refused, "a second run of src/rq2_test.py without --force is refused"),
        ("Test metrics reproduced", metrics_ok and compared == len(test_results["regression"]) + len(test_results["classification"]),
         f"{compared} test MAE and AUC values recomputed from fresh fits"),
        ("Valid results files", not has_nan(cv) and not has_nan(test_results), "no undefined numbers stored as NaN"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    print(f"NOTE  Test MAE: selected {test_results['regression'][rt.REGRESSION['selected']]['test']['mae']}, "
          f"random forest {test_results['regression'][rt.REGRESSION['addition']]['test']['mae']}; "
          f"difference {test_results['regression_difference']['value']} {test_results['regression_difference']['95ci']}")
    print(f"NOTE  Test AUC: selected {test_results['classification'][rt.CLASSIFICATION['selected']]['test']['auc']}, "
          f"random forest {test_results['classification'][rt.CLASSIFICATION['addition']]['test']['auc']}; "
          f"difference {test_results['classification_difference']['value']} {test_results['classification_difference']['95ci']}")
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
