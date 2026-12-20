"""The PM's signal that the current step is done: check what the step still lacks, then start what a machine can.

`next` asks the same questions as `status`. It can start readers with material built from the
records and the diff. Once the AC evidence is in place, it starts the necessary readers and
the full suite together. It also reports what the PM or the human has to supply.

It says which record exists and at which commit something was run. It never says that a step is done.
"""
import argparse
from functools import partial
import hashlib
import os
from pathlib import Path
import sys
import time

import pdh
import pdh_status
import pdh_worker

NEXT = pdh_status.NEXT
WRITE_BRIEF = f"{pdh_status.BRIEF_GUIDE} を読み、{pdh.BRIEF} を書いて commit する"
DIFF_LIMIT = 150_000  # characters of diff put into a reader's material; beyond it the reader runs git itself
# How often a reader is started for one ticket. This table is where the numbers are kept:
# the AC are read once before the agreement, another way of proceeding is asked for once, the whole
# diff is read once (after a fix only the fix is read, as often as there are fixes), and a
# counterexample is looked for once per piece of work.
# The fix after a reading is read as often as there are fixes, up to pdh_status.REREADS times; one more takes the human's answer.
ONCE = {"ac-read": "AC の通読は合意の前に1回", "alternatives": "別の進め方を聞くのは合意の前に1回",
        "diff-full": "差分の全体を読むのは1回", "counterexample": "反例を新しく探すのは作業ごとに原則1回"}
ROLE = {"ac-read": "ac-read", "alternatives": "alternatives", "diff-full": "review", "diff-fix": "review",
        "counterexample": "review", "implement": "implement"}
WORDS = {pdh_worker.EX_NOINPUT: "no-request", pdh_worker.EX_UNAVAILABLE: "no-cli",
         pdh_worker.EX_NOPERM: "out-of-order", pdh_worker.EX_CONFIG: "config"}
DIFF_FINDINGS = (
    "AC に照らして次の5つだけを探してください。このリポジトリは読んで構いません。\n\n"
    "1. AC どおりに動かない所（実装の抜け、誤った条件や分岐）。\n"
    "2. 失敗を成功として通す所。\n"
    "3. 初回合意の版でできていたことが落ちる所。\n"
    "4. 通るが何も確かめていない試験。\n"
    "5. AC より多いことをしているコード（AC に無い場面のための分岐や仕組み、AC と関係のない変更）。\n\n"
    "指摘ごとに、ファイルと行、5つのどれか、AC のどの項目に反するか"
    "（(3) は代わりに、初回合意の版で動き今の版で動かない手順）、起きる場面を書いてください。"
    "指摘が無ければ、読んだ範囲と判断の理由を書いてください。\n\n"
    "AC に無い使われ方を探して挙げないでください。新しい要件は足さないでください。"
    "実装者の説明は、この資料に入れていません。")
FIX_FINDINGS = (
    "まず、前の指摘を1件ずつ、修正の差分で直ったか（直った／直っていない／判断できない）を根拠のファイルと行と一緒に書いてください。"
    "次に、修正の差分が新しく持ち込んだものだけを探してください。差分の全体を探し直すことはしません。\n\n"
    + DIFF_FINDINGS)
