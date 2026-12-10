#!/usr/bin/env python3
"""A3: corrected cross-language comparison on a parallel corpus.

    python partA/analysis.py --data partA/data --tokenizer gpt2 --tokenizer o200k_base \\
        --tokenizer hf:google/muril-base-cased --tokenizer hf:sarvamai/sarvam-1

For every (tokenizer, language) it reports tokens per whitespace word, per grapheme,
per UTF-8 byte and per parallel sentence, plus the number that should drive cost:

    premium(lang) = total tokens for the N parallel sentences in lang
                    / total tokens for the same N sentences in English

with a 95% bootstrap interval (resampling sentences, paired across languages).
The per-word and per-grapheme columns are printed as ratios to English too, so the
distortion each denominator adds is visible next to the premium.
"""

import argparse
import csv
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tok_registry  # noqa: E402
import units  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def per_sentence_tokens(lines, encode):
    return [len(encode(l)) for l in lines]


def premium_ci(lang_toks, ref_toks, n_boot=2000, seed=0):
    """Paired bootstrap over sentences for sum(lang)/sum(ref)."""
    assert len(lang_toks) == len(ref_toks)
    rng = random.Random(seed)
    n = len(ref_toks)
    point = sum(lang_toks) / sum(ref_toks)
    boots = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        boots.append(sum(lang_toks[i] for i in idx) / sum(ref_toks[i] for i in idx))
    boots.sort()
    return point, boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]


def analyze(corpora, encode, ref="eng"):
    """corpora: {lang: [sentences]} with line i parallel across languages."""
    toks = {lang: per_sentence_tokens(lines, encode) for lang, lines in corpora.items()}
    rows = []
    ref_c = units.corpus_counts(corpora[ref], encode)
    for lang, lines in corpora.items():
        c = units.corpus_counts(lines, encode)
        p, lo, hi = premium_ci(toks[lang], toks[ref])
        rows.append({
            "lang": lang,
            "tokens": c["tokens"],
            "tok_per_word": c["tokens"] / c["words"],
            "tok_per_grapheme": c["tokens"] / c["graphemes"],
            "tok_per_byte": c["tokens"] / c["bytes"],
            "tok_per_sentence": c["tokens"] / c["sentences"],
            "word_ratio_vs_ref": (c["tokens"] / c["words"]) / (ref_c["tokens"] / ref_c["words"]),
            "grapheme_ratio_vs_ref": (c["tokens"] / c["graphemes"]) / (ref_c["tokens"] / ref_c["graphemes"]),
            "premium": p,
            "premium_lo": lo,
            "premium_hi": hi,
        })
    return rows


def load_corpora(data_dir, langs):
    corpora = {lang: units.read_lines(os.path.join(data_dir, f"{lang}.txt")) for lang in langs}
    sizes = {k: len(v) for k, v in corpora.items()}
    if len(set(sizes.values())) != 1:
        raise SystemExit(f"not parallel: {sizes}")
    return corpora


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(HERE, "data"))
    ap.add_argument("--langs", default="eng,hin,kan,tam,tel,mal,ben,mar")
    ap.add_argument("--tokenizer", action="append")
    ap.add_argument("--csv", default=os.path.join(HERE, "results", "a3_results.csv"))
    args = ap.parse_args(argv)

    corpora = load_corpora(args.data, args.langs.split(","))
    os.makedirs(os.path.dirname(args.csv), exist_ok=True)
    all_rows = []
    for spec in args.tokenizer or ["gpt2"]:
        rows = analyze(corpora, tok_registry.load(spec))
        print(f"## tokenizer = {spec}  (N = {len(corpora['eng'])} parallel sentences)")
        print("| lang | tok/word | tok/grapheme | tok/byte | tok/sentence | per-word ratio vs eng "
              "| per-grapheme ratio vs eng | **premium vs eng [95% CI]** |")
        print("|---|---|---|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['lang']} | {r['tok_per_word']:.2f} | {r['tok_per_grapheme']:.3f} | {r['tok_per_byte']:.3f} "
                  f"| {r['tok_per_sentence']:.1f} | {r['word_ratio_vs_ref']:.2f} | {r['grapheme_ratio_vs_ref']:.2f} "
                  f"| **{r['premium']:.2f}** [{r['premium_lo']:.2f}, {r['premium_hi']:.2f}] |")
            all_rows.append({"tokenizer": spec, **r})
        print()
    with open(args.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        w.writeheader()
        w.writerows(all_rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
