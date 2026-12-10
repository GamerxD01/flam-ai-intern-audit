#!/usr/bin/env python3
"""Part B: capacity reconciliation for FLM-4B-Instruct on one L4.

Every number in partB/ANSWERS.md is printed by this script, from two inputs:
the constants below (copied from bench/model_spec.md) and bench/bench_log.csv.

    python partB/capacity.py --log "$STARTER_KIT/bench/bench_log.csv"
"""

import argparse
import csv
import math
import os
import sys

# ---- bench/model_spec.md -------------------------------------------------
PARAMS = 4.2e9
LAYERS = 28
KV_HEADS = 8
HEAD_DIM = 128
WEIGHT_BYTES_PER_PARAM = 2  # fp16
KV_BYTES_PER_ELEM = 2  # fp16
GPU_MEM_GB = 24  # "NVIDIA L4 (24 GB)"
GPU_MEM_UTIL = 0.92
OVERHEAD_GB = 1.6  # non-KV runtime overhead
MAX_MODEL_LEN = 4096
PEAK_BW_GBS = 300
PEAK_FP16_TFLOPS = 121


def kv_bytes_per_token(kv_bytes_per_elem=KV_BYTES_PER_ELEM):
    # K and V, for every layer, for every KV head (GQA: 8, not 24 Q heads)
    return 2 * LAYERS * KV_HEADS * HEAD_DIM * kv_bytes_per_elem


def kv_budget_bytes(gb=1e9):
    """Bytes left for the KV cache. gb=1e9 (decimal GB) or 2**30 (GiB)."""
    total = GPU_MEM_GB * gb * GPU_MEM_UTIL
    weights = PARAMS * WEIGHT_BYTES_PER_PARAM
    overhead = OVERHEAD_GB * gb
    return total - weights - overhead


def kv_token_capacity(gb=1e9, kv_bytes_per_elem=KV_BYTES_PER_ELEM):
    return kv_budget_bytes(gb) / kv_bytes_per_token(kv_bytes_per_elem)


def max_concurrent_seqs(seq_len=MAX_MODEL_LEN, gb=1e9, kv_bytes_per_elem=KV_BYTES_PER_ELEM):
    return kv_token_capacity(gb, kv_bytes_per_elem) / seq_len


def load_log(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = []
        for r in csv.DictReader(f):
            rows.append({k.strip(): float(v) for k, v in r.items()})
    return rows


def derive(row, cap_tokens):
    n = row["num_requests"]
    p, g, wall = row["prompt_len"], row["gen_len"], row["wall_clock_s"]
    seq = p + g
    cap_seqs = math.floor(cap_tokens / seq)
    return {
        # what the harness counter actually is: (prompt + generated) / wall
        "implied_total_tok_s": n * seq / wall,
        # goodput, way 1: generated tokens / wall clock
        "goodput_wall": n * g / wall,
        # goodput, way 2: rescale the harness counter by the generated share
        "goodput_from_reported": row["reported_tok_s"] * g / seq,
        # upper bound on decode rate while every sequence is decoding
        "decode_rate_from_itl": n * 1000.0 / row["itl_ms_p50"],
        "pred_kv_util": n * seq / cap_tokens,
        "pred_preempted": max(0, int(n) - cap_seqs),
    }


def decode_step_bytes(row, kv_bytes_tok):
    """Bytes read from HBM per decode step: all weights + every live KV entry.

    Mean context during decode is prompt + gen/2.
    """
    ctx = row["prompt_len"] + row["gen_len"] / 2
    return PARAMS * WEIGHT_BYTES_PER_PARAM + row["num_requests"] * ctx * kv_bytes_tok


def fit_effective_bw(rows, kv_bytes_tok):
    """Least squares through the origin: itl_s = bytes / BW_eff."""
    xs = [decode_step_bytes(r, kv_bytes_tok) for r in rows]
    ys = [r["itl_ms_p50"] / 1000.0 for r in rows]
    slope = sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)
    return 1.0 / slope  # bytes per second


