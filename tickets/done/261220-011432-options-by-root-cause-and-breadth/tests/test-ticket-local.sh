#!/usr/bin/env bash
# AC 1〜6 の試験（反例の読み手 review-1 の場面を含む）を、直す前の版（main との分かれ目）の scripts/ と今の版の scripts/ で回す。
# 直す前はどれも落ち、今の版はどれも通ることを確かめる。claude・codex は PATH から外す。
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P)
repo=$(git -C "$here" rev-parse --show-toplevel)
baseline=${PDH_BASELINE:-26234411d88d5762b12a0664024df1a539032a11}
P=$(printf %s "$PATH" | tr : '\n' | while read -r d; do [ -n "$d" ] && { [ -e "$d/claude" ] || [ -e "$d/codex" ] || printf '%s:' "$d"; }; done)
export PATH=${P%:}
unset OPENAI_API_KEY
tests=(test_pdh_status.NextTest.test_agreement_gets_one_reader_and_then_waits_for_the_human
       test_pdh_status.NextTest.test_alternatives_failure_points_to_the_pm_engine_then_asks_for_a_working_environment
       test_pdh_status.NextTest.test_alternatives_record_is_required_in_the_agreement_that_had_the_rule
       test_pdh_status.NextTest.test_next_points_to_brief_rules_without_starting_the_reader)
mkdir -p "$here/../tmp"
out=$(mktemp -d "$here/../tmp/local.XXXXXXXX")
failed=0
for name in "${tests[@]}"; do
  if PDH_GATE_SCRIPTS_REV=$baseline bash "$here/gate-junit.sh" "$out/before.xml" "$name" > "$out/before-$name.log" 2>&1; then
    echo "baseline $baseline: $name passed (expected a failure)"; failed=1
  else
    echo "baseline $baseline: $name failed (expected)"
  fi
  if bash "$here/gate-junit.sh" "$out/after.xml" "$name" > "$out/after-$name.log" 2>&1; then
    echo "candidate: $name passed"
  else
    echo "candidate: $name FAILED"; tail -20 "$out/after-$name.log"; failed=1
  fi
done
exit $failed