# What each reader is asked for. The wording is what skills/pdh/SKILL.md had the PM tell a subagent.
ASKS = {
    "ac-read": (
        "下の Product Brief と今回の完了条件（AC）を読み、次の3つを返してください。このリポジトリは読んで構いません。\n\n"
        "1. このチケットが終わると、誰が何をできるようになるか。\n"
        "2. 結果の代わりに手段を書いた AC、外から観察できない AC、コードや仕様と食い違う前提。AC ごとに、原文と理由を書く。\n"
        "3. Brief の「使う人」と「完成時の操作と結果」に書かれた場面のうち、AC が扱っていない場面。\n\n"
        "作り方の案と、依頼者が AC の前提を確かめた記録は、この資料に入れていません。"),
    "alternatives": (
        "下の依頼の原文、Product Brief、今回の完了条件（AC）を読み、次の4つを返してください。\n\n"
        "1. 依頼や issue に書かれた直し方にとらわれずに見立てた根本の原因と、その確かめ方。"
        "バグでない依頼なら、Brief のどの文がまだ満たされていないかと、その確かめ方。\n"
        "2. 同じ原因から起きている、起票先で開いている issue と known-limits の行。"
        "Git の origin が github.com なら、その起票先の issue を gh で読んで構いません。"
        "それ以外は tickets/ の done を除くチケットを読んでください。下に挙げる known-limits のファイルも読んで構いません。"
        "読めなかったものは、無いと書かずに読めなかったと書いてください。\n"
        "3. 直す広さの違う案。作らない案、今の AC より狭い案、今の AC、同じ原因をまとめて直す広い案を挙げ、"
        "意味のある違いが無い広さは理由を書いて省いてください。\n"
        "4. 案ごとの効き目（根本の原因を取り除くか、それをどう確かめるか）と変更コスト"
        "（導入後も保守するコードと仕組み、元に戻す難しさ）。依頼者の待ち時間か計算料金が選択を左右するときは別に書いてください。"),
    "diff-full": (
        "下の Product Brief、今回の完了条件（AC）、既知の制約と、このチケットの差分の全体を読んでください。\n\n"
        + DIFF_FINDINGS),
    # A reader of a fix goes on with the conversation of the reader before it, which holds the Brief, the AC and its findings.
    "diff-fix": (
        "あなたの前の指摘を受けて、実装が直されました。下の、前に読んだ版から今の版までの修正の差分を読んでください。\n\n"
        + FIX_FINDINGS),
    # A new reader of a fix: the AC were changed by a re-agreement, or the earlier conversation cannot go on.
    "diff-fix-new": (
        "前に差分を読んだ読み手の指摘を受けて、実装が直されました。下の Product Brief、今回の完了条件（AC）、既知の制約、"
        "前の読み手の結果と、前に読まれた版から今の版までの修正の差分を読んでください。\n\n"
        + FIX_FINDINGS),
    "counterexample": (
        "下の Product Brief、今回の完了条件（AC）、既知の制約と、候補版の差分（テストコードを含む）を読み、"
        "AC の試験は通るのに AC を満たしていない場面を1つ選んでください。AC の外の場面は選ばないでください。\n\n"
        "選んだ場面、その場面が反する AC、利用者と同じ入口から試す手順、何が見えれば失敗かを返してください。\n\n"
        "試してよい環境は、このリポジトリの作業ツリーと、その中で起動できるものです。外部のサービスと本番のデータには触れません。\n\n"
        "実装者の合否の判断、試験の結果、依頼者が閉じるかどうかの判断は、この資料に入れていません。"),
}
REVIEW_TURNS = ("counterexample", "diff-review", "reread-limit", "reread-allowed")
# Keep a stopped implementation in view before recording evidence or starting readers and the suite.
AFTER_BUILD = ("evidence", "checks", *REVIEW_TURNS, "suite")
TITLES = {"ac-read": "合意の前に AC を読む", "alternatives": "別の進め方を返す", "diff-full": "差分の全体を読む",
          "diff-fix": "修正の差分を読む", "counterexample": "反例を1つ選ぶ"}


class Outcome:
    def __init__(self, waiting, reason, command=None, *, did="none", done=None, needs=None, error=None, detail=None):
        self.waiting, self.reason, self.command, self.did = waiting, reason, command, did
        self.done, self.needs, self.error, self.detail = done, needs, error, detail
        self.additional = []
        self.guidance = []


def read(path):
    try:
        return (pdh.ROOT / path).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None


def known_limits():
    """The documents of accepted limits that the gate lists and the product has."""
    listed = read(pdh.PROSE) or ""
    return [(name, text) for name in (line.strip() for line in listed.splitlines())
            if name and not name.startswith("#") and (text := read(name)) is not None]


def diff_section(work, base, head):
    paths = pdh.changed_paths(base, head) - {f"{work}/{name}" for name in pdh.RECORDS}
    files = sorted(pdh.reader_paths(paths, head))
    heading = f"## 差分（{base}..{head}。チケットの記録のファイルを除く）\n\n"
    if not files:
        return heading + "差分は無い。\n"
    text = pdh.git("diff", "--no-renames", base, head, "--", *files).decode("utf-8", errors="replace")
    command = f"git diff --no-renames {base} {head} -- <ファイル>"
    listing = "".join(f"- {name}\n" for name in files)
    if len(text) > DIFF_LIMIT:
        return (heading + f"差分が {len(text)} 文字あるので、ここには入れていない。`{command}` で読む。変わったファイル:\n\n"
                + listing)
    return heading + f"変わったファイル:\n\n{listing}\n```diff\n{text}```\n"


def goal_sections(work):
    scope = read(f"{work}/scope.md") or ""
    criteria = "".join(f"{line}\n" for line in scope.splitlines() if line.startswith("- "))
    return (f"## Product Brief（{pdh.BRIEF}）\n\n{read(pdh.BRIEF) or ''}\n"
            f"## 今回の完了条件（AC。{work}/scope.md）\n\n{criteria}")