def main(argv=None):
    ap = argparse.ArgumentParser()
    default_log = os.path.join(os.environ.get("STARTER_KIT", "starter_kit"), "bench", "bench_log.csv")
    ap.add_argument("--log", default=default_log)
    args = ap.parse_args(argv)

    kvb = kv_bytes_per_token()
    print("## B1 (a) KV cache bytes per token")
    print(f"2 (K,V) x {LAYERS} layers x {KV_HEADS} KV heads x {HEAD_DIM} head_dim x {KV_BYTES_PER_ELEM} B = "
          f"{kvb:,} B = {kvb / 1024:.0f} KiB per token")
    print()
    print("## B1 (b) concurrent 4096-token sequences")
    for label, gb in (("GB = 1e9 B", 1e9), ("GiB = 2^30 B", 2**30)):
        budget = kv_budget_bytes(gb)
        toks = kv_token_capacity(gb)
        print(f"[{label}] {GPU_MEM_GB} x {GPU_MEM_UTIL} - weights {PARAMS * 2 / gb:.2f} - overhead {OVERHEAD_GB}"
              f" = {budget / gb:.2f} for KV -> {toks:,.0f} tokens -> {toks / MAX_MODEL_LEN:.2f} sequences")
    print()

    rows = load_log(args.log)
    cap_tokens = kv_token_capacity(1e9)
    print("## Per-row reconciliation (KV capacity in decimal GB)")
    hdr = ("bs", "prompt", "gen", "wall_s", "reported", "implied(p+g)/wall", "goodput(g/wall)",
           "goodput(reported*g/(p+g))", "decode_rate(n/ITL)", "kv_util log", "kv_util pred",
           "preempt log", "preempt pred")
    print("| " + " | ".join(hdr) + " |")
    print("|" + "---|" * len(hdr))
    for r in rows:
        d = derive(r, cap_tokens)
        print(f"| {r['batch_size']:.0f} | {r['prompt_len']:.0f} | {r['gen_len']:.0f} | {r['wall_clock_s']:.2f} "
              f"| {r['reported_tok_s']:.1f} | {d['implied_total_tok_s']:.1f} | {d['goodput_wall']:.1f} "
              f"| {d['goodput_from_reported']:.1f} | {d['decode_rate_from_itl']:.1f} "
              f"| {r['kv_cache_util']:.2f} | {d['pred_kv_util']:.2f} "
              f"| {r['preempted_seqs']:.0f} | {d['pred_preempted']} |")
    print()

    clean = [r for r in rows if r["preempted_seqs"] == 0]
    bw = fit_effective_bw(clean, kvb)
    print("## Decode roofline check (rows with no preemption)")
    print(f"fitted effective bandwidth = {bw / 1e9:.0f} GB/s ({bw / 1e9 / PEAK_BW_GBS:.0%} of {PEAK_BW_GBS} GB/s peak)")
    print("| bs | prompt | bytes/step GB | ITL pred ms | ITL log ms | error |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        b = decode_step_bytes(r, kvb)
        pred = b / bw * 1000
        print(f"| {r['batch_size']:.0f} | {r['prompt_len']:.0f} | {b / 1e9:.2f} | {pred:.1f} "
              f"| {r['itl_ms_p50']:.1f} | {(pred - r['itl_ms_p50']) / r['itl_ms_p50']:+.1%} |")
    print()
    seqs_cap = math.floor(max_concurrent_seqs())
    capped = PARAMS * 2 + seqs_cap * (3584 + 256) * kvb
    print(f"If only {seqs_cap} long sequences can decode at once, predicted ITL = {capped / bw * 1000:.1f} ms "
          f"(log: bs32 {[r for r in rows if r['prompt_len'] == 3584 and r['batch_size'] == 32][0]['itl_ms_p50']} ms, "
          f"bs48 {[r for r in rows if r['prompt_len'] == 3584 and r['batch_size'] == 48][0]['itl_ms_p50']} ms)")
    print()

    print("## B2 proposal checks")
    long_rows = {int(r["batch_size"]): r for r in rows if r["prompt_len"] == 3584}
    b24 = long_rows[24]
    two_waves_wall = 2 * b24["wall_clock_s"]
    print(f"max_num_seqs=24, batch 48 as two clean waves: wall ~ 2 x {b24['wall_clock_s']} = {two_waves_wall:.1f} s "
          f"-> goodput {48 * 512 / two_waves_wall:.1f} tok/s vs logged {48 * 512 / long_rows[48]['wall_clock_s']:.1f}")
    fp8_seqs = max_concurrent_seqs(kv_bytes_per_elem=1)
    print(f"fp8 KV cache: {kv_bytes_per_token(1):,} B/token -> {fp8_seqs:.1f} concurrent 4096-token sequences")
    fp8_step = PARAMS * 2 + 48 * (3584 + 256) * kv_bytes_per_token(1)
    itl48 = fp8_step / bw
    print(f"fp8 KV, batch 48 decode step reads {fp8_step / 1e9:.2f} GB -> predicted ITL {itl48 * 1000:.0f} ms "
          f"-> decode rate {48 / itl48:.0f} tok/s (fp16 batch 24 logged: {24 * 1000 / b24['itl_ms_p50']:.0f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
