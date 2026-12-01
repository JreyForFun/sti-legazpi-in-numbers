"""Checks of the exploration: reproducible outputs, consistent counts, and no caption text
or personal names in any file that is, or could be, committed.

The exploration is rerun into a temporary folder and compared with the committed summary
(exactly) and figures (pixel by pixel; PNG encoding can differ between environments).

Usage:
    python src/check_explore.py
"""

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from matplotlib.image import imread

import captions
import deidentify
import explore
import plot_style as ps
from data import ROOT, load_clean, load_raw

FIGURES = ["posts_per_month", "engagement_over_time", "engagement_distribution",
           "original_vs_shared", "media_type", "posting_times"]
SNIPPET = 40  # characters of caption text that count as a leak
TEXT_SUFFIXES = {".py", ".md", ".json", ".ipynb", ".txt", ".cff", ".csv", ".toml", ".yml", ".yaml", ".tex", ".bib"}
FICTIONAL = {"dela"}  # parts of the made-up names in the cleaning rule examples
TECHNICAL = {"MAE"}  # mean absolute error; the same letters as a first name in upper case


def rerun_outputs():
    """Run the exploration into a temporary folder; returns the summary and figure bytes."""
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        saved = explore.SUMMARY, ps.FIGURES
        explore.SUMMARY, ps.FIGURES = folder / "summary.json", folder
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                explore.main()
        finally:
            explore.SUMMARY, ps.FIGURES = saved
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        figures = {name: imread(folder / f"{name}.png") for name in FIGURES}
    return summary, figures


def repository_files():
    """Tracked files plus untracked files that are not ignored (what a commit could include)."""
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    return [ROOT / f for f in listed if f and (ROOT / f).suffix.lower() in TEXT_SUFFIXES
            and (ROOT / f).is_file()]


def windows(text, size=SNIPPET):
    """Every run of `size` characters in the text, after whitespace is evened out."""
    text = re.sub(r"\s+", " ", text).strip()
    return {text[i:i + size] for i in range(len(text) - size + 1)}


def caption_snippets():
    """Every 40-character run of every raw caption body and cleaned caption."""
    raw = load_raw()
    bodies, _ = deidentify.caption_bodies(raw)
    clean = load_clean()["caption_clean"].fillna("").tolist()
    snippets = set()
    for text in bodies + clean:
        snippets |= windows(text)
    return snippets


def privacy_scan(files):
    """Files containing a caption fragment, and files containing a reviewed personal name word."""
    snippets = caption_snippets()
    names = deidentify.read_word_list(deidentify.NAME_WORDS) - FICTIONAL
    name_pattern = re.compile(r"(?<!\w)(?:" + "|".join(
        re.escape(f) for w in sorted(names, key=len, reverse=True) if len(w) > 2
        for f in (w.capitalize(), w.upper()) if f not in TECHNICAL) + r")(?!\w)")
    leaks, named = [], []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if windows(text) & snippets:
            leaks.append(path.relative_to(ROOT).as_posix())
        # names of cited authors (bibliographies) and the author lines of the paper, the citation
        # file and the archive metadata are public
        if path.suffix == ".bib":
            continue
        if path.suffix == ".tex":
            text = re.sub(r"\\author\{[^}]*\}", " ", text)
        if path.suffix == ".cff":
            text = re.sub(r'(?m)^\s*-?\s*(?:given|family)-names: "[^"]*"$', " ", text)
        if path.name == ".zenodo.json":
            text = re.sub(r'(?m)^\s*"name": "[^"]*",?$', " ", text)
        if name_pattern.search(text):
            named.append(path.relative_to(ROOT).as_posix())
    return leaks, named


def main():
    committed = json.loads(explore.SUMMARY.read_text(encoding="utf-8"))
    summary, figures = rerun_outputs()
    same_figures = [n for n in FIGURES if (ps.FIGURES / f"{n}.png").exists()
                    and np.array_equal(imread(ps.FIGURES / f"{n}.png"), figures[n])]
    n = committed["posts"]
    album_posts = sum(d["posts"] for d in committed["album_size"].values())
    photo_posts = committed["media_type"]["Photos"]["posts"]
    totals = {
        "months": sum(m["posts"] for m in committed["monthly"]),
        "original + shared": sum(d["posts"] for d in committed["original_vs_shared"].values()),
        "media types": sum(d["posts"] for d in committed["media_type"].values()),
        "weekdays": sum(d["posts"] for d in committed["timing"]["weekday"].values()),
        "time blocks": sum(d["posts"] for d in committed["timing"]["time_block"].values()),
        "years": sum(d["posts"] for d in committed["engagement_by_year"].values()),
    }
    files = repository_files()
    leaks, named = privacy_scan(files)
    source = (ROOT / "src" / "explore.py").read_text(encoding="utf-8")

    results = [
        ("Summary reproduced", summary == committed, "a fresh run gives the committed exploration_summary.json"),
        ("Figures reproduced", len(same_figures) == len(FIGURES),
         f"{len(same_figures)} of {len(FIGURES)} figures pixel-identical to a fresh run"),
        ("Counts add up", all(v == n for v in totals.values()) and album_posts == photo_posts,
         f"every grouping sums to {n:,} posts; album bands sum to the {photo_posts:,} photo posts"),
        ("No caption text read", not re.search(r"[\"']caption", source),
         "src/explore.py refers to no caption column"),
        ("No caption text in repository files", not leaks,
         f"{len(files)} files scanned for any {SNIPPET}-character run of caption text" if not leaks
         else f"fragments found in: {', '.join(leaks)}"),
        ("No personal names in repository files", not named,
         f"{len(files)} files scanned for reviewed name words" if not named
         else f"name words found in: {', '.join(named)}"),
    ]
    passed = True
    for name, ok, detail in results:
        passed &= ok
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print()
    print(f"NOTE  Median engagement: original {committed['original_vs_shared']['original']['median']:.0f}, "
          f"shared {committed['original_vs_shared']['shared']['median']:.0f}; by year "
          + ", ".join(f"{y} {d['median']:.0f}" for y, d in committed["engagement_by_year"].items()))
    print(f"NOTE  Media medians: " + ", ".join(f"{k} {d['median']:.0f}" for k, d in committed["media_type"].items())
          + "; images: " + ", ".join(f"{k} {d['median']:.0f}" for k, d in committed["album_size"].items()))
    print("\nAll checks passed." if passed else "\nSome checks FAILED.")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