def material(kind, work, head, base=None, request=None, tree=None, previous_results=None):
    """Everything a reader is given, built from the records. The PM writes none of it.

    `tree` is the checkout of a reader of a fix that goes on with the earlier reader's conversation: it is given
    only where to read and the fix, since its conversation holds the rest."""
    if tree is not None:
        return (f"pdh-material: kind={kind}\n今回の checkout: {tree}（対象の commit {head}）。前の回の checkout は消してある。\n"
                f"# 依頼: {TITLES[kind]}\n\n{ASKS[kind]}\n\n{diff_section(work, base, head)}\n対象の commit: {head}\n").encode("utf-8")
    ask = ASKS["diff-fix-new"] if kind == "diff-fix" else ASKS[kind]
    parts = [f"pdh-material: kind={kind}\n# 依頼: {TITLES[kind]}\n\n{ask}\n"]
    if request is not None:
        parts.append(f"## 依頼の原文\n\n{request.rstrip()}\n")
    parts.append(goal_sections(work))
    if previous_results is not None:
        parts.append(previous_results)
    if kind == "alternatives":
        names = [name for name in pdh_status.known_limits_paths() if (pdh.ROOT / name).is_file()]
        parts.append(f"## 既知の制約のファイル（{pdh.PROSE}）\n\n" +
                     ("".join(f"- {name}\n" for name in names) if names else "該当するファイルは見つからなかった。\n"))
    if kind in ("diff-full", "diff-fix", "counterexample"):
        limits = known_limits()
        parts.append("## 既知の制約\n\n" + ("".join(f"### {name}\n\n{text.rstrip()}\n\n" for name, text in limits)
                                         if limits else "記録された制約は無い。\n"))
        parts.append(diff_section(work, base, head))
        if kind == "counterexample":
            parts.append(f"## チケットの試験\n\n今回のチケットの試験は `{work}/tests/` にある。\n")
    parts.append(f"対象の commit: {head}\n")
    return "\n".join(parts).encode("utf-8")


recorded = pdh_status.recorded


def criteria_at(work, revision):
    try:
        return sorted(line for line in pdh.scope_at_agreement(work, revision).decode("utf-8").splitlines() if line.startswith("- "))
    except pdh.GateError:
        return None


def result_of(worker):
    return pdh_worker.display(pdh_worker.run_directory(worker) / "result.md")


def previous_review_results(readings, notes):
    parts = ["## 前の読み手の結果\n"]
    for worker in readings:
        name = worker["name"]
        result = read(pdh_worker.run_directory(worker) / "result.md")
        if result is None:
            result = f"{name} の result.md が残っていないため、その指摘を新しい読み手に渡していない。\n"
            notes.append(result.rstrip("\n"))
        parts.append(f"### {name}\n\n{result}")
    return "\n".join(parts)


EARLY = 2.0  # seconds `next` waits after a start, to see a worker that ended at once
PM_ENGINE = [None]  # --pm-engine, passed on to every worker this run starts


def start_worker(kind, located, body, request, base=None, more=None, resume=None, *, early_checks=None):
    work = located.work
    if os.environ.get(pdh_worker.WORKER_MARK):
        return Outcome("agent", "refused", error="from-worker", detail=pdh_worker.from_worker())
    try:
        started = pdh_worker.launch(ROLE[kind], body, request, ticket=work, pm_engine=PM_ENGINE[0], resume=resume,
                                    extra={"kind": kind, "ticket": work, "base": base, "source": "next", **(more or {})})
    except pdh_worker.WorkerError as error:
        if error.code == pdh_worker.EX_TEMPFAIL:
            return Outcome("worker", "worker-running", needs=pdh_status.one_line(error))
        detail, word = pdh_status.one_line(error), WORDS.get(error.code, "worker")
        if error.code == pdh_worker.EX_UNAVAILABLE and not error.missing_cli:
            word = "launch-failed"  # the CLI is there; starting it failed
        if kind == "implement" and error.code == pdh_worker.EX_UNAVAILABLE:
            detail += "。" + pdh_status.SAME_ENGINE
        if kind == "alternatives" and error.code == pdh_worker.EX_UNAVAILABLE and error.missing_cli:
            detail += ('。PM と別の engine の CLI が無い環境では、.pdh-config.json に '
                       '`{"workers": {"alternatives": {"engine": "pm"}}}` を書くと、PM と同じ engine で読み手を起こせる')
        return Outcome("agent", "refused", error=word, detail=detail)
    if started["note"]:
        located.notes.append(started["note"])
    digest = hashlib.sha256(body).hexdigest()
    wait = pdh_status.wait_command(located, started["name"])
    outcome = Outcome("worker", None, wait, did="started-worker",
                   done=(f"worker {started['name']}（{kind}、engine={started['engine']}）を commit {started['commit']} で起こした"
                         + (f"（{resume['name']} の会話を再開した）" if resume else "") + "。"
                         f"渡した資料は {started['dir']}/prompt.md（役割の文を除いた資料の sha256={digest}）"
                         + (f"、差分の起点は {base}" if base else "")),
                   needs=f"{wait} を実行する。`RUNNING`（終了コード 75）が返ったら、同じコマンドをそのまま呼び直す"
                         "（1回の待ちは最大 150 秒。失敗ではない）。出力は捨てない: 終わり方と結果の場所は、その出力の1行目にある")
    if early_checks is None:
        check_early_starts([(started, outcome)])
    else:
        early_checks.append((started, outcome))
    return outcome


