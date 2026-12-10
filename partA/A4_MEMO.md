# A4 — Recommendation memo

**To:** leadership, before the routing and capacity decision. **Re:** REPORT_v0 Section 1.

**1. Do not use REPORT_v0's "Hindi costs 6× English".** It compares *different* sentences: the "parallel" sample is not parallel (0/10 lines are translations). It divides by whitespace words, which carry different amounts of content in each language (±15–47% distortion on FLORES). And it blames the Hindi script, which on its own data has *fewer* characters per word than English (4.75 vs 5.74). The code bugs themselves are small (together 3.9%, see A2).

**2. Corrected headline: tokens needed for the same 1,012 FLORES-200 sentences, relative to English.**

| tokenizer | hin | kan | tam | tel | mal |
|---|---|---|---|---|---|
| gpt2 (v0's) | 7.4× | 13.6× | 15.5× | 13.0× | 15.2× |
| o200k_base (modern multilingual) | 1.6× | 2.0× | 2.0× | 1.9× | 2.0× |
| MuRIL (Indic-aware vocab) | 1.2× | 1.1× | 1.1× | 1.2× | 1.2× |

95% bootstrap intervals are within about ±1% of each value (A3). Bengali and Marathi are in A3.

**3. Routing recommendation.** The gap is a tokenizer property, not a language property: the same Hindi text costs 7.4×, 1.6× or 1.2× depending only on the vocabulary.
- Do **not** budget a flat 6× for Indic traffic.
- Measure the premium of the tokenizer we actually serve (FLM-4B's 128k vocab) with `partA/analysis.py` before deciding anything. It is a short job with the scripts in this repo.
- If it lands near o200k_base (about 1.6× Hindi, 2× Dravidian), keep one model and budget per language. A separate Indic stack is then a quality decision, not a cost emergency.
- If it is gpt2-like, routing Indic traffic to a model with an Indic-aware vocabulary cuts those tokens by about 6–15×, and is worth doing on cost alone.
- Either way, budget the Dravidian languages separately from Hindi. They are consistently the most expensive.

**4. Biggest caveat.** FLORES is formal text translated from English. Real traffic is informal, often code-mixed or romanized, and output length depends on the model, not on translators. These premiums measure tokenizer efficiency on clean text. They are not the production bill.

**5. One metric to monitor in production:** **input + output tokens per conversation turn, by detected language, divided by the English figure for the same product surface** (the live premium). Alert if any language's live premium drifts more than 25% from its A3 estimate for a week. That is the signal that the traffic mix (code-mixing, romanization, longer replies) has made this analysis wrong.
