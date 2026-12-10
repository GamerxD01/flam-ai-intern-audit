## Tokenizer-free facts about the sample corpora
| lang | lines | words split(' ') | words split() | codepoints | graphemes | bytes | codepoints/word | graphemes/word | lines changed by lower() | lines with '  ' | NFC changes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| eng | 10 | 79 | 78 | 448 | 448 | 448 | 5.74 | 5.74 | 10 | 1 | 0 |
| hin | 10 | 62 | 61 | 290 | 188 | 764 | 4.75 | 3.08 | 0 | 1 | 0 |

## Ablations, tokenizer = gpt2
| exp | change | eng tok/word | eng tok/char | hin tok/word | hin tok/char | hin/eng per word | hin/eng per char |
|---|---|---|---|---|---|---|---|
| v0 | all switches at v0 defaults (gate: must match REPORT_v0) | 1.265 | 0.2256 | 7.448 | 1.5791 | 5.887 | 6.998 |
| F1 | split() instead of split(' ') [double spaces counted as words] | 1.283 | 0.2256 | 7.598 | 1.5791 | 5.922 | 6.998 |
| F2 | no lowercasing [v0 lowercases; production text is not lowercased] | 1.229 | 0.2196 | 7.448 | 1.5791 | 6.059 | 7.192 |
| F3 | ratio of totals instead of mean of per-line ratios | 1.253 | 0.2210 | 7.403 | 1.5828 | 5.908 | 7.162 |
| H1 | NFC normalization off [suspicious-looking but harmless] | 1.265 | 0.2256 | 7.448 | 1.5791 | 5.887 | 6.998 |
| ALL | F1+F2+F3 together | 1.231 | 0.2143 | 7.525 | 1.5828 | 6.114 | 7.386 |

Original fertility.py output:
```
tokenizer: gpt2
lang      fertility (tok/word)    tok/char
------------------------------------------
eng                       1.27       0.226
hin                       7.45       1.579

hin is 5.89x the fertility of eng (worse tokenization)
```