def check_early_starts(starts):
    # Check for login and sandbox failures within one grace period after all launches.
    try:
        early = float(os.environ.get("PDH_NEXT_EARLY_SECONDS", EARLY))
    except ValueError:
        early = EARLY
    deadline = time.monotonic() + early
    for started, outcome in starts:
        run = pdh_worker.run_directory(started)
        while time.monotonic() < deadline and not (run / "rc.txt").exists():
            time.sleep(0.1)
        code = pdh_worker.text(run / "rc.txt").strip()
        if code not in ("", "0"):
            cause = pdh_worker.cause_of(run)
            outcome.waiting, outcome.reason = "agent", "worker-failed"
            outcome.needs = (
                f"起こした worker {started['name']} は、すぐに 0 以外（rc={code}）で終わった。"
                + (f"原因: {cause}。" if cause else "") + f"{outcome.command} で終わり方を受け取る")


def used(kind, worker, then):
    return Outcome("agent", "read-used",
                   needs=f"{ONCE[kind]}で、記録に {worker['name']}（commit {worker['commit']}）がある。もう一度は起こさない。"
                         f"結果は {result_of(worker)}。{then}")


def suite_pass(work, head, detail):
    pdh.atomic_text(pdh.ROOT / work / "suite-pass", f"{head}\n")
    return Outcome("agent", None, f'git add {work}/suite-pass && git commit -m "Record suite-pass"', did="ran-test",
                   done=f"{detail}。{work}/suite-pass に {head} を書いた",
                   needs=f"{work}/suite-pass を commit し、{NEXT} をもう一度実行する")


def suite_change_detail(run):
    try:
        with (run / "stderr.txt").open(encoding="utf-8", errors="replace") as stderr:
            for line in stderr:
                if line.startswith(pdh.SUITE_TREE_CHANGED):
                    return line.removeprefix(pdh.SUITE_TREE_CHANGED).strip()
    except OSError:
        pass
    return ""


def suite_turn(located, unmet, context, *, start=False):
    """Start or receive the suite under one lock, even if HEAD has moved to an earlier step."""
    work = located.work
    _, _, git_dir = pdh_worker.places(work)
    record_path = git_dir / "pdh-workers" / pdh_worker.RECORD
    if not start and not record_path.is_file():
        return None
    with pdh_worker.Locked(git_dir, record_path):
        record = pdh_worker.read_record(record_path)
        pending = next((entry for entry in record["workers"] if entry.get("role") == "suite"
                        and entry.get("ticket") == work and entry.get("state") == "RUNNING"), None)
        if not pending and not start:
            return None
        head = pdh.git("rev-parse", "HEAD").decode().strip()
        if pending:
            name = pending["name"]
            if pdh_worker.observed(pending) == "RUNNING":
                return Outcome("worker", "worker-running", pdh_status.wait_command(located, name))
            run = pdh_worker.run_directory(pending)
            rc = pdh_worker.text(run / "rc.txt").strip()
            tested = pending["commit"]
            covers_head = head == tested
            if not covers_head and head == context.get("head") and "agreement" in context:
                try:
                    allowed = context.get("allowed")
                    if allowed is None:
                        allowed = pdh.exclusions(work, head)
                        if agreed := context.get("agreed"):
                            _, deliverables, prose = pdh.implementation_changes(
                                work, agreed, pdh.BaseComparison(work, head), allowed)
                            allowed -= prose | deliverables
                    pdh_status.check_suite_revision(work, tested, head, allowed, context["agreement"])
                    covers_head = True
                except pdh.GateError:
                    pass
            if not covers_head:
                needs = f"全体試験の worker を起こしたときから HEAD が変わった（{pending['commit']} → {head}）"
                # inspect sets agreed after checking the form of the first-agreement line.
                if unmet.key == "agreement-shape" and context.get("agreed"):
                    needs += f"。{unmet.action}"
                outcome = Outcome("agent", "head-changed", NEXT, needs=needs)
            elif rc == "0":
                try:
                    checked, _, _ = pdh.check_tree(work, pending["agreed"])
                    if checked != head:
                        raise pdh.GateError("全体試験の worker を起こしたときから HEAD が変わった")
                    outcome = suite_pass(work, tested, f"commit {tested} の全体試験が exit 0 で終わった。出力は {pdh.display(run)}")
                except pdh.GateError as error:
                    outcome = Outcome("agent", "test-failed", needs=pdh_status.one_line(error))
            else:
                end = f"exit {rc}" if rc else "終了コードなし"
                done = f"commit {tested} の全体試験が {end} で止まった。出力は {pdh.display(run)}"
                needs = f"出力を確認し、{NEXT} をもう一度実行する"
                first_line = pending.get("first_line")
                change = suite_change_detail(run) if rc else ""
                if change:
                    done += f"。{change}"
                elif rc and first_line is not None:
                    first_line = first_line.replace("\r", r"\r")
                    done += f"。{pdh.SUITE} の1行目は `{first_line}`"
                    needs = ("全体試験の標準エラー（出力のディレクトリの stderr.txt）の最初に"
                             "1行目のプログラムの誤りがあれば、本体の試験は回っておらず、1行目を直せば本体が回る。"
                             + needs)
                outcome = Outcome("agent", "test-failed", did="ran-test", done=done, needs=needs)
            pending.update(state="DONE" if rc == "0" else "FAILED", exit_code=int(rc) if rc else None,
                           ended_at=pdh_worker.timestamp())
            pdh_worker.write_record(record_path, record)
            return outcome

        try:
            with pdh.ticket_validation("test", work, context["agreed"],
                                       deadline=context["lock_deadline"]) as (_, checked, _, _, _, notices):
                if checked != head or head != context["head"]:
                    raise pdh.GateError("全体試験の前の検査中に HEAD が変わった")
                comparison = pdh.BaseComparison(work, head)
                try:
                    comparison.check_merge(work)
                except pdh.GateError as error:
                    # Match ready's message, including whitespace in filenames.
                    return Outcome("agent", "test-failed", needs=str(error))
                _, described = pdh.suite_environment()
                result = pdh.suite_result(head, described)
                commit = pdh.passed_result(result)
                if commit and os.environ.get("PDH_SUITE_RERUN") != "1" and not pdh.suite_dirty():
                    outcome = suite_pass(work, head, f"commit {commit} の全体試験の記録を使用した。記録は {pdh.display(result)}")
                else:
                    worker = pdh_worker.launch_suite(work, head, context["agreed"], record_path, record)
                    wait = pdh_status.wait_command(located, worker["name"])
                    outcome = Outcome("worker", None, wait, did="started-worker",
                                      done=f"commit {head} の全体試験を worker {worker['name']} で起こした",
                                      needs=f"{wait} を実行する。RUNNING（75）が返ったら同じコマンドをもう一度実行する")
        except pdh.ValidationLockTimeout:
            raise
        except pdh.GateError as error:
            return Outcome("agent", "test-failed", needs=pdh_status.one_line(error))
        outcome.guidance.extend(notices)
        return outcome


