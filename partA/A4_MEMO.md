# A4 — Recommendation memo (≤ 1 page)

> **DRAFT — the headline numbers are PENDING the A3 run** (`results/a3_results.md`). Every `[ ]` below must be filled from that file before submission. The reasoning and the monitoring metric do not depend on the numbers.

**To:** leadership, before the routing and capacity decision. **Re:** REPORT_v0 Section 1.

**1. Do not use REPORT_v0's "Hindi costs 6× English".** It compares *different* sentences: the "parallel" sample is not parallel (0/10 lines are translations). It divides by whitespace words, which pack different content per language. It lowercases only the English side. And it attributes the gap to the Hindi script, which on its own data has *fewer* characters per word than English (4.75 vs 5.74). The gap comes from the English-centric gpt2 tokenizer splitting Devanagari towards byte level (A2 F2–F6).

**2. Corrected headline: tokens needed for the same 1,012 sentences, relative to English (FLORES-200).**

| tokenizer | hin | kan | tam | tel | mal |
|---|---|---|---|---|---|
| gpt2 (v0's) | [ ] | [ ] | [ ] | [ ] | [ ] |
| o200k_base | [ ] | [ ] | [ ] | [ ] | [ ] |
| Indic-aware (MuRIL / Sarvam-1) | [ ] | [ ] | [ ] | [ ] | [ ] |

(95% CIs in A3. All within ±[ ] of the point estimate.)

**3. Routing recommendation.** Decide on *premium × per-token price × quality* for the model that would actually serve each language, not on fertility. [Fill once the table exists. If the Indic-aware premium is near 1–1.5×, the case for a separate Indic tokenizer or model is a quality and price question, not a 6× cost emergency. If even the best tokenizer stays high for the Dravidian languages, budget those separately from Hindi.]

**4. Biggest caveat.** FLORES is formal, translated-from-English text. Real traffic is informal, code-mixed and sometimes romanized, and output length depends on the model, not translators. These premiums measure tokenizer efficiency on clean text. They are not the production bill.

**5. One metric to monitor in production:** **output + input tokens per conversation turn, by detected language, divided by the English figure for the same product surface** (the live premium). Alert if any language's live premium drifts more than 25% from its A3 estimate for a week. That is the signal that the traffic mix (code-mixing, romanization, longer replies) has made this analysis wrong.
