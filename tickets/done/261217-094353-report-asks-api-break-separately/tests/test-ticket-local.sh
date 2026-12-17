#!/usr/bin/env bash
# GitHub issue 253: the default report prompt asks about breaking changes to a public API separately.
set -euo pipefail

if command -v claude >/dev/null || command -v codex >/dev/null; then
    echo "Run with claude and codex off PATH." >&2
    exit 1
fi

ticket=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git rev-parse --show-toplevel)
cd "$repo"
mkdir -p "$ticket/tmp"
scratch=$(mktemp -d "$ticket/tmp/issue-253.XXXXXX")
agreed=7baad43652b197960f44804bcb9b68669a0e007e
base=$(git merge-base HEAD main)
export GIT_AUTHOR_NAME='PDH test' GIT_COMMITTER_NAME='PDH test'
export GIT_AUTHOR_EMAIL='pdh@example.invalid' GIT_COMMITTER_EMAIL='pdh@example.invalid'

stage_gate() {
    local gate=$1 version=$2
    mkdir -p "$gate"/{pdh,tickets,tests/gate,scripts}
    cp -R integration/. "$gate/"
    cp "$(bash tools/ticket-sh.sh)" "$gate/ticket.sh"
    cp -R scripts checks skills "$gate/pdh/"
    if [[ $version == agreed ]]; then
        # The product change of this ticket is the prompt alone, so put the agreed prompt next to the current
        # scripts (which also hold changes merged from main) to see the new test fail without the added line.
        git show "$agreed:scripts/report-prompt.txt" > "$gate/pdh/scripts/report-prompt.txt"
    fi
    cp tests/gate/test_pdh*.py "$gate/tests/gate/"
    ln -s current-ticket "$gate/current_ticket"
    printf '/tmp/\n' > "$gate/.gitignore"
    printf '*/tmp/\ndone/*/tmp/\n' > "$gate/tickets/.gitignore"
}

gate_tests() (
    cd "$1"
    shift
    PYTHONPATH=tests/gate python3 -B -m unittest -v "$@" 2>&1
)

# AC 1: one line after the DB line holds (1)-(5); the other six lines are those of the agreed version.
python3 - "$agreed" <<'PY'
import subprocess, sys
agreed = sys.argv[1]
before = subprocess.run(["git", "show", f"{agreed}:scripts/report-prompt.txt"], check=True,
                        capture_output=True, text=True).stdout.splitlines()
after = open("scripts/report-prompt.txt", encoding="utf-8").read().splitlines()
db = next(index for index, line in enumerate(before) if "「DB の変更」の欄" in line)
added = after[db + 1]
if after[:db + 1] + after[db + 2:] != before:
    sys.exit("The other lines of scripts/report-prompt.txt changed")
required = {
    "(1)": ["外部に公開している API を互換の無い形で変えたなら「API の非互換の変更」の欄を必ず設ける"],
    "(2)": ["変わる API（エンドポイント・関数・引数・返り値・エラー）", "変更前と後", "影響を受ける利用者",
            "移行の手順と期間", "戻し方と戻せなくなる点"],
    "(3)": ["製品の外のプログラムか利用者が呼ぶか読み書きする入口", "ネットワーク越しに呼ぶエンドポイント",
            "ライブラリとして公開している関数・クラス・型", "コマンドの引数と出力",
            "利用者が書く設定やデータのファイルの形式", "製品の中だけで使う関数と内部の形式は含まない"],
    "(4)": ["変更前の使い方のままの呼び出し側が自分の側を変えないと動かなくなるか結果が変わる変更",
            "消す・名前を変える", "必須の引数を足す", "引数・返り値・エラーの型・意味・形式や既定の動きを変える",
            "省略できる引数や新しい入口を足すだけの変更は含まない"],
    "(5)": ["閉じてよいかとは別の質問番号で聞き", "返答も progress.md に記録する"],
}
for part, texts in required.items():
    for text in texts:
        if text not in added:
            sys.exit(f"{part}: {text!r} is not in the added line")
print(f"Added line {db + 2} holds (1)-(5); the other {len(before)} lines are unchanged")
PY

stage_gate "$scratch/gate-agreed" agreed
stage_gate "$scratch/gate-candidate" candidate
new=test_pdh_status.StatusTest.test_approval_default_prompt_asks_separately_about_breaking_api_changes

# AC 2: the new test fails with the prompt of the agreed version.
log="$scratch/agreed.log"
rc=0
gate_tests "$scratch/gate-agreed" "$new" > "$log" 2>&1 || rc=$?
if [[ $rc == 0 ]] || ! grep -q "^FAIL: test_approval_default_prompt_asks_separately_about_breaking_api_changes" "$log"; then
    cat "$log"
    echo "Expected $new to fail on ${agreed:0:8}" >&2
    exit 1
fi
printf 'Expected failure on %s: %s failed subtests\n' "${agreed:0:8}" "$(grep -c '^FAIL: ' "$log")"

# AC 2 and 4: the candidate passes the new test, the approval tests (including prompts.report) and the
# test that bounds the number of needs lines of each step.
gate_tests "$scratch/gate-candidate" "$new"
gate_tests "$scratch/gate-candidate" -k approval test_pdh_status
gate_tests "$scratch/gate-candidate" \
    test_pdh_status.StatusTest.test_each_missing_record_comes_with_the_form_of_the_line_to_write

# AC 4: this ticket leaves the existing test functions unchanged. Compare with the base the branch
# merged last, so that changes merged from main are not counted as this ticket's.
python3 - "$base" <<'PY'
import ast, subprocess, sys
base = sys.argv[1]

def bodies(source):
    return {f"{cls.name}.{node.name}": ast.dump(node) for cls in ast.parse(source).body if isinstance(cls, ast.ClassDef)
            for node in cls.body if isinstance(node, ast.FunctionDef)}

path = "tests/gate/test_pdh_status.py"
before = bodies(subprocess.run(["git", "show", f"{base}:{path}"], check=True, capture_output=True, text=True).stdout)
after = bodies(open(path, encoding="utf-8").read())
changed = sorted(name for name in before if after.get(name) != before[name])
added = sorted(set(after) - set(before))
if changed:
    sys.exit(f"{path}: changed since {base}: {changed}")
print(f"Unchanged since {base[:8]}: {len(before)} functions in {path}; added: {added}")
PY
echo "issue 253 ticket checks passed"
