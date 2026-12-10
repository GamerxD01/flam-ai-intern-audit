# Lab notebook (chronological)

Format: hypothesis → experiment → result → revision. Times are UTC. Entries 1–20 were written during the first build session, which an AI agent ran (see AI_USAGE.md). Later entries come from my own re-derivations.

### 2026-12-10

**1. 19:17. Read the brief and the starter kit.** Plan: Part B first, since it is pure arithmetic over a CSV I have. Then Part A, where every flaw claim needs a measured delta.

**2. 19:18. Hypothesis: the sample corpora are parallel, as REPORT_v0 says.** Experiment: read both files side by side. Result: **false.** Line pairs are not translations. Glosses of hin, line by line:
1 "I really like morning tea." · 2 "It's raining lightly in Bengaluru today." · 3 "I bought this book just yesterday." · 4 "We're going to Mysuru next week." · 5 "Have you eaten?" · 6 "The train arrived right on time." · 7 "Children are playing cricket in the ground." · 8 "I need a little water." · 9 "There was a lot of work at the office today." · 10 "The books are kept in the cupboard."
Loose matches only: eng3≈hin3 (English adds "from a small shop near MG Road"), eng4≈hin7, eng5≈hin6, eng7≈hin10 (imperative vs statement), eng8≈hin4. The English side also has acronyms (NASA, ISRO, GPU) that the Hindi side lacks. Revision: a per-sentence comparison on this sample is meaningless. A real parallel corpus is required, not optional.

**3. 19:19. Dead end: no tokenizer or corpus downloads in this environment.** `pip install tiktoken transformers` worked, but the gpt2 vocab host (openaipublic.blob.core.windows.net), huggingface.co and the FLORES host (dl.fbaipublicfiles.com) were all refused by the build environment's network policy. Consequence: I cannot reproduce the 1.27 / 7.45 gpt2 numbers here. Revision: (a) separate claims that need no tokenizer from those that do; (b) build every token-count experiment as a script with a reproduction gate; (c) mark the second group PENDING rather than estimate it. No guessed gpt2 number appears anywhere.

**4. 19:20. B1. Hypothesis: "24 GB" in the spec means 10^9 bytes.** Experiment: compute capacity both ways and compare predicted `kv_cache_util` and preemptions with the log. Result: decimal GB gives 25.72 sequences of 4096 and predicts every unpreempted row's `kv_cache_util` to ±0.005. Preemptions predicted as n − 25 = 7 and 23, exactly the logged values. GiB gives 28.93 sequences, i.e. 4 preemptions at bs 32, which is wrong. Revision: use decimal GB.

**5. 19:21. B3. Hypothesis: `reported_tok_s` counts prompt + generated tokens.** Experiment: `n × (prompt + gen) / wall` for all 13 rows. Result: matches every row within 0.1 tok/s. That alone explains "long prompts are faster".

**6. 19:21. B2. Hypothesis: decode is memory-bandwidth-bound, so ITL ∝ bytes read per step (weights + live KV).** Experiment: least-squares fit of ITL vs bytes on the 11 unpreempted rows. Result: effective bandwidth 196 GB/s (65% of peak), every row within ±2.2%. **Surprise:** bs 32 and 48 are off by +13% and +51%; the model predicts 115 and 151 ms, the log shows ~100 ms. Revision: if only ~25 sequences decode at once, the model predicts 99.2 ms, which matches. The extra requests are not in the batch. This supports the preemption mechanism independently of the `preempted_seqs` column.

**7. 19:22. B2 proposal sanity check.** Hypothesis: with `max_num_seqs=24`, bs 48 runs as two clean waves, about 2 × 61.16 = 122 s. Logged: 151 s. The ~29 s gap is my attributed cost of recompute-preemption. *This attribution is not verified.* B4's counter (`num_preemptions_total`) is how I would check it.

**8. 19:22. Dead end: a "third" goodput.** I first treated `24 / ITL = 249.8 tok/s` as a third independent goodput estimate. It isn't: it is the decode-only rate and excludes prefill. 61.16 − 512 × 0.09607 = 12.0 s of the run is not decode. I kept it as a cross-check and labelled it as such.