def diff_turn(args, located, unmet, context, notes, early_checks):
    work, head = located.work, context["head"]
    comparison = context["comparison"]
    readings = recorded(work, ("diff-full", "diff-fix"))
    if not any(worker["kind"] == "diff-full" for worker in readings):
        base = comparison.base(context["agreed"])
        return start_worker("diff-full", located, material("diff-full", work, head, base), "next:diff-full", base,
                            early_checks=early_checks)
    last = readings[-1]
    deliverables_only = context["deliverables_only"]
    if pdh.review_changes(work, last["commit"], context["allowed"], comparison, deliverables_only=deliverables_only):
        more = None
        limit = pdh_status.reread_limit(work, context["allowed"], comparison, deliverables_only=deliverables_only)
        if limit:
            # Past the readings of a fix that are started here, one more takes the human's answer and the PM's word.
            if not limit["by"]:
                return Outcome("human", "reread-limit", needs=unmet.action if unmet.key == "reread-limit" else
                               f"修正の差分を {len(limit['names'])} 回読ませた。次を読ませるかは、人間（依頼者）に決めてもらう")
            if not args.allow_reread:
                return Outcome("agent", "needs-allow", f"{NEXT} --allow-reread",
                               needs=f"人の返事（{limit['by']}）が記録にある。もう1回読ませるなら next= のコマンドを実行する")
            more = {"allowed_by": limit["by"]}
        base = comparison.base(last["commit"])
        notes.append(f"差分の全体は {readings[0]['name']} が読んだので、{base} からの修正の差分だけを渡した")
        # The reader before goes on and checks its own findings, unless a re-agreement changed the AC it read against.
        resume = (pdh_worker.continuing("review", last, PM_ENGINE[0])
                  if criteria_at(work, last["commit"]) == criteria_at(work, head) else None)
        tree = str(pdh_worker.absolute(resume["tree"])) if resume else None
        results = None if resume else previous_review_results(readings, notes)
        body = material("diff-fix", work, head, base, tree=tree, previous_results=results)
        return start_worker("diff-fix", located, body, "next:diff-fix", base, more, resume,
                            early_checks=early_checks)
    return used("diff-full", last,
                "製品はその版から変わっていない。指摘を直すなら直して commit し、"
                "AC ごとの証拠と `counterexample` の行を今の版で取り直してから、"
                f"{NEXT} で修正の差分だけを読ませる。直さないなら、evidence.md の `## diff-review` に "
                f"`- {pdh.SECTIONS['diff-review']}` を1行書いて commit する。"
                f"{pdh_status.DIFF_REVIEW_GUIDANCE}")


def counterexample_turn(located, context, early_checks):
    work, head = located.work, context["head"]
    comparison = context["comparison"]
    earlier = recorded(work, ("counterexample",))
    if not earlier:
        base = comparison.base(context["agreed"])
        return start_worker("counterexample", located, material("counterexample", work, head, base),
                            "next:counterexample", base, early_checks=early_checks)
    outcome = used("counterexample", earlier[-1],
                   "選ばれた反例を利用者と同じ入口で試す。修正のあとは、既知の再現手順で旧版で失敗した操作と通常の操作を照合する。"
                   f"evidence.md の `## counterexample` に `- {pdh.SECTIONS['counterexample']}` を1行書いて commit する。"
                   f"{pdh_status.COUNTEREXAMPLE_GUIDANCE}")
    for reader in reversed(recorded(work, ("diff-full", "diff-fix"))):
        try:
            current = not pdh.review_changes(work, reader["commit"], context["allowed"], comparison,
                                             deliverables_only=context["deliverables_only"])
        except pdh.GateError:
            continue
        if current and (pdh_worker.run_directory(reader) / "result.md").is_file():
            outcome.guidance.append(f"今の製品を読んだ差分の読み手の結果は {result_of(reader)}")
            break
    outcome.guidance.append("反例を試した結果・差分の読み手の指摘・全体試験の結果がそろってから、直すことと AC を変える問いを一度にまとめる")
    return outcome


