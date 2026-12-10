#!/usr/bin/env bash
# このチケットの AC に当たる gate の試験を、tools/test-shared-gate.sh と同じ配置で回し、JUnit XML を書く。
# 使い方: bash gate-junit.sh <JUnit の出力先> [<scripts を取る commit。既定は作業ツリー>]
# 試験のファイル（tests/gate）はいつも作業ツリーのものを使う。直す前の版の scripts で同じ試験を回すときに commit を渡す。
set -eu
mkdir -p "$(dirname "$1")"
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
work=tickets/$(basename "$(dirname "$here")")
mkdir -p "$work/tmp"
test_root=$(mktemp -d "$PWD/$work/tmp/gate.XXXXXX")
cp -R integration/. "$test_root/"
cp "$(bash tools/ticket-sh.sh)" "$test_root/ticket.sh"
mkdir -p "$test_root/pdh" "$test_root/tickets" "$test_root/tests/gate" "$test_root/scripts"
if [ -n "${2:-}" ]; then
  git archive "$2" scripts checks skills | tar -x -C "$test_root/pdh"
else
  cp -R scripts checks skills "$test_root/pdh/"
fi
cp tests/gate/test_pdh*.py "$test_root/tests/gate/"
ln -sf current-ticket "$test_root/current_ticket"
echo '/tmp/' > "$test_root/.gitignore"
printf '*/tmp/\ndone/*/tmp/\n' > "$test_root/tickets/.gitignore"
cd "$test_root"
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'
export PDH_TICKET_SH="$test_root/ticket.sh"
cd tests/gate
python3 -B "$here/junit.py" "$out" \
  test_pdh_status.StatusTest.test_ready_requires_a_single_top_level_pdh_pre_close_command \
  test_pdh_status.StatusTest.test_changed_pre_close_command_blocks_status_and_next_before_approval \
  test_pdh_status.StatusTest.test_invalid_pre_close_command_is_reported_before_deferred_evidence \
  test_pdh_status.StatusTest.test_all_records_present_leaves_the_close_to_the_agent \
  test_pdh_ticket.TicketIntegrationTest.test_ticket_worktree_restore_and_normal_close
