# A1 — Eval corpus

Built with `python partA/prepare_corpus.py` (downloads the official FLORES-200 tarball). Stats: `results/corpus_stats.md`.

**Choice: FLORES-200, `devtest` split, 8 languages.** eng_Latn, hin_Deva; Dravidian: kan_Knda, tam_Taml, tel_Telu, mal_Mlym; plus ben_Beng and mar_Deva because Part C targets them.

**Why FLORES:** it is genuinely parallel. Every language has the same 1,012 sentences, professionally translated from the same English source, so line *i* carries the same content everywhere. That is the property A3 needs (see A2 F5) and the property the v0 sample lacked. It is public (CC BY-SA 4.0), versioned and widely used, so anyone can re-derive my numbers.

**Size and domain:** 1,012 sentences per language, 8,096 sentences in all (the `dev` split adds 997 more if a larger sample is needed). Source text is English Wikinews, Wikijunior and Wikivoyage: news, children's encyclopedia and travel prose.

| lang | words | graphemes | UTF-8 bytes | words / sentence | graphemes / word | bytes / grapheme |
|---|---|---|---|---|---|---|
| eng | 21,901 | 131,966 | 132,096 | 21.6 | 6.03 | 1.00 |
| hin | 25,643 | 85,956 | 337,439 | 25.3 | 3.35 | 3.93 |
| kan | 16,100 | 90,371 | 375,341 | 15.9 | 5.61 | 4.15 |
| tam | 16,775 | 99,724 | 421,635 | 16.6 | 5.94 | 4.23 |
| tel | 16,938 | 76,567 | 353,661 | 16.7 | 4.52 | 4.62 |
| mal | 14,930 | 79,417 | 411,741 | 14.8 | 5.32 | 5.18 |
| ben | 19,506 | 81,643 | 348,729 | 19.3 | 4.19 | 4.27 |
| mar | 19,046 | 80,288 | 355,511 | 18.8 | 4.22 | 4.43 |

The same content takes 21.6 words in English, 25.3 in Hindi and about 15–17 in the Dravidian languages. That single column is why a per-word denominator cannot compare languages (A2 F5).

**Preprocessing:** strip surrounding whitespace; NFC-normalize (A2 H1 shows this is safe); refuse to run if any line is blank or line counts differ across languages, because either would silently break alignment. No lowercasing, no punctuation removal, no deduplication: we want text in the form a model would see it.

**What this corpus cannot tell us.** FLORES is translated *from English*, written, formal and encyclopedic. Real traffic in these languages is often user-typed, informal, code-mixed (Hinglish, Kanglish), sometimes romanized, and full of product names and numbers. Translationese also tends to be longer and more literal than native writing, which probably *inflates* the measured premium vs English. 1,012 sentences gives tight intervals on the average premium (A3 reports bootstrap CIs), but it says nothing about tail behaviour on long chats, code, tables or romanized input, and nothing about output-token premiums, which depend on how the model writes, not on how translators write. So the A3 numbers are a clean lower-noise estimate of *tokenizer* efficiency on formal text. They are not a forecast of the production bill. That is why A4 names a production metric to monitor.
