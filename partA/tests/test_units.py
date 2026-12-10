import importlib.util
import os
import sys

import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
import analysis  # noqa: E402
import tok_registry  # noqa: E402
import units  # noqa: E402

KIT = os.environ.get("STARTER_KIT", "starter_kit")
needs_kit = pytest.mark.skipif(not os.path.exists(os.path.join(KIT, "fertility.py")),
                               reason="set STARTER_KIT to the starter kit folder")
BYTES = tok_registry.load("bytes")


def test_double_space_is_a_word_in_v0_only():
    line = "Please keep the books  in the cupboard."
    assert len(units.words_v0(line)) == 8  # includes ''
    assert len(units.words(line)) == 7


def test_graphemes_vs_codepoints_devanagari():
    word = "किताबें"  # कि ता बें -> 3 clusters, 7 code points
    assert units.codepoints(word) == 7
    assert units.graphemes(word) == 3
    assert units.utf8_bytes(word) == 21  # Devanagari is 3 bytes per code point
    assert units.graphemes("books") == units.codepoints("books") == units.utf8_bytes("books") == 5


def test_macro_vs_micro_average_differ_when_lengths_differ():
    lines = ["a", "bb bb bb bb"]
    enc = lambda s: s.replace(" ", "")  # 1 token per non-space char
    macro, _ = units.analyze_v0(lines, enc, lowercase=False)
    micro, _ = units.analyze_v0(lines, enc, lowercase=False, average="micro")
    assert macro == pytest.approx((1 / 1 + 8 / 4) / 2)
    assert micro == pytest.approx(9 / 5)


@needs_kit
def test_analyze_v0_matches_original_script():
    """Our switchable re-implementation equals the untouched v0 analyze() (offline, bytes tokenizer)."""
    spec = importlib.util.spec_from_file_location("fertility_v0", os.path.join(KIT, "fertility.py"))
    v0 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v0)
    for name in ("eng_sample.txt", "hin_sample.txt"):
        path = os.path.join(KIT, "corpus_sample", name)
        orig = v0.analyze(v0.read_lines(path), BYTES)
        ours = units.analyze_v0(units.read_lines(path), BYTES)
        assert ours == pytest.approx(orig, rel=1e-12)


@needs_kit
def test_nfc_is_a_no_op_on_the_samples():
    for name in ("eng_sample.txt", "hin_sample.txt"):
        path = os.path.join(KIT, "corpus_sample", name)
        assert units.read_lines(path, nfc=True) == units.read_lines(path, nfc=False)


@needs_kit
def test_report_root_cause_claim_is_false_on_its_own_data():
    """REPORT_v0: 'Hindi simply has more Unicode characters per word'. It has fewer."""
    def per_word(name, unit):
        lines = units.read_lines(os.path.join(KIT, "corpus_sample", name))
        return sum(unit(l) for l in lines) / sum(len(units.words(l)) for l in lines)

    assert per_word("hin_sample.txt", units.codepoints) < per_word("eng_sample.txt", units.codepoints)
    assert per_word("hin_sample.txt", units.graphemes) < per_word("eng_sample.txt", units.graphemes)
    assert per_word("hin_sample.txt", units.utf8_bytes) > 2 * per_word("eng_sample.txt", units.utf8_bytes)


def test_premium_ci_brackets_point_and_is_paired():
    ref = [10, 20, 30, 40]
    lang = [20, 40, 60, 80]  # exactly 2x per sentence -> CI collapses to 2.0
    p, lo, hi = analysis.premium_ci(lang, ref, n_boot=200)
    assert p == lo == hi == pytest.approx(2.0)


def test_analysis_rows_on_toy_parallel_corpus():
    corpora = {"eng": ["ab cd", "ef"], "hin": ["अब", "कद एफ"]}
    rows = {r["lang"]: r for r in analysis.analyze(corpora, BYTES)}
    assert rows["eng"]["premium"] == 1.0
    assert rows["hin"]["premium"] == pytest.approx((6 + 13) / (5 + 2))  # 2 and 4 Devanagari code points x 3 bytes, +1 space


def test_per_word_ratio_is_premium_times_word_count_ratio():
    """The per-word distortion depends only on the corpus word counts, never on the tokenizer."""
    corpora = {"eng": ["one two three", "four five"], "kan": ["onetwothree", "fourfive"]}
    for spec in ("bytes", "chars"):
        rows = {r["lang"]: r for r in analysis.analyze(corpora, tok_registry.load(spec))}
        assert rows["kan"]["word_ratio_vs_ref"] == pytest.approx(rows["kan"]["premium"] * 5 / 2)
