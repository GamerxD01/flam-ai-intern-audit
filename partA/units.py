"""Text units used as fertility denominators, and the v0 / fixed analyzers.

Kept tokenizer-free so every denominator can be tested offline.
"""

import unicodedata

import regex  # third-party `regex`: supports \\X (extended grapheme clusters)

_GRAPHEME = regex.compile(r"\X")


def words_v0(line):
    """What fertility.py v0 does: split on a single ASCII space."""
    return line.split(" ")


def words(line):
    """Whitespace words: runs of any whitespace collapse, no empty strings."""
    return line.split()


def codepoints(line):
    return len(line)


def graphemes(line):
    """User-perceived characters (Unicode extended grapheme clusters, UAX #29)."""
    return len(_GRAPHEME.findall(line))


def utf8_bytes(line):
    return len(line.encode("utf-8"))


def read_lines(path, nfc=True):
    """Same reading rules as v0: strip, drop blank lines, optional NFC."""
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if nfc:
                line = unicodedata.normalize("NFC", line)
            out.append(line)
    return out


def analyze_v0(lines, encode, lowercase=True, split="space", average="macro"):
    """Faithful re-implementation of fertility.py v0 `analyze`, with one switch per suspected flaw.

    Defaults reproduce v0 exactly. Flip one switch at a time to isolate its effect.
    Returns (fertility tok/word, tok/char) like v0.
    """
    toks, wrds, chars = [], [], []
    for line in lines:
        if lowercase:
            line = line.lower()
        toks.append(len(encode(line)))
        wrds.append(len(words_v0(line) if split == "space" else words(line)))
        chars.append(codepoints(line))
    if average == "macro":  # v0: mean of per-line ratios
        n = len(lines)
        return (sum(t / w for t, w in zip(toks, wrds)) / n,
                sum(t / c for t, c in zip(toks, chars)) / n)
    # micro: ratio of corpus totals
    return sum(toks) / sum(wrds), sum(toks) / sum(chars)


def corpus_counts(lines, encode):
    """Corpus totals for the fixed analysis: no lowercasing, totals not per-line means."""
    return {
        "sentences": len(lines),
        "tokens": sum(len(encode(l)) for l in lines),
        "words": sum(len(words(l)) for l in lines),
        "graphemes": sum(graphemes(l) for l in lines),
        "codepoints": sum(codepoints(l) for l in lines),
        "bytes": sum(utf8_bytes(l) for l in lines),
    }
