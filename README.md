# Flam AI Team Intern Assignment: The Audit

Audit of a previous intern's tokenizer and serving report (`REPORT_v0.md`) before leadership uses it.

| part | answer | code | status |
|---|---|---|---|
| A1 eval corpus | `partA/A1_CORPUS.md` | `partA/prepare_corpus.py` | script ready, corpus download pending |
| A2 script/metric audit | `partA/A2_AUDIT.md` | `partA/audit_experiments.py`, `partA/units.py`, `partA/fertility_fixed.py` | tokenizer-free claims measured; gpt2 magnitudes pending |
| A3 corrected analysis | `partA/A3_ANALYSIS.md` | `partA/analysis.py` | method + tests done; numbers pending |
| A4 memo | `partA/A4_MEMO.md` | — | draft; numbers pending A3 |
| B1–B4 capacity | `partB/ANSWERS.md` | `partB/capacity.py` | done, every number tested |
| C decision memo | `partC/memo.md` | — | done |
| Lab notebook | `NOTEBOOK.md` | | |
| AI usage | `AI_USAGE.md` | | |

## Run

```bash
pip install -r requirements.txt
export STARTER_KIT=/path/to/starter_kit      # the folder from Flam's zip; not committed here

pytest -q                                     # 14 tests; kit-dependent ones skip without STARTER_KIT
python partB/capacity.py                      # all Part B numbers
python partA/audit_experiments.py --tokenizer gpt2 --check-original > partA/results/a2_gpt2.md
python partA/prepare_corpus.py                # FLORES-200 devtest -> partA/data/
python partA/analysis.py --tokenizer gpt2 --tokenizer o200k_base \
    --tokenizer hf:google/muril-base-cased --tokenizer hf:sarvamai/sarvam-1 > partA/results/a3_results.md
```

The starter kit files are not included in this repo because Flam shared them as confidential. Point `STARTER_KIT` at your copy.
