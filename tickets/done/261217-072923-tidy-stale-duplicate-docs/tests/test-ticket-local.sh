#!/usr/bin/env bash
set -eu

repo=$(cd -- "$(dirname -- "$0")/../../.." && pwd)
python3 -I - "$repo" "${1:-$repo}" <<'PY'
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import sys


repo, tree = map(Path, sys.argv[1:])
tree = tree.resolve()
skill = "skills/pdh/SKILL.md"
status_test = "tests/gate/test_pdh_status.py"
script_doc = "scripts/README.md"
install = "INSTALL.md"
usage = "USAGE.md"
limits = "docs/known-limits.md"
before = "1986eda5"
failed = False


def run(number, check):
    global failed
    try:
        check()
    except (AssertionError, OSError, subprocess.CalledProcessError) as error:
        reason = str(error).splitlines()[0]
        print(f"C{number} NG {reason}")
        failed = True
    else:
        print(f"C{number} ok")


@lru_cache(maxsize=None)
def read(path):
    return (tree / path).read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def original(path):
    return subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{before}:{path}"], encoding="utf-8"
    )


def section(contents, title):
    heading = f"## {title}"
    assert heading in contents.splitlines(), f"見出しがない: {heading}"
    return contents.split(heading + "\n", 1)[1].split("\n## ", 1)[0].strip()


def line(contents, marker):
    matches = [item for item in contents.splitlines() if marker in item]
    assert len(matches) == 1, f"{marker!r} の行が {len(matches)} 件"
    return matches[0]


def contains(label, contents, *texts):
    for value in texts:
        assert value in contents, f"{label} にない: {value!r}"


def excludes(label, contents, *texts):
    for value in texts:
        assert value not in contents, f"{label} に残っている: {value!r}"


def replace_at(path, old, new):
    excludes(path, read(path), old)
    contains(path, read(path), new)


def candidate1():
    excludes(skill, read(skill), "途中経過はタグで囲まず、ふつうに話す。")
    contains(skill, read(skill), "`next` の `goal:` の問いを確かめる。")
    contains(skill, section(read(skill), "質問と引き継ぎ"),
             "返事を待たずに進めるもの、報告、復唱は囲まない。")
    excludes(status_test, read(status_test), 'assertIn("途中経過はタグで囲まず", skill)')


def candidate2():
    old_intro = "入口は次の2つを起こしません。"
    new_intro = "入口は次の場合に worker を起こしません。"
    old_section = section(original(script_doc), "worker を起こす")
    bullets = old_section.split(old_intro + "\n\n", 1)[1].split("\n\n", 1)[0]
    body = section(read(script_doc), "worker を起こす")
    excludes(script_doc, body, old_intro)
    contains(script_doc, body, new_intro + "\n\n" + bullets + "\n\n")


def candidate3():
    body = section(read(skill), "worker を起こす")
    excludes(skill, body, "workers.implement.engine", "`pm`")
    contains(skill, body, "](../../scripts/README.md#worker-を起こす)")
    body = section(read(script_doc), "worker を起こす")
    contains(script_doc, body, "### 役割ごとの割り当てを変える", "`.pdh-config.json`",
             '"workers": {', '"implement": {"engine": "codex"', "`pm`（PM と同じ）")


def candidate5():
    excludes(usage, read(usage), "`python3 pdh/scripts/pdh.py relabel`")
    contains(usage, read(usage), "](INSTALL.md#既知の移行手順)")
    contains(install, section(read(install), "既知の移行手順"),
             "worktree で作業中のチケットは、更新を取り込んだあと、その worktree で "
             "`python3 pdh/scripts/pdh.py relabel` を1回実行して",
             "ASCII の印に書き換え、commit する。")


def candidate6():
    body = section(read(usage), "Codex を PM にするとき")
    assert re.fullmatch(r"\[[^\]\n]+\]\(INSTALL\.md#stop-hook\)を参照。", body), (
        f"{usage} の Codex を PM にするときの節がリンクだけになっていない"
    )
    contains(install, section(read(install), "Stop hook"),
             "1. 製品のルートで初めて Codex を起動したときに project を信頼する。",
             "2. Codex の `/hooks` を開き、PDH の Stop hook を信頼する。",
             "3. 導入・更新の出力に `note` で始まる `.codex/hooks.json: PDH の hook の項目を足すか書き換える。` "
             "の案内が出たら、適用後に `/hooks` で信頼し直す。")


old_approval = "閉じてよいかを聞く文には今までどおり候補版を示す"
new_approval = "閉じてよいかを聞く文には候補版を示す"


