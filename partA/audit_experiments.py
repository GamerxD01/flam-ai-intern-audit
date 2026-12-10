#!/usr/bin/env python3
"""A2: isolate each suspected flaw in fertility.py v0, one switch at a time.

    python partA/audit_experiments.py --kit "$STARTER_KIT" --tokenizer gpt2

Step 0 is a gate: with every switch at its v0 default, this must print the
REPORT_v0 numbers (eng 1.27 / 0.226, hin 7.45 / 1.579 for gpt2). If it does
not, nothing after it counts as evidence. With --check-original it also runs
the untouched fertility.py and compares.

Tokenizer-free facts (word counts, graphemes, NFC, lowercasing) are printed
first; they need no vocab download.
"""

import argparse
import os
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tok_registry  # noqa: E402
import units  # noqa: E402


def corpus_paths(kit):
    return {
        "eng": os.path.join(kit, "corpus_sample", "eng_sample.txt"),
        "hin": os.path.join(kit, "corpus_sample", "hin_sample.txt"),
    }


def tokenizer_free_facts(paths):
    print("## Tokenizer-free facts about the sample corpora")
    print("| lang | lines | words split(' ') | words split() | codepoints | graphemes | bytes | "
          "codepoints/word | graphemes/word | lines changed by lower() | lines with '  ' | NFC changes |")
    print("|" + "---|" * 12)
    for lang, p in paths.items():
        raw = [l.strip() for l in open(p, encoding="utf-8") if l.strip()]
        lines = units.read_lines(p)
        w0 = sum(len(units.words_v0(l)) for l in lines)
        w = sum(len(units.words(l)) for l in lines)
        cp = sum(units.codepoints(l) for l in lines)
        g = sum(units.graphemes(l) for l in lines)
        b = sum(units.utf8_bytes(l) for l in lines)
        lowered = sum(l.lower() != l for l in lines)
        dbl = sum("  " in l for l in lines)
        nfc = sum(unicodedata.normalize("NFC", l) != l for l in raw)
        print(f"| {lang} | {len(lines)} | {w0} | {w} | {cp} | {g} | {b} | {cp / w:.2f} | {g / w:.2f} "
              f"| {lowered} | {dbl} | {nfc} |")
    print()


def ratio_line(res):
    return res["hin"][0] / res["eng"][0], res["hin"][1] / res["eng"][1]


def run(paths, encode, **switches):
    nfc = switches.pop("nfc", True)
    res = {}
    for lang, p in paths.items():
        res[lang] = units.analyze_v0(units.read_lines(p, nfc=nfc), encode, **switches)
    return res


EXPERIMENTS = [
    # (id, description, switches)
    ("v0", "all switches at v0 defaults (gate: must match REPORT_v0)", {}),
    ("F1", "split() instead of split(' ') [double spaces counted as words]", {"split": "whitespace"}),
    ("F2", "no lowercasing [v0 lowercases; production text is not lowercased]", {"lowercase": False}),
    ("F3", "ratio of totals instead of mean of per-line ratios", {"average": "micro"}),
    ("H1", "NFC normalization off [suspicious-looking but harmless]", {"nfc": False}),
    ("ALL", "F1+F2+F3 together", {"split": "whitespace", "lowercase": False, "average": "micro"}),
]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", default=os.environ.get("STARTER_KIT", "starter_kit"))
    ap.add_argument("--tokenizer", action="append", help="repeatable; default: gpt2")
    ap.add_argument("--check-original", action="store_true",
                    help="also run the untouched starter_kit/fertility.py and print its output")
    args = ap.parse_args(argv)
    paths = corpus_paths(args.kit)

    tokenizer_free_facts(paths)

    for spec in args.tokenizer or ["gpt2"]:
        encode = tok_registry.load(spec)
        print(f"## Ablations, tokenizer = {spec}")
        print("| exp | change | eng tok/word | eng tok/char | hin tok/word | hin tok/char "
              "| hin/eng per word | hin/eng per char |")
        print("|---|---|---|---|---|---|---|---|")
        for eid, desc, sw in EXPERIMENTS:
            res = run(paths, encode, **dict(sw))
            rw, rc = ratio_line(res)
            print(f"| {eid} | {desc} | {res['eng'][0]:.3f} | {res['eng'][1]:.4f} | {res['hin'][0]:.3f} "
                  f"| {res['hin'][1]:.4f} | {rw:.3f} | {rc:.3f} |")
        print()
        if args.check_original and spec in tok_registry.TIKTOKEN | {"gpt2"}:
            script = os.path.join(args.kit, "fertility.py")
            out = subprocess.run(
                [sys.executable, "-I", script, "--corpus", f"eng={paths['eng']}",
                 "--corpus", f"hin={paths['hin']}", "--tokenizer", spec],
                capture_output=True, text=True, check=False)
            print("Original fertility.py output:")
            print("```")
            print(out.stdout.strip() or out.stderr.strip())
            print("```")
            print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