def post_evidence(args, located, unmet, context, notes):
    early_checks, outcomes = [], []

    def attempt(action, *params):
        try:
            result = action(*params)
            if result is not None:
                outcomes.append(result)
        except OSError as error:
            refused = pdh_worker.refused_write(error)
            outcomes.append(Outcome("agent", "refused", error="sandbox" if refused else "internal",
                                    detail=refused or pdh_status.one_line(error)))
        except (pdh.GateError, pdh_worker.WorkerError, ValueError, RuntimeError) as error:
            outcomes.append(Outcome("agent", "refused", error="internal", detail=pdh_status.one_line(error)))

    if unmet.key == "counterexample":
        attempt(counterexample_turn, located, context, early_checks)
        diff = context.get("diff_turn")
        if diff and (diff.key == "diff-review" or (diff.key == "reread-allowed" and args.allow_reread)):
            attempt(diff_turn, args, located, diff, context, notes, early_checks)
    else:
        attempt(diff_turn, args, located, unmet, context, notes, early_checks)

    started = [outcome for outcome in outcomes if outcome.did == "started-worker"]
    if not started:
        return next((outcome for outcome in outcomes if outcome.error), outcomes[0])

    def suite_if_needed():
        try:
            pdh_status.check_suite_pass(located.work, context["head"], context["allowed"], context["agreement"])
        except pdh.GateError:
            try:
                return suite_turn(located, unmet, context, start=True)
            except pdh.ValidationLockTimeout as error:
                return Outcome("agent", None, error="busy", detail=f"全体試験を起こさなかった。{error}")

    attempt(suite_if_needed)

    check_early_starts(early_checks)
    primary = started[0]
    primary.additional = [outcome for outcome in outcomes if outcome is not primary
                          and (outcome.error or outcome.did != "none"
                               or outcome.reason in ("test-failed", "head-changed", "worker-running"))]
    if any(outcome.waiting == "worker" for outcome in (primary, *primary.additional)):
        primary.waiting, primary.reason = "worker", None
    return primary


