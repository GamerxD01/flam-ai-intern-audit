import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import capacity as c  # noqa: E402

LOG = os.path.join(os.environ.get("STARTER_KIT", "starter_kit"), "bench", "bench_log.csv")
needs_log = pytest.mark.skipif(not os.path.exists(LOG), reason="set STARTER_KIT to the starter kit folder")


def test_kv_bytes_per_token_exact():
    assert c.kv_bytes_per_token() == 114_688  # 2*28*8*128*2
    assert c.kv_bytes_per_token(1) == 57_344  # fp8 KV halves it


def test_concurrency_decimal_gb():
    assert c.kv_budget_bytes(1e9) == pytest.approx(12.08e9)
    assert int(c.max_concurrent_seqs()) == 25


@needs_log
def test_reported_counter_is_prompt_plus_gen_over_wall():
    for r in c.load_log(LOG):
        d = c.derive(r, c.kv_token_capacity())
        assert d["implied_total_tok_s"] == pytest.approx(r["reported_tok_s"], rel=2e-3)


@needs_log
def test_two_goodput_methods_agree_for_b24_long():
    row = [r for r in c.load_log(LOG) if r["batch_size"] == 24][0]
    d = c.derive(row, c.kv_token_capacity())
    assert d["goodput_wall"] == pytest.approx(200.9, abs=0.1)
    assert d["goodput_from_reported"] == pytest.approx(d["goodput_wall"], rel=1e-3)


@needs_log
def test_capacity_predicts_logged_kv_util_and_preemptions():
    for r in c.load_log(LOG):
        d = c.derive(r, c.kv_token_capacity())
        assert d["pred_preempted"] == r["preempted_seqs"]
        if r["preempted_seqs"] == 0:
            assert d["pred_kv_util"] == pytest.approx(r["kv_cache_util"], abs=0.006)


@needs_log
def test_roofline_fits_unpreempted_rows_within_3pct():
    rows = c.load_log(LOG)
    clean = [r for r in rows if r["preempted_seqs"] == 0]
    bw = c.fit_effective_bw(clean, c.kv_bytes_per_token())
    for r in clean:
        pred_ms = c.decode_step_bytes(r, c.kv_bytes_per_token()) / bw * 1000
        assert abs(pred_ms - r["itl_ms_p50"]) / r["itl_ms_p50"] < 0.03
