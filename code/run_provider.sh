#!/bin/bash
# Main eval run for one provider: two decision runs (pre-lookup on) and one ablation run (off).
# Usage: run_provider.sh <provider> <model> <label>
# Four question files in parallel per round; results are saved after every question (--resume).
cd "$(git rev-parse --show-toplevel)" || exit 1   # run from the service repository
PROVIDER=$1; MODEL=$2; LABEL=$3
OUT=data/eval/main
round() {  # <tag> <prelookup 1|0>
  for f in a b c d; do
    SLOW24_AI_PRELOOKUP=$2 uv run python -m slow24.assistant.eval.run \
      --questions docs/eval/main-2026-11-22/main_$f.jsonl --provider "$PROVIDER" --model "$MODEL" \
      --effort medium --yes-spend-money --json "$OUT/${1}_${LABEL}_$f.json" --resume \
      > "$OUT/${1}_${LABEL}_$f.log" 2>&1 &
  done
  wait
}
echo "start $(date '+%F %T')" > "$OUT/${LABEL}.progress"
for pass in 1 2; do          # pass 2 only re-fetches answers that did not finish normally
  round on_r1 1;  echo "on_r1 pass $pass done $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
  round on_r2 1;  echo "on_r2 pass $pass done $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
  round off_r1 0; echo "off_r1 pass $pass done $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
done
echo "end $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
touch "$OUT/${LABEL}.done"
