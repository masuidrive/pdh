#!/usr/bin/env bash
# GitHub issue 205: reproduce unreaped supervisors in a non-root Linux container.
set -euo pipefail
umask 022

command -v docker >/dev/null || { echo 'docker is required' >&2; exit 1; }
ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
cd "$(git -C "$ticket_dir" rev-parse --show-toplevel)"
mkdir -p "$ticket_dir/tmp"
run_dir=$(mktemp -d "$ticket_dir/tmp/zombie-worker.XXXXXX")
chmod 755 "$run_dir"
printf 'Test files and logs: %s\n' "$run_dir"

head=$(git rev-parse HEAD)
before=0bf201be
image=${PDH_LINUX_IMAGE:-pdh144-ubuntu-py:local}
lost_test=test_pdh_worker.WorkerTest.test_running_killed_and_lost_workers_are_told_apart

stage_gate() {
  local layout=$1 scripts_rev=$2
  mkdir -p "$layout/pdh" "$layout/tickets" "$layout/scripts"
  git archive "$head" integration | tar -x --strip-components=1 -C "$layout"
  git archive "$head" tests/gate | tar -x -C "$layout"
  git archive "$head" checks skills | tar -x -C "$layout/pdh"
  git archive "$scripts_rev" scripts | tar -x -C "$layout/pdh"
  ln -s current-ticket "$layout/current_ticket"
  printf '/tmp/\n' > "$layout/.gitignore"
  printf '*/tmp/\ndone/*/tmp/\n' > "$layout/tickets/.gitignore"
}

stage_gate "$run_dir/head" "$head"
stage_gate "$run_dir/before" "$before"

run_gate() {
  local layout=$1 init=$2
  shift 2
  docker run --rm --user 1000:1000 "--init=$init" -v "$run_dir/$layout:/in:ro" "$image" bash -euc '
    init=$1
    shift
    # exec keeps this PID when bash hands off to unittest.
    if [ "$init" = false ]; then
      test "$$" -eq 1
    else
      test "$$" -ne 1
    fi
    cp -a /in /tmp/work
    cd /tmp/work
    export PDH_TICKET_SH="$PWD/ticket.sh" PYTHONPATH="$PWD/tests/gate" HOME=/tmp
    export GIT_AUTHOR_NAME="PDH test" GIT_COMMITTER_NAME="PDH test"
    export GIT_AUTHOR_EMAIL=pdh@example.invalid GIT_COMMITTER_EMAIL=pdh@example.invalid
    printf "unittest pid=%s uid=%s\n" "$$" "$(id -u)"
    exec python3 -B -m unittest -v "$@"
  ' gate "$init" "$@"
}

run_gate head false test_pdh_worker 2>&1 | tee "$run_dir/gate-no-init.log"
run_gate head true test_pdh_worker 2>&1 | tee "$run_dir/gate-init.log"

before_log="$run_dir/gate-before.log"
before_rc=0
run_gate before false "$lost_test" > "$before_log" 2>&1 || before_rc=$?
cat "$before_log"
if [ "$before_rc" -ne 1 ] ||
    ! grep -Fxq "FAIL: ${lost_test##*.} ($lost_test)" "$before_log" ||
    ! grep -Fq 'self.assertLess(time.monotonic(), deadline)' "$before_log" ||
    ! grep -Fq 'AssertionError:' "$before_log"; then
  echo 'Expected the old scripts to fail the post-kill wait loop' >&2
  exit 1
fi

cat > "$run_dir/scenario.sh" <<'SCENARIO'
set -euo pipefail
script=/in/pdh/scripts/spawn-worker.sh
out=$(mktemp -d /tmp/worker.XXXXXX)
bash "$script" "$out" -- sleep 30

for ((attempt=0; attempt<100; attempt++)); do
  [ ! -s "$out/child-pid.txt" ] || break
  sleep 0.05
done
supervisor=$(cat "$out/pid.txt")
child=$(cat "$out/child-pid.txt")

await_zombie() {
  local pid=$1 state parent attempt
  for ((attempt=0; attempt<100; attempt++)); do
    # The state and parent PID follow the closing parenthesis of comm.
    read -r state parent < <(sed -E 's/^.*\) ([^ ]+) ([0-9]+) .*/\1 \2/' "/proc/$pid/stat")
    if [ "$state" = Z ] && [ "$parent" = 1 ]; then
      printf 'pid=%s state=%s ppid=%s\n' "$pid" "$state" "$parent"
      return
    fi
    sleep 0.05
  done
  printf 'Expected PID %s to be a zombie with parent 1\n' "$pid" >&2
  return 1
}

# Let PID 1 adopt the child before killing it so the supervisor cannot reap it.
kill -KILL "$supervisor"
await_zombie "$supervisor"
kill -KILL "$child"
await_zombie "$child"
wait_rc=0
shown=$(bash "$script" --wait "$out" 0) || wait_rc=$?
printf '%s\n' "$shown"
[ "$wait_rc" -eq 75 ]
[[ "$shown" == "RUNNING pid=$supervisor alive=$1 waited=0s"* ]]
SCENARIO

run_scenario() {
  local layout=$1 expected_alive=$2
  docker run --rm --user 1000:1000 --init=false \
    -v "$run_dir/$layout:/in:ro" -v "$run_dir/scenario.sh:/scenario.sh:ro" "$image" \
    python3 -c '
import os
import subprocess
import sys

assert os.getpid() == 1
subprocess.run(["bash", "/scenario.sh", sys.argv[1]], check=True)
' "$expected_alive"
}

run_scenario head no 2>&1 | tee "$run_dir/scenario-head.log"
run_scenario before yes 2>&1 | tee "$run_dir/scenario-before.log"
printf 'PASS: worker zombie checks (%s vs %s)\n' "$head" "$before"
