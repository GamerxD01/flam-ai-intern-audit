# A3 — Corrected analysis

> **Status: method and code done and tested, numbers PENDING.** Run:
> ```bash
> python partA/prepare_corpus.py
> python partA/analysis.py --tokenizer gpt2 --tokenizer o200k_base \
>     --tokenizer hf:google/muril-base-cased --tokenizer hf:sarvamai/sarvam-1 \
>     > partA/results/a3_results.md
> ```
> My build environment blocked both the FLORES download and the tokenizer vocab hosts, so the table below has no numbers yet. Nothing in this file is to be quoted until `results/a3_results.md` exists.

## Setup
- **Corpus:** FLORES-200 devtest, 1,012 parallel sentences × 8 languages (A1).
- **Tokenizers** (at least 2 required, one Indic-aware):
  - `gpt2`: what v0 used; English-centric byte-level BPE.
  - `o200k_base`: GPT-4o's tokenizer; general multilingual.
  - `hf:google/muril-base-cased`: trained on 17 Indian languages (Indic-aware).
  - `hf:sarvamai/sarvam-1`: an Indic LLM tokenizer (Indic-aware, generation-oriented).
  If a gated model refuses to download, drop it: two of these are enough for the brief.
- **Denominators:** per whitespace word, per grapheme cluster, per UTF-8 byte, per parallel sentence. Totals, not per-line means (A2 F3).
- **Headline number:** `premium(lang) = Σ tokens(lang) / Σ tokens(eng)` over the same 1,012 sentences, with a 95% paired bootstrap CI (2,000 resamples of sentences, the same resample used for both languages).

## Results [PENDING]
`results/a3_results.md` and `results/a3_results.csv`, one table per tokenizer.

What to check when reading them, written down *before* seeing the numbers so I can't fit the story afterwards:
1. If gpt2's Hindi premium is far above the Indic-aware tokenizers' premium on the **same** sentences, then the v0 "property of the script" claim is refuted directly (A2 F6).
2. If the "per-word ratio vs eng" column disagrees with the premium in different directions for Hindi and for the Dravidian languages, that is the word-denominator distortion from A2 F5. My prediction is that per-word inflates Dravidian and deflates Hindi relative to the premium.
3. The per-grapheme ratio will look far worse for English-centric tokenizers simply because Indic scripts pack more content per grapheme. It is not a cost number.

## Which single number should drive routing and cost?
**The per-language token premium on parallel content, measured with the tokenizer of the model that would serve the traffic.**

The denominator's job is to hold *what the user asked for* constant, because that is what we are pricing: one request, one answer. A parallel sentence does that by construction: same meaning, same information, different language. A word does not, since languages pack different amounts of meaning into a word (Hindi postpositions vs Dravidian agglutination). A character or grapheme does not, since scripts differ in information per symbol. A byte does not, since UTF-8 charges Indic scripts 3 bytes per code point for no linguistic reason. Any of those three can move the cross-language ratio by a large factor without the bill changing at all.

Cost per request ≈ (input tokens + output tokens) × price per token, and both token counts scale with the premium for the same content. So:
- **Cost:** Indic budget = English budget × premium (× traffic share).
- **Routing:** compare candidate models by premium × per-token cost × quality. A tokenizer with a lower premium can win even at a higher per-token price.
- **Context:** the premium also divides the effective context window. A 4096-token limit (Part B) holds 1/premium as much Hindi content as English.

The CI matters for the decision too: if two tokenizers' intervals overlap, the routing call should rest on quality and serving cost, not on the tokenizer.
