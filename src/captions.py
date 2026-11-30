"""Caption cleaning: Unicode normalization, removal of non-caption text, and name masking.

Captions were read from the page's rendered text, so after Facebook's "See more" cut-off ("…")
they can contain page category labels, link previews, video player times, a repeat of the
caption, and comments with their authors' names. Only the text before these markers is kept.
"""

import re
import unicodedata

ELLIPSIS = "\u2026"  # Facebook's "See more" cut-off mark
OBFUSCATION = re.compile(r"(?:\S\u034f\s?)+")  # characters interleaved with U+034F
INVISIBLE = re.compile(r"[\u200b-\u200f\u2060\ufeff]")
PAGE_UPDATE = re.compile(
    r"^STI College Legazpi updated their (?:status|cover photo|profile picture)")
UNAVAILABLE = "This content isn't available right now"
CATEGORY_LABEL = "College & university"

# Text from here on is not part of the caption (link previews, player controls, comments).
CUT_MARKERS = [
    re.compile(r"\b\d{1,2}:\d{2} / \d{1,2}:\d{2}\b"),                     # video player time
    re.compile(r"\b(?:[A-Z0-9-]+\.)+(?:COM|EDU|PH|NET|ORG|GOV|TV|IO)\b"),  # link preview domain
    re.compile(r"\bOriginal audio\b"),                                     # reel audio credit
    re.compile(r"\bResume reel\b"),
    re.compile(r"\bLearn more\b"),
    re.compile(re.escape(UNAVAILABLE)),
    re.compile(r"\bSee more\b"),
    re.compile(r"\bView more replies\b"),
]


def normalize(text):
    """Plain-letter text: styled Unicode letters folded (NFKC), obfuscation and invisible
    characters removed, whitespace collapsed."""
    text = unicodedata.normalize("NFKC", text)
    text = OBFUSCATION.sub(" ", text)
    text = INVISIBLE.sub("", text)
    return re.sub(r"\s+", " ", text).strip()


def cut_structure(raw):
    """The normalized caption body and flags, with all text after the first non-caption marker
    removed.

    Takes the raw caption: the cut at "…" happens before normalization, because NFKC turns
    "…" into "...", which authors also type. Returns (body, flags) where flags has truncated,
    unavailable and page_update.

    A caption counts as truncated when it contains "…", with or without text after it: the
    collection tool writes "…" where Facebook cut the caption, and captions ending in a bare
    "…" match the length and endings of captions with text after the mark.
    """
    head, mark, _ = raw.partition(ELLIPSIS)
    flags = {"truncated": bool(mark),
             "unavailable": UNAVAILABLE in raw,
             "page_update": bool(PAGE_UPDATE.match(raw))}
    if flags["page_update"]:
        return "", flags
    body = normalize(head)
    body = body.replace(CATEGORY_LABEL, " ")
    for marker in CUT_MARKERS:
        match = marker.search(body)
        if match:
            body = body[:match.start()]
    return re.sub(r"\s+", " ", body).strip(), flags


# Name masking ---------------------------------------------------------------------------------
# A word is "common" if it appears in lower case somewhere in the captions; personal names
# almost never do. Capitalized words that are not common are name candidates, reviewed by hand
# into a private list of name words.

UPPER, LOWER = "A-ZÁÉÍÓÚÑ", "a-záéíóúñ"
TITLE_WORD = rf"[{UPPER}][{LOWER}]+(?:-[{UPPER}][{LOWER}]+)?"
CAPS_WORD = rf"[{UPPER}]{{2,}}"
INITIAL = rf"[{UPPER}]\."
PARTICLE = r"(?i:de|del|dela|de la|delos|de los|y)"
TOKEN = rf"(?:{TITLE_WORD}|{INITIAL})"
TITLE_RUN = rf"{TOKEN}(?:\s+(?:{PARTICLE}\s+)?{TOKEN}){{0,3}}"
HONORIFIC = re.compile(
    r"\b(?P<title>(?:Mr|Ms|Mrs|Dr|Engr|Atty|Arch|Prof|Dir|Hon|Rev|Fr|Sir|Ma'am|Maam|Coach"
    rf"|Ginoo|Ginang|Binibini)\.?)\s+(?P<name>{TITLE_RUN})")
SURNAME_FIRST = re.compile(  # "SURNAME, GIVEN NAME"; a candidate pattern, not a masking rule
    rf"\b{CAPS_WORD}(?:\s+{CAPS_WORD})*,\s+{CAPS_WORD}(?:\s+{CAPS_WORD})*\b")
CANDIDATE_RUNS = [
    re.compile(rf"\b{TITLE_WORD}(?:\s+(?:{PARTICLE}\s+)?(?:{TITLE_WORD}|{INITIAL})){{1,4}}"),
    re.compile(rf"\b{CAPS_WORD}(?:\s+{CAPS_WORD}){{1,3}}\b"),
    re.compile(rf"\b{TITLE_WORD}\b"),
    re.compile(rf"\b{CAPS_WORD}\b"),  # a lone upper-case word, e.g. a surname after an initial
    SURNAME_FIRST,
]
WORDS = re.compile(rf"[{UPPER}{LOWER}]{{2,}}")
MASK = "[NAME]"


