# A2 — Audit of `fertility.py` and its metric

How to reproduce everything here:

```bash
export STARTER_KIT=/path/to/starter_kit
python partA/audit_experiments.py --tokenizer gpt2 --check-original   # token-count ablations -> results/a2_gpt2.md
python partA/audit_experiments.py --tokenizer bytes                    # offline: tokenizer-free facts + pipeline check
pytest -q partA                                                        # pins every tokenizer-free claim below
```

Method: `units.analyze_v0` re-implements v0's `analyze()` with one switch per suspected flaw. All switches at their defaults must reproduce v0 exactly. `test_analyze_v0_matches_original_script` checks this against the untouched `fertility.py` (offline, byte tokenizer). Step `v0` in the gpt2 run must print REPORT_v0's numbers before any other row counts as evidence. Each experiment then flips **one** switch, so the delta in that row is caused by that flaw alone.

Every number below is MEASURED: gpt2 runs are in `results/a2_gpt2.md`, offline ones in `results/a2_offline_bytes.md`.

**Gate passed:** with every switch at v0 defaults, gpt2 gives eng 1.265 / 0.2256 and hin 7.448 / 1.5791, ratio 5.887. These round to REPORT_v0's 1.27 / 0.226 / 7.45 / 1.579 / 5.89×, and the untouched `fertility.py` prints the same (bottom of `results/a2_gpt2.md`).

