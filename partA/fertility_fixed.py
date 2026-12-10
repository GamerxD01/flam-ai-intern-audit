#!/usr/bin/env python3
"""fertility_fixed.py: drop-in replacement for starter_kit/fertility.py (v0).

Same CLI. What changed, and why (each one is measured in partA/A2_AUDIT.md):
  * no lowercasing: we serve the text as users write it, and lower() only ever
    touched the English side (F2)
  * whitespace words via split(), so a double space is not a word (F1)
  * corpus totals (sum tokens / sum units), not a mean of per-line ratios that
    lets one short line count as much as a long one (F3)
  * per-grapheme and per-byte columns next to per-word; "char" was code points,
    which splits one Devanagari letter into 2-3 "chars" (F4)
  * a cross-language ratio is printed only with --parallel (line i is the same
    sentence in every corpus): tokens for the same content vs the first corpus.
    That is the comparison that holds content constant (F5, the conceptual one).
    Equal line counts are not enough: the v0 sample corpora both have 10 lines
    and are not translations of each other.
Kept from v0: NFC normalization and blank-line skipping (both harmless, see H1).
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tok_registry  # noqa: E402
import units  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", action="append", required=True, metavar="LANG=PATH")
    ap.add_argument("--tokenizer", default="gpt2")
    ap.add_argument("--parallel", action="store_true", help="corpora are line-aligned translations")
    args = ap.parse_args(argv)
    encode = tok_registry.load(args.tokenizer)

    corpora = {}
    for spec in args.corpus:
        lang, path = spec.split("=", 1)
        corpora[lang] = units.read_lines(path)
    counts = {lang: units.corpus_counts(lines, encode) for lang, lines in corpora.items()}

    print(f"tokenizer: {args.tokenizer}")
    print(f"{'lang':<6}{'sents':>7}{'tok/word':>10}{'tok/graph':>11}{'tok/byte':>10}{'tok/sent':>10}")
    for lang, c in counts.items():
        print(f"{lang:<6}{c['sentences']:>7}{c['tokens'] / c['words']:>10.2f}{c['tokens'] / c['graphemes']:>11.3f}"
              f"{c['tokens'] / c['bytes']:>10.3f}{c['tokens'] / c['sentences']:>10.1f}")

    langs = list(counts)
    sizes = {c["sentences"] for c in counts.values()}
    print()
    if len(langs) >= 2 and args.parallel:
        if len(sizes) != 1:
            raise SystemExit(f"--parallel given but line counts differ: {sizes}")
        base = langs[0]
        for lang in langs[1:]:
            print(f"{lang}: {counts[lang]['tokens'] / counts[base]['tokens']:.2f}x the tokens of {base} "
                  f"for the same sentences")
    elif len(langs) >= 2:
        print("No --parallel flag: no cross-language cost ratio is printed, because per-word and "
              "per-character ratios do not hold content constant.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
