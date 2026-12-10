#!/usr/bin/env bash
# Runs every Part A measurement that needs internet (tokenizer vocabularies + FLORES-200).
# Usage: bash run_part_a.sh /path/to/starter_kit
# Writes everything to part_a_results.txt in this folder.
set -euo pipefail
cd "$(dirname "$0")"
export STARTER_KIT="${1:?give the path to the unzipped starter_kit folder}"
python3 -m pip install -q -r requirements.txt
OUT=part_a_results.txt
{
  echo "### A2 gpt2 ablations"; python3 partA/audit_experiments.py --tokenizer gpt2 --check-original
  echo "### A1 corpus"; python3 partA/prepare_corpus.py
  echo "### A3 analysis"; python3 partA/analysis.py --tokenizer gpt2 --tokenizer o200k_base \
      --tokenizer hf:google/muril-base-cased --tokenizer hf:sarvamai/sarvam-1 || \
    python3 partA/analysis.py --tokenizer gpt2 --tokenizer o200k_base --tokenizer hf:google/muril-base-cased
  echo "### tests"; python3 -m pytest -q
} 2>&1 | tee "$OUT"
echo "Done. Send back $OUT"
