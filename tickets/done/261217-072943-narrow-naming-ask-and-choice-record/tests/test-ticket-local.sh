#!/usr/bin/env bash
# GitHub issue 252 の AC 1〜5 を照合する。引数に木のディレクトリを渡すと、その木の文書で C1・C2・C5 を照合する
# （C3・C4 はいつも repo の HEAD と main の共通の祖先の差分を見る）。
set -eu

repo=$(cd -- "$(dirname -- "$0")/../../.." && pwd)
python3 -I - "$repo" "${1:-$repo}" <<'PY'
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

repo, tree = (Path(p).resolve() for p in sys.argv[1:])
skill = "skills/pdh/SKILL.md"
status_test = "tests/gate/test_pdh_status.py"
limits = "docs/known-limits.md"
failed = False


def run(number, check):
    global failed
    try:
        check()
    except (AssertionError, OSError, subprocess.CalledProcessError, StopIteration) as error:
        reason = (str(error) or type(error).__name__).splitlines()[0]
        print(f"C{number} NG {reason}")
        failed = True
    else:
        print(f"C{number} ok")


def git(*args):
    return subprocess.check_output(["git", "-C", str(repo), *args], encoding="utf-8")


def read(path):
    return (tree / path).read_text(encoding="utf-8")


def item(text, section, prefix):
    body = text.split(f"## {section}", 1)[1].split("\n## ", 1)[0]
    return next(line for line in body.splitlines() if line.startswith(prefix))


base = git("merge-base", "main", "HEAD").strip()


def c1():
    line = item(read(skill), "記録と文面の言葉", "- その分野の開発者がふつうに書く呼び名を使う。")
    assert "新しい呼び名が要るときは先に利用者に確かめ" not in read(skill), "古い文が残っている"
    for kept in ("その分野の開発者がふつうに書く呼び名を使う。",
                 "英語の術語に漢字や和語を当てた呼び名（endpoint を「受け口」、version を「版」など）を新しく作らない。",
                 "定着した外来語と英語の識別子はそのまま使う。",
                 "見つけた造語はその場で直す。"):
        assert kept in line, f"残す文が無い: {kept}"
    assert "製品の文書にある呼び名は PM が使う。" in line, "製品の文書にある呼び名を使う文が無い"
    assert "文書に無く本人にしか決められない呼び名だけ、先に利用者に確かめる。" in line, "確かめる場面を絞る文が無い"


def c2():
    line = item(read(skill), "質問と引き継ぎ", "- 聞く必要があるか。")
    for kept in ("依頼・Brief・PDH 原則・`AGENTS.md`・記録（前の返事を含む）・今の振る舞い・調べれば分かる事実で答えが1つに決まるなら、",
                 "聞かずに選ぶ。",
                 "聞くのは、それでも答えが1つに決まらないときと、本人しか知らない値や事情だけにする。"):
        assert kept in line, f"変えない文が無い: {kept}"
    assert ("AC の扱いが変わる選択と前の返事をもとにした選択だけ、選んだことと決めた決まり（ファイルと行）を "
            "`progress.md` に1行書く。") in line, "書く場面を絞る文が無い"
    # 試験の関数が新しい文面を調べていることを、木の skills を使い捨ての repo の pdh/ に写して回して確かめる
    # 後片付けで消さない（チケットの tmp/ は git が無視する）
    scratch = repo / "tickets/261217-072943-narrow-naming-ask-and-choice-record/tmp"
    scratch.mkdir(parents=True, exist_ok=True)
    if True:
        work = Path(tempfile.mkdtemp(prefix="c2-", dir=scratch))
        # tools/test-shared-gate.sh と同じく、木の skills と repo の scripts・checks を pdh/ に、gate の試験を tests/gate に写す
        shutil.copytree(tree / "skills", work / "pdh/skills")
        for name in ("scripts", "checks"):
            shutil.copytree(repo / name, work / "pdh" / name)
        (work / "tests/gate").mkdir(parents=True)
        for path in (repo / "tests/gate").glob("test_pdh*.py"):
            shutil.copy(path, work / "tests/gate" / path.name)
        result = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "-q",
             "test_pdh_status.SkillTest.test_skill_records_choices_when_the_rules_determine_the_answer"],
            cwd=work / "tests/gate", capture_output=True, encoding="utf-8")
        assert result.returncode == 0, "test_skill_records_choices_when_the_rules_determine_the_answer が落ちた"


def changed_lines(path):
    removed, added = [], []
    for line in git("diff", "--unified=0", base, "HEAD", "--", path).splitlines():
        if line.startswith("-") and not line.startswith("---"):
            removed.append(line[1:])
        elif line.startswith("+") and not line.startswith("+++"):
            added.append(line[1:])
    return removed, added


def c3():
    removed, added = changed_lines(skill)
    assert len(removed) == 2 and len(added) == 2, f"SKILL.md の変わった行が2行でない（-{len(removed)} +{len(added)}）"
    assert removed[0].startswith("- その分野の開発者がふつうに書く呼び名を使う。"), "呼び名の項の外が変わった"
    assert removed[1].startswith("- 聞く必要があるか。"), "聞く必要があるか。の項の外が変わった"
    for word in ("確かめ", "聞"):
        before = sum(line.count(word) for line in removed)
        after = sum(line.count(word) for line in added)
        assert after <= before, f"「{word}」が増えた（{before} から {after}）"


def c4():
    names = git("diff", "--name-only", f"{base}...HEAD").split()
    outside = sorted(n for n in names if not n.startswith("tickets/"))
    assert set(outside) <= {skill, status_test, limits}, f"ほかのファイルが変わった: {outside}"
    removed, added = changed_lines(limits)
    assert len(removed) == 1 and len(added) == 1, "known-limits の変わった行が1行でない"
    old, new = removed[0].split(" / "), added[0].split(" / ")
    assert old[0].startswith("- PM が依頼者に聞いた問いと、聞かずに選んだこと"), "聞かずに選んだことの行でない"
    assert len(old) == len(new), "欄の数が変わった"
    differ = [i for i, (a, b) in enumerate(zip(old, new)) if a != b]
    assert differ == [2], f"回避の欄の外が変わった: {differ}"
    assert "`progress.md` に書いた選択（AC の扱いが変わる選択と前の返事をもとにした選択）だけ" in new[2], "回避の欄に書いた選択だけが並ぶことが無い"
    assert "ほかの選択は記録にも合意の依頼にも出ない" in new[2], "ほかの選択が出ないことが無い"


def c5():
    length = len(read(skill))
    assert length <= 8642, f"SKILL.md が {length} 文字"
    ceiling = "self.assertLessEqual(len(skill), 8642)"
    assert ceiling in (tree / status_test).read_text(encoding="utf-8"), "上限の数が 8642 でない"
    assert ceiling in git("show", f"{base}:{status_test}"), "main の上限の数が 8642 でない"


for number, check in enumerate((c1, c2, c3, c4, c5), 1):
    run(number, check)
sys.exit(1 if failed else 0)
PY
