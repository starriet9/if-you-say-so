#!/bin/bash
# Re-measurement runs for one provider (see remeasure-plan.md). Usage: run_fix.sh <provider> <model> <label>
# "before" = the code at commit df504a0 (a git worktree) with the catalog of the main run;
# "after"  = this working tree (commit f68f0bd) with the rebuilt catalog. Pre-lookup on, effort medium.
P="$(git rev-parse --show-toplevel)"   # the service repository
OLD=${OLD_TREE:?set OLD_TREE to a worktree of df504a0}
PROVIDER=$1; MODEL=$2; LABEL=$3
OUT=$P/data/eval/fix; D=$P/docs/eval/fix-2026-11-24
run_new() {  # <questions> <json>
  (cd $P && SLOW24_AI_PRELOOKUP=1 SLOW24_DB=$P/data/build/catalog.sqlite3 $P/.venv/bin/python -m slow24.assistant.eval.run \
     --questions "$1" --provider "$PROVIDER" --model "$MODEL" --effort medium --yes-spend-money --json "$2" --resume \
     > "${2%.json}.log" 2>&1)
}
run_old() {
  (cd $OLD && PYTHONPATH=$OLD SLOW24_AI_PRELOOKUP=1 SLOW24_DB=$P/data/build/catalog.pre-jamo.sqlite3 $P/.venv/bin/python -m slow24.assistant.eval.run \
     --questions "$1" --provider "$PROVIDER" --model "$MODEL" --effort medium --yes-spend-money --json "$2" --resume \
     > "${2%.json}.log" 2>&1)
}
echo "start $(date '+%F %T')" > "$OUT/${LABEL}.progress"
for pass in 1 2; do          # pass 2 only re-fetches answers that did not finish normally
  run_old $D/fresh_typo.jsonl $OUT/fresh_old_${LABEL}.json &
  run_new $D/fresh_typo.jsonl $OUT/fresh_new_${LABEL}.json &
  wait; echo "fresh pass $pass done $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
  for r in r1 r2; do
    for f in a b c d; do run_new $D/rerun_$f.jsonl $OUT/main_new_${r}_${LABEL}_$f.json & done
    wait; echo "main $r pass $pass done $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
  done
done
echo "end $(date '+%F %T')" >> "$OUT/${LABEL}.progress"
touch "$OUT/${LABEL}.done"