**Summary on gpt2 (the report's own setup):**

| exp | change | eng tok/word | hin tok/word | hin/eng per word | hin/eng per char |
|---|---|---|---|---|---|
| v0 | as reported | 1.265 | 7.448 | 5.887 | 6.998 |
| F1 | `split()` | 1.283 (+1.4%) | 7.598 (+2.0%) | 5.922 (+0.6%) | 6.998 |
| F2 | no lowercasing | 1.229 (−2.8%) | 7.448 (0) | 6.059 (+2.9%) | 7.192 |
| F3 | ratio of totals | 1.253 (−0.9%) | 7.403 (−0.6%) | 5.908 (+0.4%) | 7.162 |
| H1 | NFC off | 1.265 (0) | 7.448 (0) | 5.887 (0) | 6.998 |
| ALL | F1+F2+F3 | 1.231 | 7.525 | 6.114 (+3.9%) | 7.386 |

The three code bugs are real but small. Together they *understate* the Hindi/English gap by 3.9% on the sample. The big errors in REPORT_v0 are conceptual (F5, F6), not in the code.

---

## Code bugs

### F1. `line.split(" ")` counts double spaces as words. Deflates fertility.
- Isolate: switch `split="space"` → `"whitespace"` (`str.split()`).
- Tokenizer-free evidence (MEASURED, `results/a2_offline_bytes.md`): eng 79 → 78 words, hin 62 → 61. One line in each file has a double space (eng line 7, hin line 10). On those lines v0 divides by 8 instead of 7 (eng) and 6 instead of 5 (hin), so their fertility is understated by 12.5% and 16.7%.
- Direction and magnitude on gpt2 (MEASURED): eng 1.265 → 1.283 (+1.4%), hin 7.448 → 7.598 (+2.0%). The ratio moves 5.887 → 5.922 (+0.6%). Hindi moves more because its affected line is shorter, so the phantom word weighs more.
- Why the delta proves it: only the word splitter changes between the two runs, and the only lines whose word count changes are the two with a double space.

### F2. `line.lower()` changes English only, and changes what we measure.
- Isolate: switch `lowercase=False`.
- Tokenizer-free evidence (MEASURED): `lower()` changes **10/10 English lines and 0/10 Hindi lines**. Devanagari has no case. So the "noise reduction" is applied to one side of the comparison only. English then gets tokenized in a form that production traffic never has: "NASA", "ISRO", "GPU", "MG Road" and sentence-initial capitals all become lowercase.
- MEASURED on gpt2: lowercasing *inflates* English, 1.229 → 1.265 tok/word (+2.9%) and 0.2196 → 0.2256 tok/char. Lowercased acronyms like "nasa" and "gpu" split into more pieces than the cased forms. Hindi is identical in rows v0 and F2, as predicted. Net: v0 understates the Hindi/English ratio by 2.8% (5.887 vs 6.059).

### F3. Mean of per-line ratios, not ratio of totals.
- Isolate: switch `average="micro"` (sum tokens / sum words).
- Why it matters: v0 gives a 5-word line the same weight as a 12-word line. Cost scales with total tokens, so the ratio of totals is the quantity a capacity decision needs. Offline illustration (byte tokenizer): eng 5.711 → 5.671, hin 12.437 → 12.323.
- MEASURED on gpt2: eng 1.265 → 1.253, hin 7.448 → 7.403; per-word ratio 5.887 → 5.908 (+0.4%), per-char ratio 6.998 → 7.162 (+2.3%). Small here because the sample lines are similar in length, so I call this a correctness fix, not a cause of the report's conclusions.

### F4. "tok/char" divides by Unicode code points, not characters.
- `len(line)` counts code points. A Devanagari letter with a vowel sign or virama is 2–3 code points but one user-visible character (grapheme cluster). Example: "किताबें" is 7 code points, 3 graphemes and 21 UTF-8 bytes (`test_graphemes_vs_codepoints_devanagari`).
- MEASURED on the sample: hin has 290 code points but 188 graphemes (1.54×). For English the two are identical (448 = 448).
- Effect, MEASURED with `fertility_fixed.py` on gpt2 (`results/fixed_on_sample_gpt2.txt`): Hindi is **2.441 tokens per grapheme vs 1.583 per code point** (×1.54, exactly 290/188). English is unchanged (0.214 either way). So the per-"char" column under-reports Hindi by a third.

## Conceptual flaw (the metric computes the wrong thing)

### F5. Per-word and per-char fertility do not hold content constant, and the sample is not parallel.
The decision is "what does it cost to serve the same request in Hindi vs English". The denominator has to be **the same content in both languages**. Neither a whitespace word nor a code point is that:

1. **The sample corpora are not parallel**, although the intern describes them as line-by-line parallel. By manual reading, **0 of 10 line pairs are translations** (eng line 1 is about airport traffic, hin line 1 means "I really like morning tea"). Only 5 loose matches exist, out of order: eng 3 ≈ hin 3, eng 4 ≈ hin 7, eng 5 ≈ hin 6, eng 7 ≈ hin 10, eng 8 ≈ hin 4. The English side has acronyms and named entities (NASA, ISRO, GPU, MG Road) that the Hindi side lacks. So even a correct per-sentence comparison on this sample would compare different content. Glosses are in `NOTEBOOK.md` so this can be checked by anyone who reads Hindi.
2. **Words are not a constant unit across languages.** Hindi writes postpositions as separate words (में, की, पर); Kannada, Tamil, Telugu and Malayalam glue them on (agglutination). So per-word fertility inflates Dravidian languages and deflates Hindi relative to the content carried. MEASURED on FLORES-200 (`results/corpus_stats.md`): the same 1,012 sentences take 21.6 words each in English, **25.3 in Hindi**, and **14.8–16.7 in Kannada, Tamil, Telugu and Malayalam**. The per-word ratio vs English therefore equals the true premium × (English words / language words). That is −15% for Hindi and +29% to +47% for the Dravidian languages, for *every* tokenizer, because it is a property of the corpus, not the tokenizer (A3).
3. **The two metrics "agreeing" is not independent confirmation.** They share the numerator and only swap the denominator. Their ratio is fixed by the chars-per-word ratio: (1.579/0.226) / (7.45/1.27) = 6.99 / 5.87 = **1.191**, and English/Hindi code points per word on the sample = 5.74 / 4.75 = **1.208** (MEASURED). The 1.4% gap is the per-line averaging (F3). Agreement in sign was guaranteed; it says nothing about robustness.

### F6. The report's root-cause claim is false on its own data.
REPORT_v0: "Hindi simply has more Unicode characters per word … a property of the script, not the tokenizer." MEASURED (`test_report_root_cause_claim_is_false_on_its_own_data`):

| per whitespace word | eng | hin |
|---|---|---|
| code points | 5.74 | **4.75** |
| graphemes | 5.74 | **3.08** |
| UTF-8 bytes | 5.74 | **12.52** |

Hindi has *fewer* characters per word. What it has more of is **bytes**: each Devanagari code point is 3 UTF-8 bytes. GPT-2's byte-level BPE was trained almost entirely on English, so it has few Devanagari merges and falls back towards one token per byte. That points at the tokenizer, not the script. Direct test (A3, MEASURED on the same 1,012 FLORES Hindi sentences): the premium is **7.42× with gpt2, 1.57× with o200k_base and 1.16× with MuRIL**. Same script, same content; only the tokenizer changed. So the "property of the script" claim is refuted.

## Looks suspicious but is fine

### H1. `unicodedata.normalize("NFC", line)`. Harmless; keep it.
- Isolate: switch `nfc=False`.
- MEASURED: NFC changes **0 lines** in either file (`test_nfc_is_a_no_op_on_the_samples`), so every number in rows v0 and H1 is identical, for any tokenizer. The delta is exactly 0.
- Why keeping it is right: the same text can arrive composed or decomposed (e.g. nukta forms like फ़). Normalizing both sides to one form keeps the comparison fair and cannot change meaning.
- Also harmless: `random.seed(1337)`. `random` is never called after it, so it is dead code with zero effect. It is not a reproducibility bug either, because nothing in the script is random.

---

## Corrected tool
`partA/fertility_fixed.py` keeps v0's CLI and applies F1–F4. It prints per-word, per-grapheme, per-byte and per-sentence columns. It prints a cross-language cost ratio **only with `--parallel`**. My first version inferred parallelism from equal line counts, which the v0 sample (10 vs 10 lines, not translations) would have passed. See NOTEBOOK.