def advance(args, located, unmet, context, notes):
    work, key, head = located.work, unmet.key, context.get("head")
    before_agreement = key in ("ac-records", "human-agreement") and not context.get("agreed")

    if args.alternatives:
        if not before_agreement:
            needs = "別の進め方を聞くのは、AC を書いてから初回合意を記録するまでのあいだ"
            if key == "agreement-shape" and context.get("agreed"):
                needs += f"。{unmet.action}"
            return Outcome(unmet.waiting, "out-of-order", needs=needs)
        earlier = recorded(work, ("alternatives",))
        if earlier:
            return used("alternatives", earlier[-1], pdh_status.RECORD_ALTERNATIVES)
        if read(pdh.BRIEF) is None:
            return Outcome("agent", "needs-pm", needs=WRITE_BRIEF)
        return start_worker("alternatives", located, material("alternatives", work, head, request=args.alternatives),
                            "next:alternatives")

    if args.request is not None:
        if key in ("scope", "agreement-shape", "ac-records", "human-agreement", "checklist", "start", "close"):
            return Outcome(unmet.waiting, "out-of-order", pdh_status.move(unmet) if key == "start" else None,
                           needs=f"実装の worker は、まだ起こさない。先に要る記録: {unmet.missing}。{unmet.action}")
        # Each fix goes on with the conversation of the implementation before it.
        earlier = recorded(work, ("implement",))
        body = (args.request + "\n\n" + goal_sections(work)).encode("utf-8")
        return start_worker("implement", located, body, args.request_path,
                            resume=pdh_worker.continuing("implement", earlier[-1] if earlier else None, PM_ENGINE[0]))

    if key == "ac-records" and not context.get("agreed"):
        try:
            confirmed = {fields[1] for fields in pdh.progress_records(work, head, "ac-check", pdh.AC_CHECK_FORMAT)}
            unconfirmed = sorted(context["scope"] - confirmed)
            if unconfirmed:
                return Outcome("agent", "needs-pm",
                               needs="AC の前提を実物で確かめ、progress.md に `ac-check` の行を1行ずつ書いて commit する。行が無い AC: "
                                     + " / ".join(unconfirmed))
            alternatives = list(pdh.progress_records(work, head, "alternatives", pdh.ALTERNATIVES_FORMAT))
            if not alternatives:
                earlier = recorded(work, ("alternatives",))
                if earlier:
                    return used("alternatives", earlier[-1], pdh_status.RECORD_ALTERNATIVES)
                if read(pdh.BRIEF) is None:
                    return Outcome("agent", "needs-pm", needs=WRITE_BRIEF)
                return Outcome("agent", "needs-pm")
            reading = list(pdh.progress_records(work, head, "ac-read", pdh.AC_READING_FORMAT))
        except pdh.GateError as error:
            return Outcome("agent", "needs-pm", needs=f"progress.md の行の形を直して commit する（{pdh_status.one_line(error)}）")
        if not reading:
            earlier = recorded(work, ("ac-read",))
            if earlier:
                return used("ac-read", earlier[-1], "progress.md に `ac-read` の行を書いて commit する")
            if read(pdh.BRIEF) is None:
                return Outcome("agent", "needs-pm", needs=WRITE_BRIEF)
            return start_worker("ac-read", located, material("ac-read", work, head), "next:ac-read")

    if key == "product":
        return Outcome("agent", "needs-request",
                       f"{NEXT} --request <依頼ファイル>",
                       needs=f"実装は worker が行う。依頼をファイルに書いて {NEXT} --request <依頼ファイル> を実行する")

    stopped = pdh_status.stopped_implementation(work) if key in AFTER_BUILD else None
    if stopped:
        return Outcome("agent", "implement-stopped", f"{NEXT} --request <依頼ファイル>",
                       needs=f"実装の worker {stopped[0].get('name')} が止めた（{stopped[1]}。結果は {stopped[2]}）。"
                             f"止めた理由を解消する。依頼を出し直す（{NEXT} --request <依頼ファイル>）か、AC を変えるなら人に聞く")

    if key in REVIEW_TURNS:
        return post_evidence(args, located, unmet, context, notes)
    if key == "suite":
        return suite_turn(located, unmet, context, start=True)

    if key == "ready":
        return Outcome("agent", "needs-pm", needs=f"ready が止まった理由を担当するステップで直して commit し、{NEXT} をもう一度実行する")

    if key == "start":
        return Outcome("agent", "needs-start", unmet.command, needs=unmet.action)
    if key == "close":
        return Outcome("agent", "nothing-missing", "./ticket.sh close",
                       needs="調べた記録に欠けは無い。チケットの worktree で next= のコマンドを実行する")
    if unmet.waiting == "human":
        return Outcome("human", "needs-human", needs=unmet.action)
    return Outcome("agent", "needs-pm", needs=unmet.action)