**9. 19:22. A2 setup.** Re-implemented v0 `analyze()` in `units.analyze_v0` with one switch per suspected flaw. Gate: with defaults it must equal the original. Tested offline against the untouched `fertility.py` with a byte tokenizer: identical.

**10. 19:23. Hypothesis (from REPORT_v0): "Hindi has more Unicode characters per word".** Experiment: count per whitespace word. Result: **false.** hin 4.75 code points / 3.08 graphemes per word vs eng 5.74. Hindi has more *bytes* per word (12.52 vs 5.74), because UTF-8 uses 3 bytes per Devanagari code point. Revision: the root cause to test is the tokenizer's byte fallback, not the script. A3's Indic-aware tokenizers are the direct test.

**11. 19:23. Do the two v0 metrics "agree"?** (1.579/0.226)/(7.45/1.27) = 1.191 vs eng/hin code points per word = 1.208. They are tied together arithmetically (same numerator), so agreement is not evidence of robustness. The 1.4% gap is per-line averaging.

**12. 19:23. Suspicious-looking code.** NFC: 0 lines change in either file, so the delta is exactly 0. `random.seed`: never used. Both harmless; kept NFC on purpose.

**13. 19:24. Bug in my own tool.** The first `fertility_fixed.py` treated corpora with equal line counts as parallel. The v0 sample (10 vs 10 lines, not translations) would have passed that check. Revision: cross-language ratios now need an explicit `--parallel` flag.

**14. 19:24. Small mistakes caught by tests.** (a) I named a module `tokenizers.py`, which would shadow Hugging Face's `tokenizers` package that `transformers` imports; renamed to `tok_registry.py`. (b) One test failed because *my expected value* was wrong (I counted "कद एफ" as 16 bytes; it is 4 × 3 + 1 = 13). The code was right.

**15. 19:46. Download sites allowed; gpt2 gate.** `audit_experiments.py --tokenizer gpt2 --check-original`: v0 switches give eng 1.265 / 0.2256, hin 7.448 / 1.5791, ratio 5.887, which match REPORT_v0's 1.27 / 0.226 / 7.45 / 1.579 / 5.89×. The untouched `fertility.py` prints the same. Gate passed, so the ablations count as evidence.

**16. 19:47. Surprise on F2 (lowercasing).** I had predicted lowercasing matters but not which way. Result: it *inflates* English, 1.229 → 1.265 tok/word (+2.9%), because lowercased acronyms ("nasa", "gpu") split into more pieces. Hindi is identical, as predicted. Overall F1+F2+F3 move the ratio 5.887 → 6.114 (+3.9%). Revision: the code bugs are real but small, and they make Hindi look slightly *better*. The report's big errors are conceptual (F5, F6), and A2 now says so plainly.

**17. 19:48. FLORES built.** Words per sentence for the same content: eng 21.6, hin 25.3, Dravidian 14.8–16.7. This confirms the prediction in entry 10 / A2 F5 before any tokenizer ran.

**18. 19:49. Dead end: Sarvam-1 tokenizer.** Its files are served from a storage host the build environment still blocks. Dropped it rather than look for a copy elsewhere. Three tokenizers remain, one of them Indic-aware (MuRIL). Caveat noted in A3: MuRIL is an encoder vocab, so it shows what an Indic vocab achieves, not a model we would serve.

**19. 19:50. A3 results.** Hindi premium on identical sentences: gpt2 7.42×, o200k_base 1.57×, MuRIL 1.16×. Dravidian under gpt2: 13–16×. **Surprise:** on real parallel text gpt2's Hindi premium (7.42×) is *higher* than the report's 5.89×. The report was not too pessimistic about gpt2. It was wrong about why, and about which number to plan with.

**20. 19:51. Why the per-word distortion is identical across tokenizers.** Per-word ratio / premium was −15% for Hindi and +36% for Kannada under all three tokenizers. Derivation: per-word ratio = (T_l/W_l)/(T_e/W_e) = premium × W_e/W_l, so the factor depends only on word counts. Added `test_per_word_ratio_is_premium_times_word_count_ratio`.
