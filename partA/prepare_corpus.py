#!/usr/bin/env python3
"""A1: build the eval corpus from FLORES-200 (devtest split, 1012 parallel sentences per language).

    python partA/prepare_corpus.py                      # downloads the official tarball
    python partA/prepare_corpus.py --flores-dir DIR     # or use an already-extracted flores200_dataset/

Writes partA/data/<lang>.txt (one sentence per line, line i is the same sentence in every
language) and partA/data/CORPUS_STATS.md. Preprocessing is deliberately minimal:
strip surrounding whitespace, NFC-normalize, and check the line counts line up.
"""

import argparse
import os
import sys
import tarfile
import tempfile
import unicodedata
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units  # noqa: E402

FLORES_URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
LANGS = {
    "eng": "eng_Latn",
    "hin": "hin_Deva",
    "kan": "kan_Knda",  # Dravidian
    "tam": "tam_Taml",  # Dravidian
    "tel": "tel_Telu",  # Dravidian
    "mal": "mal_Mlym",  # Dravidian
    "ben": "ben_Beng",  # Part C languages
    "mar": "mar_Deva",
}
HERE = os.path.dirname(os.path.abspath(__file__))


def fetch(dest):
    tgz = os.path.join(dest, "flores200_dataset.tar.gz")
    print(f"downloading {FLORES_URL} ...", file=sys.stderr)
    urllib.request.urlretrieve(FLORES_URL, tgz)
    with tarfile.open(tgz) as tf:
        tf.extractall(dest, filter="data")
    return os.path.join(dest, "flores200_dataset")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--flores-dir", help="extracted flores200_dataset/ folder")
    ap.add_argument("--split", default="devtest", choices=["dev", "devtest"])
    ap.add_argument("--out", default=os.path.join(HERE, "data"))
    args = ap.parse_args(argv)

    root = args.flores_dir or fetch(tempfile.mkdtemp(prefix="flores_"))
    os.makedirs(args.out, exist_ok=True)

    corpora = {}
    for short, code in LANGS.items():
        src = os.path.join(root, args.split, f"{code}.{args.split}")
        with open(src, encoding="utf-8") as f:
            lines = [unicodedata.normalize("NFC", l.strip()) for l in f]
        if any(not l for l in lines):
            raise SystemExit(f"{src}: blank line would break the alignment")
        corpora[short] = lines
        with open(os.path.join(args.out, f"{short}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    n = {len(v) for v in corpora.values()}
    if len(n) != 1:
        raise SystemExit(f"line counts differ across languages: { {k: len(v) for k, v in corpora.items()} }")

    stats = os.path.join(args.out, "CORPUS_STATS.md")
    with open(stats, "w", encoding="utf-8") as f:
        f.write(f"# FLORES-200 {args.split}: {n.pop()} parallel sentences per language\n\n")
        f.write("| lang | FLORES code | sentences | words | graphemes | codepoints | UTF-8 bytes "
                "| words/sent | graphemes/word | bytes/grapheme |\n")
        f.write("|" + "---|" * 10 + "\n")
        for short, lines in corpora.items():
            w = sum(len(units.words(l)) for l in lines)
            g = sum(units.graphemes(l) for l in lines)
            cp = sum(units.codepoints(l) for l in lines)
            b = sum(units.utf8_bytes(l) for l in lines)
            f.write(f"| {short} | {LANGS[short]} | {len(lines)} | {w} | {g} | {cp} | {b} "
                    f"| {w / len(lines):.1f} | {g / w:.2f} | {b / g:.2f} |\n")
    print(open(stats, encoding="utf-8").read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
