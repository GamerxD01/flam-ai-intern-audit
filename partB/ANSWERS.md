# Part B — Capacity reconciliation

Every number below is printed by `python partB/capacity.py --log $STARTER_KIT/bench/bench_log.csv`
(full output in `capacity_output.md`) and pinned by `partB/tests/test_capacity.py`.

## B1. KV cache and concurrency

**(a) KV bytes per token, exact.**
`2 (K and V) × 28 layers × 8 KV heads × 128 head_dim × 2 bytes (fp16) = 114,688 B = 112 KiB`.
GQA matters: using the 24 query heads instead of the 8 KV heads would overstate this 3×.

**(b) Concurrent 4096-token sequences.**

| step | value |
|---|---|
| usable memory | 24 GB × 0.92 = 22.08 GB |
| weights | 4.2e9 × 2 B = 8.40 GB |
| non-KV overhead | 1.6 GB |
| KV budget | 22.08 − 8.40 − 1.6 = **12.08 GB** |
| KV tokens | 12.08e9 / 114,688 = **105,329 tokens** |
| 4096-token sequences | 105,329 / 4096 = **25.7 → 25 concurrent** |

If "24 GB" is read as GiB the answer is 28.9 sequences. The log settles it (below): decimal GB matches every row, GiB does not.

**Check against the log.** Predicted KV utilisation `= num_requests × (prompt_len + gen_len) / 105,329`:

| row | predicted util | logged `kv_cache_util` | predicted preempted (n − 25) | logged `preempted_seqs` |
|---|---|---|---|---|
| bs 16, prompt 3584 | 0.62 | 0.62 | 0 | 0 |
| bs 24, prompt 3584 | 0.93 | 0.93 | 0 | 0 |
| bs 32, prompt 3584 | 1.24 (> 1) | 0.97 (saturated) | 7 | 7 |
| bs 48, prompt 3584 | 1.87 (> 1) | 0.97 (saturated) | 23 | 23 |
| bs 64, prompt 512 | 0.47 | 0.47 | 0 | 0 |

All 11 unpreempted rows match to ±0.005, and both preemption counts match exactly. With the GiB reading, bs 32 would show 32 − 28 = 4 preemptions, not 7.
Caveat I'd raise in the defense: "preempted = n − 25" is a steady-state picture. The real scheduler admits about 29 prompts (105,329 / 3584), then preempts as they grow. The match on the end-state count is the evidence, not a claim about the exact order of events.

## B2. The long-context anomaly

**What:** at prompt 3584, throughput rises with batch up to 24 and then **falls**: goodput goes 200.9 → 173.0 → 162.3 tok/s at bs 24 → 32 → 48, while wall clock jumps 61 s → 95 s → 151 s.

**Mechanism: the KV cache runs out at about 25 sequences, and the scheduler preempts the rest.** Evidence, row by row:
- `kv_cache_util` saturates at 0.97 for bs 32 and 48, and `preempted_seqs` = 7 and 23 = n − 25 exactly (B1).
- `itl_ms_p50` stops growing: 101.8 ms (bs 32) and 100.0 ms (bs 48). A decode-roofline model fitted on the 11 clean rows (bytes per step = weights + live KV, effective bandwidth 196 GB/s = 65% of peak, every clean row within ±2.2%) predicts 115 ms and 151 ms if all 32 or 48 sequences were decoding together, and **99.2 ms if only 25 are**. The logged ITL is the 25-sequence value. So the extra requests are not in the batch at all.
- `ttft_ms_p50` jumps from ~500 ms to 637 and 955 ms, and wall clock more than doubles. Preempted sequences wait for a second wave, and under vLLM's default recompute preemption their prefill (3584 tokens each) is done again. That is pure wasted compute.
- bs 32 ≈ one wave of 25 (~61 s, like bs 24) plus a wave of 7 (~36 s, like bs 8) ≈ 97 s vs 94.7 s logged. bs 48 would be ~122 s as two clean waves but took 151 s: about 29 s is lost to recompute and repeated preemption.

**Proposed change and predicted effect (primary): cap `max_num_seqs` at 24 for the long-context pool.** Requests beyond 24 then queue instead of being admitted and preempted. Prediction for the bs 48 load: two clean waves of 24 → wall ≈ 2 × 61.16 = **122 s instead of 151 s**, goodput **≈ 201 tok/s instead of 162 (+24%)**, and `preempted_seqs` = 0. The cost is a higher TTFT for the second wave, which they already have today (955 ms p50).

**Bigger lever (needs a quality check first):** an fp8 KV cache halves bytes per token to 57,344, so capacity becomes **51 sequences**. The roofline model then predicts bs 48 decodes at ~97 ms per step, about **495 tok/s decode rate vs 250 for fp16 bs 24**. That is a prediction from the fitted model, not a measurement. It also assumes fp8 KV does not hurt output quality, which would need its own eval.

## B3. What REPORT_v0 Section 2 misread

**The column:** `reported_tok_s` counts **prompt + generated tokens / wall clock**, not generated tokens. Proof: `num_requests × (prompt_len + gen_len) / wall_clock_s` reproduces `reported_tok_s` on all 13 rows to within 0.1 tok/s (test `test_reported_counter_is_prompt_plus_gen_over_wall`).

So "long prompts give better throughput" is an artefact. A 3584-token prompt adds 3584 "tokens" to the counter for one prefill. Measured in generated tokens, at bs 16 long prompts give **163.9 tok/s vs 294.5 tok/s** for short ones: 44% worse, not 48% better.

**Honest goodput of the bs 24, prompt 3584 row = 200.9 tok/s**, two independent ways:
1. From the wall clock: `24 × 512 / 61.16 s = 200.9 tok/s`.
2. From the harness counter: `1607.4 × 512 / (3584 + 512) = 200.9 tok/s`.
Cross-check from a third column: `24 / 96.07 ms ITL = 249.8 tok/s`. This is the decode-only rate. It is higher because it excludes prefill time, which is about 12 s of the 61 s run.

**Batch 48 ≈ 3200 tok/s** came from scaling that 1600 linearly with batch. The log already has the bs 48 row: 1298.5 on the same inflated counter, and **162.3 tok/s goodput**. Batch is capped by KV memory at 25, so linear scaling breaks exactly where they planned to use it.

**What the report should have said:** "On one L4, FLM-4B serves about 750 generated tok/s for short requests (512 in / 256 out, bs 64) and about 200 generated tok/s for long ones (3584 in / 512 out, bs 24). Long-context concurrency is capped at about 25 sequences by KV memory; above that, throughput drops and latency doubles. Plan capacity in generated tokens per second, per prompt-length bucket. Report prompt tokens separately as prefill load."

## B4. Counter to confirm the B2 mechanism

Pull vLLM's **`vllm:num_preemptions_total`** (the Prometheus counter of scheduler preemptions) across each run. I expect it to stay at **0 for every row up to bs 24**, and to rise by **at least 7 during the bs 32 run and at least 23 during the bs 48 run**. It can be higher than `preempted_seqs`, since that column counts sequences preempted *at least once*, while the counter counts events. At the same time, `vllm:num_requests_running` should plateau at about 25 with `vllm:gpu_cache_usage_perc` at about 0.97. If preemptions stayed at 0 while throughput still fell, my mechanism would be wrong, and I would look at prefill/decode interference instead.