def main(argv, *, deadline):
    parser = argparse.ArgumentParser(prog="pdh.py next", description=__doc__.splitlines()[0])
    parser.add_argument("--ticket-dir", metavar="DIR", help="ticket directory; defaults to the target of current-ticket")
    parser.add_argument("--request", metavar="FILE", help="依頼を書いたファイル。実装の worker を起こす")
    parser.add_argument("--alternatives", metavar="FILE",
                        help="依頼の原文を書いたファイル。合意の前に、別の進め方を返す役を起こす")
    parser.add_argument("--allow-reread", action="store_true",
                        help="修正の差分を、上限を越えてもう1回読ませる。上限のあとに閉じた人間宛ての依頼が記録にあるときだけ受ける")
    parser.add_argument("--pm-engine", choices=pdh_worker.ENGINES, help="PM が動いている engine。worker の入口へ渡す")
    args = parser.parse_args(argv)
    PM_ENGINE[0] = args.pm_engine
    name, step, notes = "none", "none", []
    try:
        for option in ("request", "alternatives"):
            given = getattr(args, option)
            if given is None:
                continue
            path = Path(given).resolve()
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, ValueError) as error:
                raise pdh_status.Failed("no-request", f"--{option} のファイルを読めない: {given}: {error}") from None
            if not text.strip():
                raise pdh_status.Failed("no-request", f"--{option} のファイルが空: {given}")
            setattr(args, option, text)
            args.request_path = pdh_worker.display(path, filename_only_outside=True)
            setattr(args, f"{option}_file", str(path))
        located = pdh_status.locate(args.ticket_dir)
        code = pdh_status.unlocated(located, "pdh-next")
        if code is not None:
            return code
        name = Path(located.work).name
        copy_problem = pdh_status.copied_file_problem(located.work) if located.elsewhere else None
        if located.elsewhere and not copy_problem:
            forwarded = [item for option in ("request", "alternatives") if getattr(args, option) is not None
                         for item in (f"--{option}", getattr(args, f"{option}_file"))]
            if args.pm_engine:
                forwarded += ["--pm-engine", args.pm_engine]
            if args.allow_reread:
                forwarded.append("--allow-reread")
            return pdh_status.elsewhere(located, "next", forwarded, deadline=deadline)
        notes, context = located.notes, {"lock_deadline": deadline}
        unmet, first = pdh_status.examine(located, notes, context,
                                          ready_check=partial(pdh_status.run_ready, deadline=deadline),
                                          parallel_readers=args.request is None and not args.alternatives,
                                          copy_problem=copy_problem)
        step, missing = unmet.step, unmet.missing
        blocked = unmet.key in pdh_status.AGENT_BLOCKERS
        if blocked:
            outcome = Outcome("agent", "needs-pm", needs=unmet.action)
        elif first:
            waiting, missing, action = first
            outcome = Outcome(waiting, "worker-running" if waiting == "worker" else "result-unreceived", action,
                              needs="worker の結果を受け取ってから、" + NEXT + " をもう一度実行する")
        else:
            outcome = (None if args.request is not None or args.alternatives else suite_turn(located, unmet, context))
            if outcome is None:
                outcome = advance(args, located, unmet, context, notes)
            elif outcome.waiting != "worker" and unmet.key in REVIEW_TURNS:
                launch_notes = []
                started = advance(args, located, unmet, context, launch_notes)
                if started.did == "started-worker":
                    started.reason = outcome.reason or started.reason
                    started.additional.append(outcome)
                    notes.extend(launch_notes)
                    outcome = started
        if outcome.error:
            raise pdh_status.Failed(outcome.error, outcome.detail)
        recorded = pdh_status.human_requests(located.work, context)
        asking = [] if first or blocked else recorded[1]
        stale_needs = pdh_status.stale_request_needs(recorded[2])
        needs = []
        if not first and outcome.waiting != "worker":
            needs = pdh_status.forms(unmet.key, located.work, context.get("agreed"))
            if unmet.key == "approval":
                needs += pdh_status.approval_needs(located.work, context)
        reflected = None
        if outcome.waiting == "human" and not first:
            # The same judgment as `status`: an answer that leaves the agent something to record is the agent's turn.
            reflected = pdh_status.human_turn(located.work, "human", missing, outcome.needs or "",
                                              [], notes, context, unmet.key, recorded)
            if reflected[0] == "agent":
                outcome.waiting, outcome.reason, outcome.needs, missing = "agent", "answered", reflected[2], reflected[1]
    except pdh.ValidationLockTimeout as error:
        print(f"pdh-next: ticket={name} step={step} did=none waiting=none error=busy")
        print(f"detail: {error}")
        return pdh_status.FAILED
    except pdh_status.Failed as failed:
        print(f"pdh-next: ticket={name} step={step} did=none waiting=none error={failed.word}")
        print(f"detail: {failed.detail}")
        return pdh_status.FAILED
    except OSError as error:
        refused = pdh_worker.refused_write(error)
        print(f"pdh-next: ticket={name} step={step} did=none waiting=none error={'sandbox' if refused else 'internal'}")
        print(f"detail: {refused or pdh_status.one_line(error)}")
        return pdh_status.FAILED
    except (pdh.GateError, pdh_worker.WorkerError, ValueError, RuntimeError) as error:
        print(f"pdh-next: ticket={name} step={step} did=none waiting=none error=internal")
        print(f"detail: {pdh_status.one_line(error)}")
        return pdh_status.FAILED
    waiting_for_request = bool(asking) and outcome.waiting == "agent"
    waiting = "human" if waiting_for_request else outcome.waiting
    reason = "open-request" if waiting_for_request else outcome.reason
    reason_field = f" reason={reason}" if reason else ""
    print(f"pdh-next: ticket={name} step={step} did={outcome.did} waiting={waiting}{reason_field} "
          f"next={outcome.command or ('ask-human' if outcome.waiting == 'human' else 'write-record')}")
    for line in goal_sections(located.work).splitlines():
        print(f"goal: {line}")
    print("goal: このステップでしたことは、Brief と AC のどの行に向かっていたか。"
          "どの行にも向かっていないものは、消すか、known-limits か別のチケットの候補に回す")
    for item in (outcome, *outcome.additional):
        if item.done:
            print(f"did: {item.done}")
    print(f"missing: {missing}")
    for line in stale_needs:
        print(f"needs: {line}")
    for item in (outcome, *outcome.additional):
        if item.error:
            print(f"needs: {item.error}: {item.detail}")
        elif item.needs:
            print(f"needs: {item.needs}")
        for line in item.guidance:
            print(f"needs: {line}")
    if not first and outcome.waiting != "worker":
        for line in needs:
            print(f"needs: {line}")
        if reflected and outcome.waiting == "human":
            extra = reflected[3]
        elif asking:
            work_reason = f"（reason={outcome.reason}）" if waiting_for_request and outcome.reason else ""
            extra = ["開いている依頼: " + "、".join(f"{entry['id']} {entry['subject']}" for entry in asking)
                     + f"（人の返事を待っている）。返事を待つあいだに進められる作業{work_reason}: 上の needs: のとおり"]
        else:
            extra = pdh_status.reagreement_request_needs(unmet.key, context.get("agreed"))
        for line in extra:
            print(f"needs: {line}")
    for note in notes:
        print(f"note: {note}")
    print("note: next が言うのは、記録の有無と、何をどの commit で実行したかまで。ステップが済んだとは言わない。"
          "worker の DONE も、依頼どおりかを示さない")
    return pdh_status.EXIT[waiting]
