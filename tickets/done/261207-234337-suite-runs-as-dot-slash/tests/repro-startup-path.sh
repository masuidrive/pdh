#!/bin/bash
# 反例の読み手 review-1 が選んだ場面の再現。(a) BASH_ENV のファイルが PATH の先頭に別の bash を足す、(b) macOS の #!/usr/bin/env bash -l（path_helper が PATH を並べ替える）。
# 使い方: bash repro-startup-path.sh <repo> <commit> <空の作業ディレクトリ>。commit の scripts/ を使い捨ての製品の pdh/scripts/ に入れ、./scripts/test-all.sh を2回打って記録の数を出す。
set -u
repo=$1 rev=$2 W=$3
mkdir -p "$W/altbin"
printf '#!/bin/bash\nexec -a "$0" /bin/bash "$@"\n' > "$W/altbin/bash"; chmod +x "$W/altbin/bash"
echo "export PATH=$W/altbin:\$PATH" > "$W/bashenv"
header=$(cd "$repo" && git show "$rev:install.py" | python3 -c 'import sys,re; src=sys.stdin.read(); ns={}; exec(re.search(r"^SUITE_HEADER = .*$", src, re.M).group(0), ns); print(ns["SUITE_HEADER"])')
run_case() { # name shebang env...
  local name=$1 shebang=$2; shift 2
  local p="$W/$name"; mkdir -p "$p/scripts" "$p/pdh"
  (cd "$repo" && git archive "$rev" scripts) | tar -x -C "$p/pdh"
  printf '%s\n%s\nexit 0\n' "$shebang" "$header" > "$p/scripts/test-all.sh"; chmod +x "$p/scripts/test-all.sh"
  (cd "$p" && git init -q && git add -A && git -c user.name=t -c user.email=t@example.invalid commit -qm init)
  local rcs=""
  for i in 1 2; do
    (cd "$p" && env "$@" ./scripts/test-all.sh > "$W/$name-out$i.txt" 2>&1); rcs="$rcs rc$i=$? "
    rcs="$rcs records=$(ls "$p/.git/pdh-suite/"*.txt 2>/dev/null | wc -l | tr -d ' ') passed=$(grep -c 'Suite passed' "$W/$name-out$i.txt")"
  done
  echo "$rev | $name | $rcs"
}
run_case a-bashenv "#!/usr/bin/env bash" PATH=/usr/bin:/bin BASH_ENV="$W/bashenv"
run_case a-control "#!/usr/bin/env bash" PATH="$W/altbin:/usr/bin:/bin"
if [ "$(uname)" = Darwin ]; then
  run_case b-login "#!/usr/bin/env bash -l" HOME="$W" PATH="$W/altbin:/usr/bin:/bin"
  run_case b-control "#!/usr/bin/env bash" HOME="$W" PATH="$W/altbin:/usr/bin:/bin"
fi
