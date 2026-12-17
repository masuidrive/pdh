#!/usr/bin/env bash
set -euo pipefail

exec python3 - "$0" "$@" <<'PY'
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ticket_dir = Path(sys.argv[1]).resolve().parents[1]
repo = Path(subprocess.check_output(
    ["git", "rev-parse", "--show-toplevel"], cwd=ticket_dir, text=True,
).strip())
tree = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo
progress = tree / ticket_dir.relative_to(repo) / "progress.md"
file_issue = tree / "skills/pdh-file-issue/SKILL.md"
readme = tree / "scripts/README.md"
gate_path = "checks/closed-with-acceptance.sh"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def contains(source, *phrases):
    for phrase in phrases:
        require(phrase in source, f"「{phrase}」がない")


def read(path):
    return path.read_text(encoding="utf-8")


def choice(candidate):
    pattern = rf"^- choice \| 候補 {candidate}（[^\n]+ \| [^\n]+"
    require(re.search(pattern, read(progress), re.M), f"候補 {candidate} の choice の行がない")


def c1():
    contains(read(file_issue), "チケットの作業中に見つけたバグでなければ、2つを満たしても起票する。")
    choice("11")


def c2():
    implementation = read(tree / "skills/pdh/references/implementation.md")
    section = re.search(r"^## 試験を選ぶ\n(.*?)(?=^## |\Z)", implementation, re.M | re.S)
    require(section, "「試験を選ぶ」の節がない")
    paragraphs = re.split(r"\n\s*\n", section[1])
    paragraph = next((p for p in paragraphs if "「制約: 」で始め" in p), "")
    require(paragraph, "制約の試験を置く段落がない")
    first_sentence = paragraph.split("。", 1)[0]
    require("チケットで受け入れた制約" in first_sentence and "再現できるなら" in first_sentence,
            "段落の1文目にチケットで受け入れた制約と再現の条件がそろっていない")
    contains(first_sentence, "AC に書いて合意した制約", "PDH-review-counterexample",
             "AC を満たして残る制約", "完了の承認で受け入れる制約")
    contains(paragraph, "起票の代わりに known-limits に書いた行には試験を足さない")
    require(re.search(r"\[[^\]\n]+\]\(\.\./\.\./pdh-file-issue/SKILL\.md(?:#[^)\s]+)?\)", paragraph),
            "制約の段落に pdh-file-issue/SKILL.md へのリンクがない")


def c3():
    source = read(file_issue)
    require(
        '`- 何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り: 試験名か「試験なし」`'
        in source.splitlines(),
        "known-limits の行の形がない",
    )
    contains(source, "見張りにはすでにある試験の名前か「試験なし」を書く。")
    require(re.search(r"起票より少ない手間で済むように[^。\n]*見張りのために試験は足さない。", source),
            "試験を足さない文に理由がない")


def c4():
    contains(read(tree / "scripts/pdh_worker.py"),
             "def watched_settings():", "def settings_digest(path):",
             "watched = {str(path): settings_digest(path) for path in watched_settings()}",
             '(run / "watched.json").write_text(',
             'watched = json.loads(text(run_directory(worker) / "watched.json")',
             "if settings_digest(Path(path)) != digest:")
    contains(read(readme),
             "終わりを受け取った `wait` が checkout を消し、checkout の変更と、利用者の設定"
             "（`settings.json` と `$CODEX_HOME/config.toml`。Codex が自分で足す project の信頼は除く）"
             "が起こしたときから変わったことを `note:` で知らせます。",
             "読み手を起こしたときの利用者の設定ファイルのパスと SHA-256 は、出力のディレクトリの `watched.json` に置きます。",
             "`wait` はそのファイルを読んで設定に変更があれば知らせます。")
    choice("13・14")


def c5():
    contains(read(readme), "書き込み可にすると、PM が Stop hook の信頼の記録を書き換えられるようになります。")
    choice("15")