def candidate7():
    prompt = "scripts/report-prompt.txt"
    body = section(read(install), "完了承認の報告を設定する")
    excludes(install, body, original(prompt).splitlines()[0])
    contains(install, body, "](scripts/report-prompt.txt)")
    assert not (tree / "tests/test_report_prompt.py").exists(), "tests/test_report_prompt.py が残っている"
    assert read(prompt) == original(prompt), f"{prompt} が変わった"
    status = "scripts/pdh_status.py"
    marker = "def approval_needs(work, context):"
    old_function = original(status).split(marker, 1)[1].split("\n\n\n", 1)[0]
    contains(status, read(status), marker)
    new_function = read(status).split(marker, 1)[1].split("\n\n\n", 1)[0]
    assert new_function.replace(new_approval, old_approval) == old_function, "approval_needs の処理が変わった"


def l1():
    old = "この欄が入る前の PDH で合意したチケットは `- first-agreement | 完全SHA` のまま通る。"
    new = "回答の欄は 2026-12-02 の d8b67296（#96）で入った。合意した版の `pdh.py` にこの欄の決まりが無いチケットは、`- first-agreement | 完全SHA` のまま通る。"
    replace_at(usage, old, new)


def l6():
    old = "前の版の印のまま書いた記録がある"
    new = "2026-12-04（d353fff2）より前の PDH の日本語の印のまま書いた記録がある"
    replace_at("scripts/pdh.py", old, new)
    replace_at(status_test, old, new)


def l7():
    for old, new in (
        ("以前の版は次の3つを製品に足していた", "2026-12-02 の 3b99fdd3（#98）より前の PDH は、次の3つを製品に足していた"),
        ("以前の案内だけが入っていた", "その PDH の案内だけが入っていた"),
        ("新しい案内の2行が残る", "上の2行が残る"),
    ):
        replace_at(install, old, new)


def l9():
    body = section(read(install), "製品から GitHub coding-bot を外す")
    excludes(install, body, "旧 bot", "この版の `pdh.py status`")
    contains(install, body, "2026-12-15 の 9d3f1d9b で PDH の配布物から GitHub coding-bot を外した。",
             "この版からの `pdh.py status`", "bot が書く", "bot を使っている",
             "bot を外すとき", "bot の文書名")


def l10():
    # 依頼文で C17 にも指定された段落を、AC の順番どおりの C24 でも照合する。
    l17()
    replace_at(install, "以前の `PDH_STOP_HOOK=off` はこの版から効かないため",
               "`PDH_STOP_HOOK=off` は 2026-12-15 の 9d3f1d9b（GitHub issue 216）から効かないため")


def l13():
    for path in (install, "README.md"):
        replace_at(path, "進行中の旧チケット", "進行中の stage 版のチケット")
    replace_at("README.md", "旧チケット用の", "stage 版のチケット用の")


def l14():
    heading = "プロジェクト固有のチェックが旧配置を前提にしているとき"
    body = section(read(install), heading)
    excludes(install, body, "旧配置への参照")
    contains(install, body, "旧配置（stage 版の配置と、2026-11-26 の c5bf6bb1 より前に PDH のスクリプトを製品の `scripts/` に置いていた配置）への参照")
    update_skill = "skills/pdh-update/SKILL.md"
    contains(update_skill, read(update_skill), line(original(update_skill), heading))


def l17():
    paragraph = line(read(script_doc), "- 完了承認の依頼を開いた commit の親から")
    excludes(script_doc, paragraph, "従来")


def l20():
    for path in ("scripts/pdh_status.py", status_test):
        replace_at(path, old_approval, new_approval)


def l23():
    for marker in (
        "- `./ticket.sh start --copy-file <path>`",
        "- チケットの branch で `worktree_copy_files` から外した",
        "- PM が、`type` が `subagent` でない",
        "- Stop hook が会話の触ったチケットとして数えるのは",
        "- 手元のベースのブランチか `.ticket-config.yaml` が無いとき",
    ):
        expected = re.sub(r"従来どおり|今までどおり", "", line(original(limits), marker))
        assert line(read(limits), marker) == expected, f"{limits} の行が期待値と異なる: {marker}"


def l24():
    replace_at(limits, "`scope.md` と `tests/` は従来の規則で照合する",
               "`scope.md` と `tests/` の変更は、今も取り直す差分に数える")
    replace_at(limits, "以前の証拠が通る", "変える前に取った証拠が通る")


