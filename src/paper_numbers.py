"""Every number quoted in the paper, computed from the results and configuration files.

Writes paper/numbers.tex, one LaTeX macro per number (the paper uses the macros, never typed
numbers), and results/paper_numbers.json with the same numbers as plain text for other material.

Usage:
    python src/paper_numbers.py
"""

import json

import pandas as pd

import language as lang
from data import ROOT
from stats import wilson

RESULTS = ROOT / "results"
CONFIGS = ROOT / "configs"
TEX = ROOT / "paper" / "numbers.tex"
JSON_OUT = RESULTS / "paper_numbers.json"


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def count(n):
    return f"{int(n):,}"


def pct(x, digits=0, signed=False):
    """A percentage (x already in percent)."""
    sign = "+" if signed and x > 0 else ""
    return f"{sign}{x:,.{digits}f}%"


def share(x, digits=0):
    """A proportion (0-1) as a percentage."""
    return pct(x * 100, digits)


def num(x, digits):
    return f"{x:.{digits}f}"


def median(x):
    return f"{x:g}"


def pvalue(p):
    if p is None:
        return "undefined"
    return "< 0.001" if p < 0.001 else f"{p:.3f}" if p < 0.01 else f"{p:.2f}"


def ci(low, high, fmt):
    return f"{fmt(low)} to {fmt(high)}"