def c6():
    contains(read(tree / "checks/check-headers.sh"),
             "if [[ ! $rule =~ ^'# check:'[[:space:]]*[^[:space:]] || ! $reason =~ ^'# why:'[[:space:]]*[^[:space:]] ]]; then",
             'echo "$path: 冒頭に「# check: 何を違反とするか」「# why: なぜ止めるか」をこの順で書いてください。" >&2\n'
             "        exit 1")
    choice("16")


def c7():
    source = read(tree / gate_path)
    function = re.search(r"^has_gate\(\) \{\n(.*?)^\}", source, re.M | re.S)
    require(function and function[1].strip() == 'git cat-file -e "$1:pdh/checks/closed-with-acceptance.sh" 2>/dev/null',
            "has_gate が検査ファイルの存在確認だけになっていない")
    require("pdh_judge" not in source and not re.search(r"^\s*#.*judge", source, re.M | re.I),
            "judge の参照が残っている")


def git(directory, *args):
    return subprocess.run(["git", "-C", str(directory), *args], text=True, capture_output=True, check=True).stdout


def observe_gate(clone, scratch, label, source, tickets):
    guard = '    uses_gate "$ticket" || continue\n'
    require(source.count(guard) == 1, f"{label} の uses_gate の呼び出しを特定できない")
    probe = '''    if uses_gate "$ticket"; then
        printf 'pass\\t%s\\n' "$ticket"
    else
        printf 'skip\\t%s\\n' "$ticket"
        continue
    fi
'''
    script = clone / "pdh/checks" / f"observe-{label}.sh"
    script.write_text(source.replace(guard, probe), encoding="utf-8")
    result = subprocess.run(["bash", str(script)], cwd=clone, capture_output=True, text=True)
    (scratch / f"{label}.stdout").write_text(result.stdout, encoding="utf-8")
    (scratch / f"{label}.stderr").write_text(result.stderr, encoding="utf-8")
    (scratch / f"{label}.status").write_text(f"{result.returncode}\n", encoding="utf-8")

    observed = {}
    for line in result.stdout.splitlines():
        outcome, _, ticket = line.partition("\t")
        require(outcome in {"pass", "skip"} and ticket in tickets and ticket not in observed,
                f"{label} の観測行が不正（{line}）")
        observed[ticket] = outcome
    require(observed.keys() == tickets, f"{label} で uses_gate の結果が出ていないチケットがある")
    require(result.returncode in {0, 42}, f"{label} が終了値 {result.returncode} で失敗")
    return result.returncode, {name for name, outcome in observed.items() if outcome == "pass"}


def c8():
    baseline = git(repo, "merge-base", "main", "HEAD").strip()
    head = git(repo, "rev-parse", "HEAD").strip()
    tmp = ticket_dir / "tmp"
    tmp.mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="gate-compare-", dir=tmp))
    clone = scratch / "repo"
    try:
        git(repo, "clone", "--shared", "--no-checkout", str(repo), str(clone))
        git(clone, "checkout", "--detach", head)
        tickets = {
            path.removesuffix("/ticket.md")
            for path in git(clone, "ls-files", "-z", "--", "tickets/done/*/ticket.md").split("\0")
            if path and "-CANCELED-" not in Path(path).parent.name
        }
        old = observe_gate(clone, scratch, "before", git(repo, "show", f"{baseline}:{gate_path}"), tickets)
        new = observe_gate(clone, scratch, "candidate", read(tree / gate_path), tickets)
        require(old[0] == new[0], f"終了値が異なる（{old[0]} / {new[0]}）")
        require(old[1] == new[1], f"uses_gate を通ったチケットが異なる（{len(old[1] ^ new[1])} 件）")
        require(new[1], "uses_gate を通ったチケットがない")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise ValueError(f"{error}（比較用ディレクトリ {scratch.name}）") from error


failed = False
for number, check in enumerate((c1, c2, c3, c4, c5, c6, c7, c8), 1):
    try:
        check()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"C{number} NG {str(error).splitlines()[0]}")
        failed = True
    else:
        print(f"C{number} ok")
sys.exit(int(failed))
PY
