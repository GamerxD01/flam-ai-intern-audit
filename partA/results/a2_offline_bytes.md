## Tokenizer-free facts about the sample corpora
| lang | lines | words split(' ') | words split() | codepoints | graphemes | bytes | codepoints/word | graphemes/word | lines changed by lower() | lines with '  ' | NFC changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| eng | 10 | 79 | 78 | 448 | 448 | 448 | 5.74 | 5.74 | 10 | 1 | 0 |
| hin | 10 | 62 | 61 | 290 | 188 | 764 | 4.75 | 3.08 | 0 | 1 | 0 |

## Ablations, tokenizer = bytes
| exp | change | eng tok/word | eng tok/char | hin tok/word | hin tok/char | hin/eng per word | hin/eng per char |
|---|---|---|---|---|---|---|---|
| v0 | all switches at v0 defaults (gate: must match REPORT_v0) | 5.711 | 1.0000 | 12.437 | 2.6359 | 2.178 | 2.636 |
| F1 | split() instead of split(' ') [double spaces counted as words] | 5.780 | 1.0000 | 12.683 | 2.6359 | 2.194 | 2.636 |
| F2 | no lowercasing [v0 lowercases; production text is not lowercased] | 5.711 | 1.0000 | 12.437 | 2.6359 | 2.178 | 2.636 |
| F3 | ratio of totals instead of mean of per-line ratios | 5.671 | 1.0000 | 12.323 | 2.6345 | 2.173 | 2.634 |
| H1 | NFC normalization off [suspicious-looking but harmless] | 5.711 | 1.0000 | 12.437 | 2.6359 | 2.178 | 2.636 |
| ALL | F1+F2+F3 together | 5.744 | 1.0000 | 12.525 | 2.6345 | 2.181 | 2.634 |