def collect():
    s2 = load(RESULTS, "exploration_summary")
    s3 = load(RESULTS, "features_summary")
    rq1 = load(RESULTS, "rq1_results")
    sens = load(RESULTS, "rq1_sensitivity")
    cv = load(RESULTS, "rq2_cv")
    test = load(RESULTS, "rq2_test")
    clf = load(RESULTS, "rq3_classifier")
    h6 = load(RESULTS, "rq3_h6")
    manifest = load(CONFIGS, "raw_manifest")
    media_manifest = load(CONFIGS, "media_manifest")
    split = load(CONFIGS, "split")
    review = load(CONFIGS, "deid_review")["reviews"][-1]
    language = load(CONFIGS, "language_labels")["rounds"][-1]
    breaks = load(CONFIGS, "calendar_periods")["breaks"]
    labels = load(CONFIGS, "category_labels")

    n = {}
    # data
    n["NPosts"] = count(manifest["rows"])
    n["NPostsFirst"] = count(manifest["previous_versions"][0]["rows"])
    n["NPostsAdded"] = count(manifest["rows"] - manifest["previous_versions"][0]["rows"])
    n["FirstPost"] = manifest["first_posted_at"][:10]
    n["LastPost"] = manifest["last_posted_at"][:10]
    n["Snapshot"] = manifest["engagement_snapshot"]
    n["MediaCollected"] = media_manifest["collected"]
    n["NMonths"] = count(s2["posts_per_month"]["months"])
    n["PostsMonthMin"] = count(min(m["posts"] for m in s2["monthly"]))
    n["PostsMonthMax"] = count(max(m["posts"] for m in s2["monthly"]))
    n["PostsMonthMedian"] = median(s2["posts_per_month"]["median"])
    shared = s3["categorical"]["is_shared"]["true"]
    n["NShared"] = count(shared)
    n["ShareShared"] = share(s2["posts_per_month"]["share_shared"])
    media = s3["categorical"]["media_type"]
    n["NNoMedia"] = count(media["none"])
    n["NPhotoPosts"] = count(media["photos"])
    n["NVideo"] = count(media["video"])
    n["NTruncated"] = count(s3["categorical"]["caption_truncated"]["true"])
    n["NNamesPresent"] = count(s3["categorical"]["names_present"]["true"])
    n["NUnavailable"] = count(s3["categorical"]["content_unavailable"]["true"])
    residual = len(review["residual_name_post_ids"])
    n["DeidResidual"] = count(residual)
    n["DeidResidualCIHigh"] = share(wilson(residual, review["sample_size"])[1], 1)
    n["DeidReviewed"] = count(review["sample_size"])
    n["NUsesFilipino"] = count(s3["categorical"]["uses_filipino"]["true"])
    n["NTooShort"] = count(s3["categorical"]["uses_filipino"]["missing"])
    table = lang.predicted(lang.load_prepared())
    sample = lang.draw_sample(table)
    if [int(i) for i in sample["post_id"]] != language["post_ids"]:
        raise ValueError("language labels do not match the validation sample")
    hand = [label != "english" for label in language["labels"]]
    for predicted_class, word in [(True, "Yes"), (False, "No")]:
        rows = [h for h, pr in zip(hand, sample["uses"]) if pr == predicted_class]
        n[f"LanguageAgree{word}"] = f"{sum(h == predicted_class for h in rows)} of {len(rows)}"
    n["NBreaks"] = count(len(breaks))
    n["NBreaksDocumented"] = count(sum(b["evidence"] == "documented" for b in breaks))
    n["NBreakPosts"] = count(s3["categorical"]["academic_period"]["break"])
    # time split
    n["NTrain"] = count(split["counts"]["train"])
    n["NTest"] = count(split["counts"]["test"])
    n["TestShare"] = share(split["counts"]["test"] / split["counts"]["all"], 1)
    n["TestStart"] = split["test_start"]
    # exploration
    years = s2["engagement_by_year"]
    for year, word in [("2024", "TwentyFour"), ("2025", "TwentyFive"), ("2026", "TwentySix")]:
        n[f"Median{word}"] = median(years[year]["median"])
        n[f"Median{word}CI"] = ci(*years[year]["median_95ci"], fmt=lambda v: f"{v:.0f}")
    d = s2["engagement_distribution"]
    n["MedianEngagement"] = median(d["median"])
    n["MeanEngagement"] = f"{d['mean']:.0f}"
    n["MaxEngagement"] = count(d["max"])
    n["TopTenthShare"] = share(d["top_10pct_share_of_engagement"])
    n["ReactionsShare"] = share(d["share_of_total"]["reactions"])
    n["SharesShare"] = share(d["share_of_total"]["shares"])
    n["CommentsShare"] = share(d["share_of_total"]["comments"])
    ovs = s2["original_vs_shared"]
    n["MedianOriginal"] = median(ovs["original"]["median"])
    n["MedianShared"] = median(ovs["shared"]["median"])
    mt = s2["media_type"]
    n["MedianNoMedia"] = median(mt["Neither"]["median"])
    n["MedianPhotos"] = median(mt["Photos"]["median"])
    n["MedianVideo"] = median(mt["Video"]["median"])
    al = s2["album_size"]
    n["MedianOneImage"] = median(al["1 photo"]["median"])
    n["MedianTenImages"] = median(al["10 or more"]["median"])
    # RQ1
    words = {"H1": "HOne", "H2": "HTwo", "H3": "HThree", "H4": "HFour", "H5": "HFive"}
    for h, e in rq1["effects"].items():
        w = words[h]
        n[f"{w}Effect"] = pct(e["percent"], signed=True)
        n[f"{w}CI"] = ci(*e["percent_95ci"], fmt=lambda v: pct(v, signed=True))
        n[f"{w}P"] = pvalue(e.get("p_holm", e["p"]))
    n["RQOneRsq"] = num(rq1["model"]["r_squared"], 2)
    n["RQOneParams"] = count(rq1["model"]["parameters"])
    s = {a["number"]: a for a in sens["sensitivity"]}
    n["HTwoWithoutUnavailable"] = pct(s["5"]["effects"]["H2"]["percent"], signed=True)
    n["HTwoWithoutUnavailableCI"] = ci(*s["5"]["effects"]["H2"]["percent_95ci"], fmt=lambda v: pct(v, signed=True))
    n["HThreeLogisticOR"] = num(s["2"]["odds_ratios"]["H3"]["odds_ratio"], 2)
    n["HThreeLogisticORCI"] = ci(*s["2"]["odds_ratios"]["H3"]["odds_ratio_95ci"], fmt=lambda v: num(v, 2))
    n["HOneLogisticOR"] = num(s["2"]["odds_ratios"]["H1"]["odds_ratio"], 1)
    n["HFiveSpline"] = pct(s["3"]["effects"]["H5"]["percent"], signed=True)
    n["HFiveSplineCI"] = ci(*s["3"]["effects"]["H5"]["percent_95ci"], fmt=lambda v: pct(v, signed=True))
    n["HFiveDocumented"] = pct(s["6"]["effects"]["H5"]["percent"], signed=True)
    for h, word in [("H1", "HOne"), ("H4", "HFour")]:
        values = [rq1["effects"][h]["percent"]] + [a["effects"][h]["percent"] for a in sens["sensitivity"]
                                                   if "effects" in a and h in a["effects"]]
        n[f"{word}SensLow"] = pct(min(values), signed=True)
        n[f"{word}SensHigh"] = pct(max(values), signed=True)
    ex = sens["exploratory"]
    n["VideoVsPhotos"] = pct(ex["video vs photo posts"]["percent"], signed=True)
    n["CreditedEffect"] = pct(ex["credited to STI's national page vs not"]["percent"], signed=True)
    shares_from = [v["percent"] for k, v in ex.items() if k.startswith("shared from")]
    n["SharedFromLow"] = pct(max(shares_from), signed=True)
    n["SharedFromHigh"] = pct(min(shares_from), signed=True)
    n["ShortCaptionEffect"] = pct(ex["language too_short vs English"]["percent"], signed=True)
    # RQ2
    reg, cls = cv["regression"], cv["classification"]
    n["CVMAEBaseline"] = num(reg["B3 original or shared median"]["mean"]["mae"], 3)
    n["CVMAEForest"] = num(reg["M2 random forest depth=8 leaf=5"]["mean"]["mae"], 3)
    n["CVMAESE"] = num(reg["M2 random forest depth=8 leaf=5"]["se"], 3)
    n["CVMAEMedian"] = num(reg["B1 training median"]["mean"]["mae"], 3)
    n["CVRsqMax"] = num(max(r["mean"]["r2"] for r in reg.values()), 2)
    n["CVAUCLogistic"] = num(cls["M1 logistic C=10"]["mean"]["auc"], 3)
    n["CVAUCForest"] = num(cls["M2 random forest depth=None leaf=1"]["mean"]["auc"], 3)
    n["CVAUCBaseline"] = num(cls["B3 original or shared rate"]["mean"]["auc"], 3)
    tr, tc = test["regression"], test["classification"]
    for key, word in [("B1 training median", "Median"), ("B3 original or shared median", "Baseline"),
                      ("B4 linear trend", "Trend"), ("M2 random forest depth=8 leaf=5", "Forest")]:
        n[f"TestMAE{word}"] = num(tr[key]["test"]["mae"], 3)
        n[f"TestMAE{word}CI"] = ci(*tr[key]["test_95ci"]["mae"], fmt=lambda v: num(v, 3))
    n["TestRsqForest"] = num(tr["M2 random forest depth=8 leaf=5"]["test"]["r2"], 2)
    n["TestRsqBaseline"] = num(tr["B3 original or shared median"]["test"]["r2"], 2)
    biases = [r["test"]["mean_error"] for r in tr.values()]
    n["TestBiasLow"] = f"+{min(biases):.2f}"
    n["TestBiasHigh"] = f"+{max(biases):.2f}"
    rd = test["regression_difference"]
    n["TestMAEDiff"] = num(-rd["value"], 3)
    n["TestMAEDiffCI"] = ci(-rd["95ci"][1], -rd["95ci"][0], fmt=lambda v: num(v, 3))
    for key, word in [("B3 original or shared rate", "Baseline"), ("M1 logistic C=10", "Logistic"),
                      ("M2 random forest depth=None leaf=1", "Forest")]:
        n[f"TestAUC{word}"] = num(tc[key]["test"]["auc"], 3)
        n[f"TestAUC{word}CI"] = ci(*tc[key]["test_95ci"]["auc"], fmt=lambda v: num(v, 3))
    cd = test["classification_difference"]
    n["TestAUCDiff"] = num(cd["value"], 3)
    n["TestAUCDiffCI"] = ci(*cd["95ci"], fmt=lambda v: num(v, 3))
    n["HighThreshold"] = f"{test['setup']['high_threshold']:g}"
    n["TestHighShare"] = share(test["setup"]["test_high_share"], 1)
    imp = test["permutation_importance"]["M2 random forest depth=8 leaf=5"]["features"]
    n["ImportanceSource"] = num(imp["source_type"]["mean"], 2)
    n["ImportanceMedia"] = num(imp["media_type"]["mean"], 3)
    # RQ3
    n["NLabeled"] = count(len(labels["post_ids"]))
    n["NCategorized"] = count(clf["predicted_posts"])
    models = clf["models"]
    sel = clf["selection"]["selected"]
    n["MacroFOneClassifier"] = num(models[sel]["macro_f1"], 3)
    n["MacroFOneKeywords"] = num(models["keyword rules"]["macro_f1"], 3)
    n["MacroFOneMajority"] = num(models["most common category"]["macro_f1"], 3)
    n["AccuracyClassifier"] = num(models[sel]["accuracy"], 2)
    f1 = models[sel]["f1_by_category"]
    for cat_name, word in [("Enrollment and admissions", "Enrollment"), ("Advisory", "Advisory"), ("Event", "Event"),
                           ("Achievement", "Achievement"), ("Greeting and observance", "Greeting"),
                           ("Feature and engagement", "Feature"), ("Other", "Other")]:
        n[f"FOne{word}"] = num(f1[cat_name], 2)
        n[f"Share{word}"] = share(clf["category_shares"][cat_name]["share"])
        n[f"MedianCat{word}"] = median(h6["engagement_by_category"][cat_name]["median"])
    m = h6["main"]
    n["HSixEffect"] = pct(m["percent"], signed=True)
    n["HSixCI"] = ci(*m["percent_95ci"], fmt=lambda v: pct(v, signed=True))
    n["HSixP"] = pvalue(m["p"])
    n["HSixExtended"] = pct(h6["sensitivity"]["2 adding the RQ1 features"]["percent"], signed=True)
    # counts from the processed tables (no text is read)
    features = pd.read_csv(ROOT / "data" / "processed" / "features.csv")
    no_media = features["media_type"] == "none"
    n["NNoMediaUnavailable"] = count((no_media & features["content_unavailable"]).sum())
    n["TestUnderSeven"] = count(test["setup"]["test_under_7_days"])
    clean = pd.read_csv(ROOT / "data" / "processed" / "posts_clean.csv", usecols=["names_masked"])
    n["NNamesMasked"] = count(clean["names_masked"].sum())
    n["NCaptionsMasked"] = count((clean["names_masked"] > 0).sum())
    return n


