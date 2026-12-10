# A3 — Corrected analysis

```bash
python partA/prepare_corpus.py
python partA/analysis.py --tokenizer gpt2 --tokenizer o200k_base --tokenizer hf:google/muril-base-cased \
    > partA/results/a3_results.md        # full tables; CSV in results/a3_results.csv
```

## Setup
- **Corpus:** FLORES-200 devtest, 1,012 parallel sentences × 8 languages (A1).
- **Tokenizers:**
  - `gpt2`: what v0 used; English-centric byte-level BPE.
  - `o200k_base`: GPT-4o's tokenizer; a modern general multilingual BPE.
  - `hf:google/muril-base-cased`: WordPiece trained on 17 Indian languages (Indic-aware).
  - I also tried `sarvamai/sarvam-1` (an Indic generative-LLM tokenizer), but its files are served from a host my build environment blocks, so it is not in the results.
- **Denominators:** per whitespace word, per grapheme cluster, per UTF-8 byte, per parallel sentence. All are totals, not per-line means (A2 F3).
- **Headline number:** `premium(lang) = Σ tokens(lang) / Σ tokens(eng)` over the same 1,012 sentences, with a 95% paired bootstrap CI (2,000 resamples of sentence indices, the same resample used for both languages).

## Results: premium vs English for the same content [95% CI]

| tokenizer | hin | kan | tam | tel | mal | ben | mar |
|---|---|---|---|---|---|---|---|
| gpt2 | 7.42 [7.33, 7.51] | 13.58 [13.42, 13.74] | 15.54 [15.35, 15.72] | 12.97 [12.80, 13.13] | 15.16 [14.98, 15.34] | 9.61 [9.49, 9.72] | 7.86 [7.77, 7.95] |
| o200k_base | 1.57 [1.56, 1.59] | 1.97 [1.95, 1.99] | 1.98 [1.96, 2.00] | 1.93 [1.91, 1.95] | 1.96 [1.94, 1.98] | 1.71 [1.70, 1.73] | 1.82 [1.80, 1.83] |
| MuRIL (Indic-aware) | 1.16 [1.15, 1.17] | 1.07 [1.05, 1.08] | 1.06 [1.05, 1.07] | 1.20 [1.19, 1.22] | 1.18 [1.17, 1.20] | 1.00 [0.99, 1.01] | 1.06 [1.05, 1.07] |

Per-word, per-grapheme and per-byte columns for every tokenizer are in `results/a3_results.md`.

## What the numbers say (checked against the predictions I wrote down before running)
1. **The cost gap is the tokenizer, not the script.** The *same* Hindi sentences cost 7.42× English with gpt2, 1.57× with o200k_base and 1.16× with MuRIL. Prediction 1 holds: REPORT_v0's root cause is refuted on real parallel data.
2. **gpt2 is far worse for Dravidian languages than for Hindi** (13–16× vs 7.4×). REPORT_v0 had no Dravidian data, so a decision that budgets "6×" for all Indic traffic would under-budget Kannada, Tamil, Telugu and Malayalam by more than 2× on that tokenizer.
3. **The per-word denominator distorts in opposite directions, as predicted.** Per-word ratio vs English = premium × (English words / language words). That factor is a property of the corpus, so it is identical for every tokenizer: **Hindi −15%** (Hindi uses more words: 25.3 vs 21.6 per sentence) and **Kannada +36%, Tamil +31%, Telugu +29%, Malayalam +47%** (agglutination: fewer, longer words). Concretely, gpt2's per-word ratio says Kannada is 18.5× English; the real cost premium is 13.6×.
4. **Per-grapheme is worse still**: +32% to +72% above the premium. Indic graphemes carry more content each, so per-grapheme ratios look bad even for MuRIL (Hindi 1.78 per grapheme vs 1.16 for the same content).
5. **The CIs are tight** (about ±1%). With 1,012 sentences, sampling noise is not the issue; domain is (A1 caveat).

## Which single number should drive routing and cost?
**The per-language token premium on parallel content, measured with the tokenizer of the model that would actually serve the traffic.**

The denominator's job is to hold *what the user asked for* constant, because that is what we are pricing: one request, one answer. A parallel sentence does that by construction: same meaning, different language. A word does not (result 3: ±15–47% distortion, sign depends on the language). A grapheme or a byte does not (result 4, and UTF-8 charges Indic scripts ~4 bytes per grapheme for no linguistic reason).

Cost per request ≈ (input tokens + output tokens) × price per token, and both scale with the premium for the same content. So:
- **Cost:** Indic budget = English budget × premium (× traffic share).
- **Routing:** compare candidate models on premium × per-token price × quality.
- **Context:** the premium also shrinks the usable context window. A 4,096-token limit (Part B) holds 1/7.4 as much Hindi content as English under gpt2, but 1/1.6 under o200k_base.

**Caveat on MuRIL:** it is an encoder (BERT) vocabulary. It shows what an Indic-aware vocabulary *can* achieve, but we would not serve generations through it. The number that decides routing is the premium of FLM-4B's own 128k tokenizer (Part B spec), measured with this same script. I could not get that tokenizer from the starter kit.