def closing_checks():
    result = subprocess.run(
        [sys.executable, "tools/check-links.py"], cwd=tree, capture_output=True, encoding="utf-8"
    )
    detail = (result.stderr or result.stdout).strip().replace("\n", " ")
    assert result.returncode == 0, f"tools/check-links.py の終了値 {result.returncode}: {detail}"
    assert len(read(skill)) <= 8642, f"{skill} が {len(read(skill))} 文字"
    ceiling = line(read(status_test), "self.assertLessEqual(len(skill),")
    assert ceiling.strip() == "self.assertLessEqual(len(skill), 8642)", f"文字数の上限が変わった: {ceiling.strip()}"


def changed_paths():
    paths = subprocess.check_output(
        ["git", "diff", "main...HEAD", "--name-only", "-z"], cwd=tree, encoding="utf-8"
    ).split("\0")
    allowed = {
        install, "README.md", usage, limits, script_doc, "scripts/pdh.py",
        "scripts/pdh_status.py", "scripts/spawn-worker.sh", skill, status_test,
        "tests/test_report_prompt.py",
    }
    extra = sorted(path for path in paths if path and not path.startswith("tickets/") and path not in allowed)
    assert not extra, f"範囲外のファイル: {', '.join(extra)}"


run(1, candidate1)
run(2, candidate2)
run(3, candidate3)
run(4, lambda: replace_at(usage, "新方式のチケットはチケットの worktree で通常の close を使う。",
                          "チケットの worktree で `./ticket.sh close` を実行する"))
run(5, candidate5)
run(6, candidate6)
run(7, candidate7)
run(8, l1)
run(9, lambda: replace_at(script_doc, "欄が入る前の `pdh.py` で合意したチケットは当時の形で通す",
                          "合意した版の `pdh.py` に回答の欄の決まりが無いチケット（2026-12-02 の d8b67296 より前の PDH で合意したもの）は、回答の欄の無い形で通す"))
run(10, lambda: replace_at(script_doc, "検査が入る前に初回合意したチケットは当時の決まりで通す",
                           "合意した版の `pdh.py` にこの検査が無いチケット（2026-12-08 の 0be9a056、GitHub issue 143 より前の PDH で合意したもの）は、この検査をせずに通す"))
run(11, lambda: replace_at(script_doc, "前の版が日本語で書いた記録の印",
                           "2026-12-04 の d353fff2（#107）より前の PDH が日本語で書いた記録の印"))
run(12, lambda: replace_at(install, "前の版の印を書き換え",
                           "2026-12-04 の d353fff2 より前の PDH が日本語で書いた印を今の ASCII の印に書き換え"))
run(13, l6)
run(14, l7)
run(15, lambda: replace_at(install, "以前の PDH が改変したもの",
                           "2026-11-30 の 10bacfd6（#84）より前の PDH が改変したもの"))
run(16, l9)
run(17, l10)
run(18, lambda: replace_at(install, "旧stage方式からの更新", "stage 版からの更新"))
run(19, lambda: replace_at(install, "旧テンプレートの由来をGit履歴で照合するため",
                           "製品の `.ticket-config.yaml` が stage 版のどのテンプレート（`claude/templates/`・`codex/templates/`）から作られたかを Git 履歴で照合するため"))
run(20, l13)
run(21, l14)
run(22, lambda: replace_at(script_doc, "旧版から更新したプロジェクトの SessionStart フックが呼ぶ入口です。いまは何もしません。",
                           "stage 版から更新したプロジェクトの SessionStart フックが呼ぶ入口です（更新が、stage 版の `scripts/pdh-session-hook.sh` を呼ぶ行をこのファイルに向ける）。何もしません。"))
run(23, lambda: replace_at(script_doc, "従来の `test-failed` や `needs-request` などから `open-request` に変わります",
                           "この回の1行目の `reason=` は、agent の番の理由（`test-failed`、`needs-request` ほか）ではなく `open-request` です"))
run(24, l17)
run(25, lambda: replace_at(script_doc, "今までどおり返答の `<request>` だけで通します",
                           "返答の `<request>` だけで通します"))
run(26, lambda: replace_at(script_doc, "終わっていなければ今までどおり `waiting=worker`",
                           "終わっていなければ `waiting=worker`"))
run(27, l20)
run(28, lambda: replace_at("scripts/spawn-worker.sh", "--wait の表示も従来どおり",
                           "--wait の表示も再開しないときと同じ"))
run(29, lambda: replace_at(limits, "直す前の版で stage 版か旧配置から今の配置へ更新した製品",
                           "2026-12-17 の 09355335（GitHub issue 223 の直し）より前の PDH で、stage 版か 2026-11-26 の c5bf6bb1 より前の配置から今の配置へ更新した製品"))
run(30, l23)
run(31, l24)
run(32, closing_checks)
run(33, changed_paths)
sys.exit(int(failed))
PY