def to_tex(text):
    """Plain text to LaTeX: escape %, thousands separators as {,}, minus signs in math mode."""
    out = text.replace("%", r"\%").replace(",", "{,}")
    out = out.replace("< ", r"$<$ ")
    return "".join("$-$" if ch == "-" and i + 1 < len(out) and out[i + 1].isdigit()
                   and (i == 0 or out[i - 1] in " (") else ch for i, ch in enumerate(out))


def main():
    numbers = collect()
    lines = ["% Generated by src/paper_numbers.py from results/ and configs/; do not edit.", ""]
    for name, text in numbers.items():
        assert name.isalpha(), name
        lines.append(f"\\newcommand{{\\{name}}}{{{to_tex(text)}}}")
    TEX.parent.mkdir(exist_ok=True)
    TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
    JSON_OUT.write_text(json.dumps({"description": "Numbers quoted in the paper; written by src/paper_numbers.py.",
                                    "numbers": numbers}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    width = max(len(k) for k in numbers)
    for name, text in numbers.items():
        print(f"  {name:<{width}}  {text}")
    print(f"Saved {TEX.relative_to(ROOT).as_posix()} and {JSON_OUT.relative_to(ROOT).as_posix()}: {len(numbers)} numbers")


if __name__ == "__main__":
    main()