def common_words(texts):
    """Lower-case words used anywhere in the texts."""
    return {w for t in texts for w in re.findall(rf"\b[{LOWER}][{LOWER}'-]+\b", t)}


def unknown(phrase, common):
    """Words of the phrase that never appear in lower case."""
    return [w for w in WORDS.findall(phrase) if w.lower() not in common]


def candidate_words(texts, common):
    """Capitalized, non-common words in the texts (case-folded to Title case), with counts."""
    counts = {}
    for text in texts:
        for pattern in CANDIDATE_RUNS:
            for match in pattern.finditer(text):
                for word in unknown(match.group(), common):
                    word = word.capitalize()
                    counts[word] = counts.get(word, 0) + 1
    return counts


def name_span_pattern(name_words):
    """Regex for runs of listed name words, joined by particles or initials, with suffixes."""
    forms = sorted({f for w in name_words for f in (w.capitalize(), w.upper())},
                   key=len, reverse=True)
    word = r"(?<!\w)(?:" + "|".join(map(re.escape, forms)) + r")(?!\w)"
    joiner = rf"(?:\s+(?:{PARTICLE}|{INITIAL}))*\s+"
    return re.compile(rf"{word}(?:{joiner}{word})*(?:\s+(?:Jr\.|JR\.|Jr|III|II)(?!\w))?")


def mask_names(text, name_pattern, common):
    """Text with personal names replaced by [NAME], and the number of replacements.

    Two rules, applied in order: a title followed by a capitalized run with a non-common word
    (the title is kept), and any run of reviewed name words in Title or upper case.
    """
    count = 0

    def titled(match):
        nonlocal count
        if not unknown(match.group("name"), common):
            return match.group()
        count += 1
        return f"{match.group('title')} {MASK}"

    text = HONORIFIC.sub(titled, text)
    text, n = name_pattern.subn(MASK, text)
    return text, count + n


# Text for features ---------------------------------------------------------------------------
# Applied to the de-identified captions before caption features are measured. Removes text that
# the extraction captured with the caption (a repeated copy of the caption, a page-suggestion
# block, a page credit) and evens out formatting (letter-spaced headings, links).

SPACED_LETTERS = re.compile(r"(?<!\S)(?:[A-Za-z] ){3,}[A-Za-z](?!\S)")  # "A D V I S O R Y"
LINK = re.compile(r"https?://\S+|www\.\S+|(?<![\w@./])[a-z0-9-]+(?:\.[a-z0-9-]+)*\."
                  r"(?:com|edu|net|org|gov|io)(?:\.ph)?(?:/\S*)?(?![\w.])")
LINK_TOKEN = "[LINK]"
REPEAT_MIN = 30  # characters: an opening this long that appears again marks a repeated caption
SUGGESTION = re.compile(r"(?:[A-Z][\w.']*\s+)+· ")  # "Page Name · Tagline ... · Follow"


def cut_repeat(text, min_len=REPEAT_MIN):
    """Text up to where its opening appears again (a second copy of the caption); and whether
    a copy was removed."""
    for length in range(min(len(text) // 2, 200), min_len - 1, -1):
        again = text.find(text[:length], length)
        if again != -1:
            return text[:again].rstrip(), True
    return text, False


def cut_suggestions(text):
    """Text before a page-suggestion block ("Page · Tagline ... · Follow"), if there is one."""
    if "· Follow" not in text:
        return text, False
    match = SUGGESTION.search(text)
    return (text[:match.start()].rstrip(), True) if match else (text, False)


def cut_page_credit(text, pages):
    """Text without a closing page credit ("... Page Name ·"); returns the credited page or None.
    Only names found in the data's page-name columns are removed."""
    body = text.rstrip()
    if not body.endswith("·"):
        return text, None
    body = body[:-1].rstrip()
    for page in sorted(pages, key=len, reverse=True):
        if body.endswith(page):
            return body[:-len(page)].rstrip(), page
    return text, None


def feature_text(text, pages):
    """Caption text for features, and what was changed.

    Order: page credit (it closes the second copy of a repeated caption, so it is read first),
    repeated copy, page-suggestion block, letter-spaced headings, links.
    """
    text, credit = cut_page_credit(text, pages)
    text, repeated = cut_repeat(text)
    text, suggestion = cut_suggestions(text)
    spaced = len(SPACED_LETTERS.findall(text))
    text = SPACED_LETTERS.sub(lambda m: m.group().replace(" ", ""), text)
    links = len(LINK.findall(text))
    text = re.sub(r"\s+", " ", LINK.sub(LINK_TOKEN, text)).strip()
    return text, {"repeat_removed": repeated, "suggestion_removed": suggestion,
                  "credited_page": credit, "spaced_headings": spaced, "links": links}
