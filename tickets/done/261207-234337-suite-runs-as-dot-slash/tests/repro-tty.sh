#!/bin/bash
# 端末から打った回と、もう1度起こす回が 10 秒で終わらない回の再現。
# 使い方: bash repro-tty.sh <repo> <commit> <空の作業ディレクトリ> <ontty.py>
set -u
repo=$1 rev=$2 W=$3 ontty=$4
header=$(cd "$repo" && git show "$rev:install.py" | python3 -c 'import sys,re; src=sys.stdin.read(); ns={}; exec(re.search(r"^SUITE_HEADER = .*$", src, re.M).group(0), ns); print(ns["SUITE_HEADER"])')
printf 'sleep 11\n' > "$W/slowenv"
run_case() { # name shebang tty(yes/no) command env...
  local name=$1 shebang=$2 tty=$3 cmd=$4; shift 4
  local p="$W/$name"; mkdir -p "$p/scripts" "$p/pdh"
  (cd "$repo" && git archive "$rev" scripts) | tar -x -C "$p/pdh"
  printf '%s\n%s\necho "flags=$- body ran"\nexit 0\n' "$shebang" "$header" > "$p/scripts/test-all.sh"; chmod +x "$p/scripts/test-all.sh"
  (cd "$p" && git init -q && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -qm init)
  local rc
  if [ "$tty" = yes ]; then (cd "$p" && env "$@" python3 "$ontty" $cmd > "$W/$name-out.txt" 2>&1 < /dev/null); rc=$?
  else (cd "$p" && env "$@" $cmd > "$W/$name-out.txt" 2>&1 < /dev/null); rc=$?; fi
  echo "$rev | $name | tty=$tty | $cmd | rc=$rc records=$(ls "$p/.git/pdh-suite/"*.txt 2>/dev/null | wc -l | tr -d ' ') | $(grep -m1 -o 'flags=[^ ]*' "$W/$name-out.txt")"
}
run_case i-tty "#!/bin/bash -i" yes ./scripts/test-all.sh HOME="$W"
run_case i-notty "#!/bin/bash -i" no ./scripts/test-all.sh HOME="$W"
run_case plain-tty "#!/bin/bash" yes ./scripts/test-all.sh HOME="$W"
run_case m-tty "#!/bin/bash -m" yes ./scripts/test-all.sh HOME="$W"
run_case m-bash-tty "#!/bin/bash -m" yes "/bin/bash scripts/test-all.sh" HOME="$W"
run_case m-notty "#!/bin/bash -m" no ./scripts/test-all.sh HOME="$W"
run_case slow-bashenv "#!/bin/bash" no ./scripts/test-all.sh HOME="$W" BASH_ENV="$W/slowenv"
