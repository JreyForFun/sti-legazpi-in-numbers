"""Language of captions: whether a caption uses Filipino (Tagalog) or Bikol, and the share of
Filipino and Bikol words.

A word counts as Filipino or Bikol if it is on a list of common function and everyday words of
the two languages; words that are also English ("at", "an", "may", "man", "o") are left out, and
so are words inside quotation marks (film, song and event titles). A caption uses Filipino or
Bikol if at least two such words remain; captions under three words are not classified.

The rule was validated in two rounds of hand labeling (configs/language_labels.json). A first,
three-group version (English, mixed, Filipino) did not hold up and was replaced by this rule,
which was then validated on a new, independent sample.

Usage:
    python src/language.py --sample    # write the blind validation sample (round 2)
    python src/language.py --summary   # agreement of both rounds with the hand labels
    from language import filipino_share, uses_filipino
"""

import json
import re
import sys

import pandas as pd

FILIPINO = set("""
ang ng mga sa na ay ito iyan iyon yan yun si ni kay sina nina para po opo ko mo niya nila namin
natin kami tayo kayo sila ako ikaw siya hindi wala walang mayroon meron rin din lang lamang pa ba
naman kasi kung pag kapag dahil nang pero ating inyong iyong aming kanilang isang mas sobrang
talaga ngayon bukas sana salamat maraming kaya nga dito doon diyan lahat ano sino saan kailan
paano bakit ka yung nalang ninyo inyo tara mabuhay maligayang pagbati pasok klase atin amin
kanila kaniya sakanya ninyong mag nag ma muna agad ulit lagi palagi pala sige oo galing
kayong tayong silang kaming akong ikaw'y sa'yo pag-asa kumusta kamusta tapos kamo akala bawi
an kan nin asin ika kita sinda dai iyo igwa mayo saro duwa tolo ngonyan aldaw banggi marhay
mabalos magayon tabi baga ngani maray mari daw siring
""".split()) - {"at", "an", "may", "man", "o"}
WORD = re.compile(r"[a-zA-ZáéíóúñÁÉÍÓÚÑ'-]+")
SKIP = re.compile(r"\[NAME\]|\[LINK\]|#\w+|\"[^\"]*\"|“[^”]*”")
MIN_WORDS = 3
MIN_FILIPINO_WORDS = 2
SEED = 20261201  # round 2 sample
SAMPLE_SIZES = {True: 25, False: 25}  # stratified by the predicted class


def words(text):
    return [w.lower().strip("'-") for w in WORD.findall(SKIP.sub(" ", text)) if w.strip("'-")]


def filipino_words(text):
    return sum(w in FILIPINO for w in words(text))


def filipino_share(text):
    """Share of words that are Filipino or Bikol; None for captions under MIN_WORDS words."""
    found = words(text)
    return None if len(found) < MIN_WORDS else sum(w in FILIPINO for w in found) / len(found)


def uses_filipino(text):
    """True if the caption uses Filipino or Bikol; None for captions under MIN_WORDS words."""
    return None if len(words(text)) < MIN_WORDS else filipino_words(text) >= MIN_FILIPINO_WORDS


def predicted(table):
    """The prepared captions with their predicted class and share."""
    text = table["feature_text"].fillna("")
    return table.assign(uses=text.map(uses_filipino), share=text.map(filipino_share))


def load_prepared():
    from text_features import OUTPUT
    return pd.read_csv(OUTPUT, keep_default_na=False, na_values=[""])


def draw_sample(table):
    """Stratified sample by predicted class, in shuffled order (the reader does not see classes).
    Posts read in round 1 are excluded, so the sample is independent of the rule's revision."""
    from data import ROOT
    rounds = json.loads((ROOT / "configs" / "language_labels.json").read_text(encoding="utf-8"))["rounds"]
    table = table[~table["post_id"].isin(rounds[0]["post_ids"])]
    parts = [table[table["uses"] == c].sample(n, random_state=SEED) for c, n in SAMPLE_SIZES.items()]
    return pd.concat(parts).sample(frac=1, random_state=SEED)


def summary(table):
    from data import ROOT
    rounds = json.loads((ROOT / "configs" / "language_labels.json").read_text(encoding="utf-8"))["rounds"]
    first = rounds[0]
    print(f"{first['name']}: superseded; agreement by predicted group "
          + ", ".join(f"{g} {v}" for g, v in first["agreement"].items()))
    second = rounds[1]
    sample = draw_sample(table)
    if [int(i) for i in sample["post_id"]] != second["post_ids"]:
        print("The round 2 labels do not match the current sample.")
        sys.exit(1)
    sample = sample.assign(label=[label != "english" for label in second["labels"]])
    print(f"{second['name']}:")
    print(pd.crosstab(sample["uses"].rename("predicted uses Filipino/Bikol"),
                      sample["label"].rename("hand label")))
    counts = table["uses"].value_counts()
    agree = {c: (sample.loc[sample["uses"] == c, "label"] == c).mean() for c in SAMPLE_SIZES}
    from stats import wilson
    for c in SAMPLE_SIZES:
        part = sample[sample["uses"] == c]
        hits = int((part["label"] == c).sum())
        low, high = wilson(hits, len(part))
        print(f"  predicted {str(c):<5} agreement {agree[c]:.0%} ({hits} of {len(part)}; "
              f"95% Wilson interval {low:.0%} to {high:.0%})")
    weighted = sum(counts[c] * agree[c] for c in SAMPLE_SIZES) / sum(counts[c] for c in SAMPLE_SIZES)
    print(f"  agreement weighted by class size (captions of 3 or more words): {weighted:.1%}")


def main():
    table = predicted(load_prepared())
    if "--summary" in sys.argv:
        summary(table)
        return
    from data import ROOT
    from deidentify import PRIVATE
    sample = draw_sample(table)
    path = PRIVATE / "language_sample.txt"
    with open(path, "w", encoding="utf-8") as f:
        for _, row in sample.iterrows():
            f.write(f"[{row['post_id']}] {row['feature_text']}" + chr(10) * 2)
    print(f"Saved {path.relative_to(ROOT).as_posix()} ({len(sample)} captions, seed {SEED})")
    print("Post ids:", json.dumps([int(i) for i in sample["post_id"]]))


if __name__ == "__main__":
    main()
