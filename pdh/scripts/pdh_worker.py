#!/usr/bin/env python3
"""Start a worker on the Claude or Codex CLI and report how it ended.

The PM passes a role and a request file. Which engine runs the role, how the prompt
reaches that CLI, and where its result lands are decided here.
"""

import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import itertools
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys
import tomllib


class WorkerError(Exception):
    def __init__(self, code, message, *, missing_cli=False):
        super().__init__(message)
        self.code = code
        self.missing_cli = missing_cli  # the engine's CLI is not on PATH: nothing was started


ROOT = Path(__file__).resolve().parents[2]
SPAWN = Path(__file__).resolve().with_name("spawn-worker.sh")
ENTRY = "python3 pdh/scripts/pdh.py worker"
CONFIG = ".pdh-config.json"
CONFIG_KEYS = {"pm_engine", "workers", "order_check", "prompts"}
# What the entry does with a start that is out of the flow's order: refuse it, or start it and say so.
ORDER_CHECKS = ("refuse", "warn")
RECORD = "workers.json"
WORKER_MARK = "PDH_WORKER"
ENGINES = ("claude", "codex")
# "other" is the engine the PM is not running on, "pm" is the PM's own engine.
ENGINE_CHOICES = (*ENGINES, "pm", "other")
# The stage releases ran the implementation on the engine the PM does not use and the
# readers on the PM's engine, so that a reader never shares an engine with the implementer.
ROLES = {
    "implement": {"engine": "other", "effort": "medium"},
    "review": {"engine": "pm", "effort": "high"},
    "ac-read": {"engine": "pm", "effort": "high"},
    "alternatives": {"engine": "other", "effort": "medium"},
}
SUITE = "全体試験は最後の版で `pdh.py next` が回すので、自分では回さず、変更に関わる試験に絞って回します。"
TEST_GUIDANCE = ("既存試験で拾える違反なら追加0件。漏れを拾える最も軽い層で既存試験を広げるか代表例を一つ足す。"
                 "他の層や条件へは、そこでしか起きない失敗があるときだけ広げる。遅い試験の常設前に時間を測り、軽い試験で拾えない失敗を示す。"
                 "ticket test は今回の AC や反例の実機操作・計測・故障再現に使う。")
READER = ("あなたは、依頼者の会話を引き継いでいない読み手です。下の依頼に書かれた資料とこのリポジトリだけから判断し、"
          "製品のファイルと利用者の設定（~/.claude・~/.codex）は変えません。" + SUITE)
INSTRUCTIONS = {
    "implement": ("あなたは実装の担当です。実装と試験の選び方は pdh/skills/pdh/references/implementation.md に従います。"
                  + SUITE + TEST_GUIDANCE + "チケットの `tests/` に置きます。"
                  "製品と試験は commit します。commit できなかったら、理由と変えたファイルを結果の冒頭に書きます。"
                  "次のどれかが要ると分かったら、その部分は作らずに止め、結果の1行目を `stop: <理由>` にします（関係しない作業は続けます）: "
                  "AC・範囲・合意した判断の変更、DB や他者が使う契約（API・CLI・ファイルの形式）の変更、"
                  "新しく公開する入口（endpoint・CLI のサブコマンド）や権限の変更、credential が無くて1経路も確かめられない、"
                  "既存の試験が落ちて直し方が立たない。"),
    "review": READER,
    "ac-read": READER,
    "alternatives": READER,
}
CLOSING = "最後のメッセージが、そのまま依頼者に渡る結果になります。したこと、確かめたこと、確かめていないことを分けて書いてください。"
# Each CLI exports these to the commands it runs.
PM_MARKERS = {"claude": ("CLAUDECODE",), "codex": ("CODEX_THREAD_ID",)}
# sysexits.h: the PM can tell "call again" (75) from a request that could not be carried out.
# 77 (EX_NOPERM) is a start that the flow's order does not allow yet.
EX_NOINPUT, EX_UNAVAILABLE, EX_TEMPFAIL, EX_NOPERM, EX_CONFIG = 66, 69, 75, 77, 78
STATES = {"DONE": 0, "FAILED": 1, "KILLED": 3, "EMPTY": 4, "LOST": 5, "RUNNING": EX_TEMPFAIL, "RESUMING": EX_TEMPFAIL}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
WIDTH = 200


def git(*args, check=True, directory=ROOT, input=None):
    result = subprocess.run(["git", "-C", str(directory), *args], input=input, capture_output=True, text=True, check=False)
    if result.returncode:
        if check:
            raise WorkerError(EX_CONFIG, f"git {args[0]} が失敗した: {result.stderr.strip()}")
        return None
    return result.stdout.strip()


def read_config(*, check_keys=False):
    path = ROOT / CONFIG
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise WorkerError(EX_CONFIG, f"{CONFIG}: JSON として読めない: {error}") from error
    if check_keys and (not isinstance(config, dict) or set(config) - CONFIG_KEYS):
        raise WorkerError(EX_CONFIG, f"{CONFIG}: 使えるキーは {', '.join(sorted(CONFIG_KEYS))}")
    return config if isinstance(config, dict) else {}


def report_prompt(config):
    """Validate the prompts section and return the report override, if present."""
    prompts = config.get("prompts", {})
    if not isinstance(prompts, dict) or set(prompts) - {"report"}:
        raise WorkerError(EX_CONFIG, f"{CONFIG}: prompts に書けるのは report")
    if "report" not in prompts:
        return None
    report = prompts["report"]
    if not isinstance(report, list) or not report or any(not isinstance(line, str) or not line for line in report):
        raise WorkerError(EX_CONFIG, f"{CONFIG}: prompts.report は空でない文字列の配列")
    return report


def load_config():
    config = read_config(check_keys=True)
    if "pm_engine" in config and config["pm_engine"] not in ENGINES:
        raise WorkerError(EX_CONFIG, f"{CONFIG}: pm_engine は {' / '.join(ENGINES)}")
    if config.get("order_check", ORDER_CHECKS[0]) not in ORDER_CHECKS:
        raise WorkerError(EX_CONFIG, f"{CONFIG}: order_check は {' / '.join(ORDER_CHECKS)}")
    workers = config.get("workers", {})
    if not isinstance(workers, dict) or set(workers) - set(ROLES):
        raise WorkerError(EX_CONFIG, f"{CONFIG}: workers に書ける役割は {', '.join(ROLES)}")
    for role, entry in workers.items():
        if not isinstance(entry, dict) or set(entry) - {"engine", "model", "effort"}:
            raise WorkerError(EX_CONFIG, f"{CONFIG}: workers.{role} に書けるのは engine / model / effort")
        if "engine" in entry and entry["engine"] not in ENGINE_CHOICES:
            raise WorkerError(EX_CONFIG, f"{CONFIG}: workers.{role}.engine は {' / '.join(ENGINE_CHOICES)}")
        for key in ("model", "effort"):
            # Each CLI validates the value itself; this only keeps it one plain argument.
            if key in entry and not (isinstance(entry[key], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:\[\]-]*", entry[key])):
                raise WorkerError(EX_CONFIG, f"{CONFIG}: workers.{role}.{key} は空白を含まない文字列")
    report_prompt(config)
    return config


def pm_engine(explicit, config, environ):
    """Return the PM's engine and where that answer came from."""
    stated = (("--pm-engine", explicit), ("環境変数 PDH_PM_ENGINE", environ.get("PDH_PM_ENGINE")),
              (f"{CONFIG} の pm_engine", config.get("pm_engine")))
    for source, value in stated:
        if value:
            if value not in ENGINES:
                raise WorkerError(EX_CONFIG, f"{source} は {' / '.join(ENGINES)} のどちらか（今の値: {value}）")
            return value, source
    found = {engine: [name for name in names if environ.get(name)] for engine, names in PM_MARKERS.items()}
    present = [engine for engine, names in found.items() if names]
    if len(present) == 1:
        return present[0], f"環境変数 {found[present[0]][0]}"
    markers = "、".join(f"{engine} は {' / '.join(names)}" for engine, names in PM_MARKERS.items())
    seen = "両方ある" if present else "どちらも無い"
    raise WorkerError(EX_CONFIG, (
        f"PM の engine を決められない。CLI が渡す環境変数（{markers}）が{seen}。"
        f"--pm-engine <{'|'.join(ENGINES)}>、環境変数 PDH_PM_ENGINE、{CONFIG} の pm_engine のどれかで指定する"))


def decide(role, config, explicit, environ):
    if role not in ROLES:
        raise WorkerError(EX_CONFIG, f"役割 {role!r} は無い。使える役割: {', '.join(ROLES)}")
    chosen = {**ROLES[role], "model": None, **config.get("workers", {}).get(role, {})}
    decision = {"role": role, "model": chosen["model"], "effort": chosen["effort"], "pm_engine": None, "pm_source": None}
    if chosen["engine"] in ENGINES and not explicit:
        decision["engine"] = chosen["engine"]
        return decision
    decision["pm_engine"], decision["pm_source"] = pm_engine(explicit, config, environ)
    if chosen["engine"] in ENGINES:
        decision["engine"] = chosen["engine"]
    elif chosen["engine"] == "pm":
        decision["engine"] = decision["pm_engine"]
    else:
        decision["engine"] = next(engine for engine in ENGINES if engine != decision["pm_engine"])
    return decision


def command(decision, run):
    """Both CLIs read the prompt from stdin and run without their sandbox.

    A reader's commands get a CODEX_HOME of their own (see `reader_env`); Codex itself keeps the user's, where it logs in.
    """
    model = decision["model"]
    if decision["engine"] == "claude":
        # The event stream lets `wait` show progress; its last event carries the result.
        return ["claude", "-p", "--output-format", "stream-json", "--verbose",
                "--dangerously-skip-permissions", "--effort", decision["effort"],
                *(["--model", model] if model else [])]
    # `--sandbox danger-full-access` alone leaves approvals at on-request, which nobody answers here.
    return ["codex", "exec", "--dangerously-bypass-approvals-and-sandbox",
            "-c", f'model_reasoning_effort="{decision["effort"]}"',
            *(["-m", model] if model else []),
            *(["-c", f"shell_environment_policy.set.CODEX_HOME={json.dumps(str(run / 'codex-home'))}"]
              if decision["role"] != "implement" else []),
            "-o", str(run / "result.md"), "-"]


# What a reader is kept from changing, and checked after it: the users' settings. Codex adds a trusted project
# to its config.toml on its own on every first run in a checkout, so the `projects` table is not compared.
def watched_settings():
    claude = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    codex = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    return [claude / "settings.json", codex / "config.toml"]


def settings_digest(path):
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError:
        return "unreadable"
    if path.suffix == ".toml":
        try:
            parsed = tomllib.loads(data.decode("utf-8"))
            parsed.pop("projects", None)
            data = json.dumps(parsed, sort_keys=True, default=str).encode("utf-8")
        except (ValueError, UnicodeDecodeError):
            pass
    return hashlib.sha256(data).hexdigest()


def reader_tree(run, commit, place=None, *, ticket=None):
    """A detached checkout of the commit to be read, inside the run's directory: a reader works there, not in the
    PM's checkout, and its commands see a CODEX_HOME of their own.

    A reader that goes on with an earlier conversation gets its new checkout where that conversation's was
    (`place`): Claude finds a conversation by the directory it was held in."""
    tree = place or run / ".tree"
    if place and place.exists():
        git("worktree", "remove", "--force", str(place), check=False)  # the earlier reading's, left when it could not be removed
    git("worktree", "add", "--quiet", "--detach", str(tree), commit)
    if ticket:
        paths = git("ls-files", "-z", "--", f":(literal){ticket}/", directory=tree).split("\0")
        hidden = [path for path in paths if path and path != f"{ticket}/scope.md"
                  and not path.startswith(f"{ticket}/tests/")]
        if hidden:
            git("update-index", "--skip-worktree", "-z", "--stdin", directory=tree, input="\0".join(hidden) + "\0")
            for path in hidden:
                (tree / path).unlink(missing_ok=True)
            (run / "hidden.json").write_text(json.dumps(hidden), encoding="utf-8")
    (run / "codex-home").mkdir()
    return tree


def retire_tree(worker, notes):
    """Remove a reader's checkout once it has ended, saying what it changed there and in the users' settings."""
    tree = absolute(worker["tree"])
    if not tree.is_dir():
        return
    changed = subprocess.run(["git", "-C", str(tree), "status", "--porcelain"], capture_output=True, text=True, check=False)
    head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    files = [line[3:] for line in changed.stdout.splitlines()]
    # A restored file may be absent from git status even after its skip-worktree bit is cleared.
    for name in json.loads(text(run_directory(worker) / "hidden.json") or "[]"):
        path = tree / name
        if path.is_file() or path.is_symlink():
            files.append(name)
    if files or head.stdout.strip() != worker.get("commit"):
        notes.append(f"読み手は、読むために作った checkout（{worker['tree']}）を変えた"
                     + (f"（HEAD {head.stdout.strip()[:12]}）" if head.stdout.strip() != worker.get("commit") else "")
                     + (": " + "、".join(files[:8]) + ("…" if len(files) > 8 else "") if files else "")
                     + "。その checkout は消した。チケットの作業ツリーには触れていない")
    watched = json.loads(text(run_directory(worker) / "watched.json") or "{}")
    for path, digest in watched.items():
        if settings_digest(Path(path)) != digest:
            notes.append(f"利用者の設定 {path} が、読み手を起こしたときから変わった（Codex が足す project の信頼の行は数えない）。"
                         "読み手か、同じ時間に動いたほかの CLI が書いた。内容を確かめる")
    if git("worktree", "remove", "--force", str(tree), check=False) is None:
        notes.append(f"読み手の checkout を消せなかった。git worktree remove --force {tree} で消す")


def active_ticket():
    link = ROOT / "current-ticket"
    if not link.is_symlink():
        return None
    target = os.readlink(link).rstrip("/")
    parts = PurePosixPath(target).parts
    if len(parts) == 2 and parts[0] == "tickets" and (ROOT / target / "ticket.md").is_file():
        return target
    return None


def record_location(ticket):
    git_dir = Path(git("rev-parse", "--absolute-git-dir"))
    private = git_dir / "pdh-workers"
    ticket = ticket or active_ticket()
    return ticket, (ROOT / ticket if ticket else private) / RECORD, git_dir


def places(ticket=None):
    """Return the record file, the directory for run output, and the Git directory.

    `ticket` names the ticket when the caller knows it without the link (`next` before `./ticket.sh start`).
    """
    ticket, record_path, git_dir = record_location(ticket)
    private = git_dir / "pdh-workers"
    if ticket is None:
        return record_path, private, git_dir
    runs = ROOT / ticket / "tmp" / "workers"
    # Output that Git would list as untracked stops readiness validation.
    ignored = git("check-ignore", "-q", "--", str(runs / "probe"), check=False) is not None
    return record_path, runs if ignored else private, git_dir


def display(path, *, filename_only_outside=False):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.name if filename_only_outside else str(path)


def read_record(path):
    if not path.exists():
        return {"version": 1, "workers": []}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise WorkerError(EX_CONFIG, f"{display(path)}: JSON として読めない: {error}") from error
    if not isinstance(record, dict) or record.get("version") != 1 or not isinstance(record.get("workers"), list):
        raise WorkerError(EX_CONFIG, f"{display(path)}: version 1 の worker の記録ではない")
    return record


def write_record(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def ticket_has_other_worktree(ticket):
    """Check for the ticket even if its start was only recorded in its worktree."""
    import pdh_status

    fields = pdh_status.frontmatter(ROOT / ticket / "ticket.md") or {}
    named = fields.get("branch", "")
    if pdh_status.blank(named):
        named = None
    name = Path(ticket).name
    # Match pdh_status.started_tickets, which only considers tickets with a started_at.
    for path, branch in pdh_status.worktrees():
        if path.resolve() == ROOT:
            continue
        link = path / "current-ticket"
        if link.is_symlink() and link.resolve() == (path / "tickets" / name).resolve():
            return True
        if branch and (branch == named or (not named and re.fullmatch(rf"(?:.*/)?{re.escape(name)}", branch))):
            return True
    return False


def commit_ticket_record(ticket, path, message):
    """Commit a pre-start ticket's record while its writer still holds Locked."""
    if not ticket or path != ROOT / ticket / RECORD:
        return None
    import pdh
    import pdh_status

    if not pdh_status.not_started(ticket):
        return None
    branch = git("symbolic-ref", "--quiet", "HEAD", check=False)
    file = display(path)
    try:
        base = pdh.close_base_branch(ticket) if branch else None
        if base is None or branch != f"refs/heads/{base}":
            return None
        if ticket_has_other_worktree(ticket):
            return None
        pdh.git("add", "--", file)
        pdh.git("commit", "--quiet", "--only", "-m", f"[{Path(ticket).name}] {message}", "--", file)
    except (pdh.GateError, OSError) as error:
        return f"commit できなかった（{pdh_status.one_line(error)}）。{file} を commit する"
    return None


class Locked:
    """Serialize record updates. The lock file lives where it never dirties the tree.

    For a ticket's record that is the ticket's ignored tmp/: a sandbox that confines writes to the
    worktree (Codex's default) does not let a linked worktree write into the Git directory.
    """

    def __init__(self, git_dir, record_path=None):
        self.path = git_dir / "pdh-workers.lock"
        if record_path is not None and record_path.parent != git_dir / "pdh-workers":
            scratch = record_path.parent / "tmp"
            if git("check-ignore", "-q", "--", str(scratch / "probe"), check=False) is not None:
                self.path = scratch / "pdh-workers.lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o644)
        fcntl.flock(self.handle, fcntl.LOCK_EX)

    def __exit__(self, *_):
        os.close(self.handle)


def refused_write(error):
    """What to tell the PM when the system refused a write, as a sandbox does; None for any other error."""
    if not isinstance(error, PermissionError) and getattr(error, "errno", None) != 30:  # 30 is EROFS
        return None
    place = display(Path(error.filename)) if error.filename else "（場所は分からない）"
    return (f"{place} に書けない（{error.strerror}）。sandbox がこの場所への書き込みを止めているなら、その場所への書き込みを許可して"
            "実行し直す。チケットの worker の記録・出力・lock は、チケットのディレクトリ（workers.json と tmp/）に置く")


def timestamp(seconds=None):
    moment = datetime.now(timezone.utc) if seconds is None else datetime.fromtimestamp(seconds, timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def release():
    try:
        return json.loads((ROOT / ".pdh-install.lock").read_text(encoding="utf-8")).get("release")
    except (OSError, ValueError, AttributeError):
        return None


def out_of_order(role, ticket):
    """Why the flow does not allow this start yet, or None. Only an implementation has a precondition."""
    if role != "implement":
        return None
    sys.dont_write_bytecode = True
    import pdh
    import pdh_status
    try:
        if ticket is None:
            located = pdh_status.locate(None)
            if located.elsewhere:
                return f"{located.work} は worktree {located.elsewhere} で start されている。実装はその worktree で起こす"
            ticket = located.work
        if ticket is None:
            return "作業中のチケットを1つに決められない。実装は、人の返事つきの `first-agreement` があるチケットで起こす"
        head = pdh.git("rev-parse", "HEAD").decode().strip()
        state, _ = pdh_status.initial_agreement(ticket, head, pdh_status.progress_lines(ticket, head))
    except (pdh.GateError, pdh_status.Failed, OSError, ValueError) as error:
        return f"初回合意の記録を読めなかった: {' '.join(str(error).split())}"
    if state == "answered" and pdh_status.not_started(ticket):
        name = ticket.rsplit("/", 1)[-1]
        return (f"{ticket} は start されていない。./ticket.sh start {name} で worktree に移り、そこで実装を起こす")
    if state != "answered":
        return (f"{ticket}/progress.md に、人の返事つきの `{pdh_status.INITIAL}` が commit されていない。"
                "人間（依頼者）に AC を見せて返事を受け、記録してから実装を起こす")
    return None


def from_worker():
    """Why a worker is not started from inside a worker: the PM starts them, and answers for what they return."""
    return (f"worker（{WORKER_MARK}={os.environ.get(WORKER_MARK)}）の中からは worker を起こさない。"
            "起こしてほしい仕事があれば、結果に書いて依頼者に返す")


def launch(role, body, request, *, name=None, pm_engine=None, dry_run=False, ticket=None, extra=None, resume=None):
    """Start one worker and record it. Returns what was started; raises WorkerError when nothing was.

    `body` is the request as bytes and `request` the path shown in the record. `extra` adds fields to
    the record (`next` notes which reading this is and which commit its diff starts from). `resume` is the
    earlier worker whose conversation this one goes on with (see `continuing`): its session and checkout.
    """
    if not body.strip():
        raise WorkerError(EX_NOINPUT, f"依頼ファイルが空: {request}")
    if os.environ.get(WORKER_MARK) and not dry_run:
        raise WorkerError(EX_NOPERM, from_worker())
    if name and not NAME.fullmatch(name):
        raise WorkerError(EX_CONFIG, "--name は英数字で始まり、英数字と . _ - だけを使う")
    config = load_config()
    decision = decide(role, config, pm_engine, os.environ)
    commit = git("rev-parse", "--verify", "HEAD^{commit}", check=False)
    if commit is None:
        raise WorkerError(EX_CONFIG, "対象の commit が無い。worker を起こす前に commit を作る")
    summary = (f"role={role} engine={decision['engine']} model={decision['model'] or 'default'} "
               f"effort={decision['effort']} pm_engine={decision['pm_engine'] or '-'} commit={commit}")
    if decision["pm_source"]:
        summary += f" pm_engine_source={decision['pm_source'].replace(' ', '_')}"
    started = {"name": None, "summary": summary, "command": command(decision, Path("<出力ディレクトリ>")),
               "commit": commit, "engine": decision["engine"]}
    if dry_run:
        return started
    if shutil.which(decision["engine"]) is None:
        raise WorkerError(EX_UNAVAILABLE, (
            f"{decision['engine']} の CLI が PATH に無い。CLI を入れるか、{CONFIG} の "
            f"workers.{role}.engine で別の engine を指定する"), missing_cli=True)
    reason = out_of_order(role, ticket)
    if reason and config.get("order_check", ORDER_CHECKS[0]) == "refuse":
        raise WorkerError(EX_NOPERM, f"順序を外した起動なので起こさない: {reason}。"
                                     f"知らせるだけにするには {CONFIG} に \"order_check\": \"warn\" を書く")
    if reason:
        print(f"pdh worker: note: 順序を外した起動（{CONFIG} の order_check が warn なので起こす）: {reason}",
              file=sys.stderr)
    ticket = ticket or active_ticket()
    record_path, runs, git_dir = places(ticket)
    with Locked(git_dir, record_path):
        kind = (extra or {}).get("kind")
        same_job = {"diff-full", "diff-fix"} if kind in ("diff-full", "diff-fix") else {kind}
        for path in dict.fromkeys((record_path, git_dir / "pdh-workers" / RECORD)):
            for worker in read_record(path)["workers"]:
                if not isinstance(worker, dict) or worker.get("role") != role:
                    continue
                other_kind = worker.get("kind")
                if (not kind or not other_kind or other_kind in same_job) and observed(worker) == "RUNNING":
                    raise WorkerError(EX_TEMPFAIL, (
                        f"同じ役割（{role}）の worker {worker.get('name')} が走っているので、もう1つは起こさない。"
                        f"次に実行する: {ENTRY} wait {worker.get('name')}"))
        record = read_record(record_path)
        names = {worker.get("name") for worker in record["workers"]}
        # A record that was rolled back (a stash, a checkout) leaves its ignored output behind: skip those numbers too.
        name = name or next(f"{role}-{number}" for number in itertools.count(1)
                            if f"{role}-{number}" not in names and not (runs / f"{role}-{number}").exists())
        run = runs / name
        if name in names or run.exists():
            raise WorkerError(EX_CONFIG, f"worker {name} は既にある。別の --name を付ける")
        run.mkdir(parents=True)
        prompt = run / "prompt.md"
        # The conversation that goes on already holds the role's instructions.
        prompt.write_bytes(("" if resume else f"{INSTRUCTIONS[role]}\n").encode() + f"{CLOSING}\n\n".encode() + body)
        resuming = []
        if resume:
            (run / "session.txt").write_text(resume["session"], encoding="utf-8")
            resuming = ["--resume", resume["session"]]
        # The mark tells the product's Stop hook that this CLI is a worker, which ends when its reply does.
        environment, place, reading = {**os.environ, WORKER_MARK: name}, ROOT, {}
        if role != "implement":
            watched = {str(path): settings_digest(path) for path in watched_settings()}
            (run / "watched.json").write_text(json.dumps(watched), encoding="utf-8")
            try:
                place = reader_tree(run, commit, resume and resume.get("tree") and absolute(resume["tree"]), ticket=ticket)
            except (WorkerError, OSError) as error:
                shutil.rmtree(run, ignore_errors=True)
                raise WorkerError(EX_UNAVAILABLE, f"読み手の checkout を作れなかった: {error}") from None
            if decision["engine"] == "claude":
                environment["CODEX_HOME"] = str(run / "codex-home")  # Claude does not read it; the commands it runs do
            reading = {"tree": display(place)}
        launched = subprocess.run(
            ["bash", str(SPAWN), *resuming, "--stdin", str(prompt), str(run), "--", *command(decision, run)],
            cwd=place, capture_output=True, text=True, check=False, env=environment)
        if launched.returncode:
            if reading:
                git("worktree", "remove", "--force", str(place), check=False)
            raise WorkerError(EX_UNAVAILABLE, f"worker を起こせなかった: {launched.stderr.strip() or launched.stdout.strip()}")
        record["workers"].append({
            "name": name, "role": role, "engine": decision["engine"], "model": decision["model"],
            "effort": decision["effort"], "pm_engine": decision["pm_engine"], "commit": commit,
            "request": request, "request_sha256": hashlib.sha256(body).hexdigest(),
            "started_at": timestamp(), "ended_at": None, "exit_code": None, "state": "RUNNING",
            "dir": display(run), "pdh_release": release(), **reading, **(extra or {}),
            **({"resumed": resume["name"]} if resume else {}),
        })
        write_record(record_path, record)
        started["note"] = commit_ticket_record(ticket, record_path, f"worker {name} を起こした記録")
    started.update(name=name, dir=display(run), record=display(record_path))
    return started


def launch_suite(ticket, head, agreed, record_path, record):
    """Start the command through the same detached supervisor as the CLI workers."""
    import pdh

    runs = record_path.parent
    names = {entry.get("name") for entry in record["workers"]}
    name = next(f"suite-{number}" for number in itertools.count(1)
                if f"suite-{number}" not in names and not (runs / f"suite-{number}").exists())
    run = runs / name
    script = ROOT / pdh.SUITE
    direct = pdh.suite_runs_itself(script)
    command = ([f"./{pdh.SUITE}"] if direct
               else ["bash", *pdh.suite_shebang_options(script), pdh.SUITE])
    first_line = None
    if direct:
        try:
            with script.open("rb") as source:
                first_line = source.readline().rstrip(b"\n").decode("utf-8", errors="replace")
        except OSError:
            # The file can disappear between the launch check and exec. Let exec report the failure.
            pass
    launched = subprocess.run(["bash", str(SPAWN), str(run), "--", *command],
                              cwd=ROOT, capture_output=True, text=True, check=False)
    if launched.returncode:
        raise WorkerError(EX_UNAVAILABLE, f"全体試験を起こせなかった: {launched.stderr.strip() or launched.stdout.strip()}")
    worker = {"name": name, "role": "suite", "engine": "bash", "ticket": ticket, "commit": head, "agreed": agreed,
              "started_at": timestamp(), "state": "RUNNING", "dir": display(run)}
    if first_line is not None:
        worker["first_line"] = first_line
    record["workers"].append(worker)
    write_record(record_path, record)
    return worker


def start(args):
    request = Path(args.request)
    try:
        body = request.read_bytes()
    except OSError as error:
        raise WorkerError(EX_NOINPUT, f"依頼ファイルを読めない: {args.request}: {error.strerror}") from error
    located = locate(None)
    if located.elsewhere:
        return forward(located, ["start", args.role, str(request.resolve()),
                                 *(["--name", args.name] if args.name else []),
                                 *(["--pm-engine", args.pm_engine] if args.pm_engine else []),
                                 *(["--dry-run"] if args.dry_run else [])])
    started = launch(args.role, body, display(request.resolve(), filename_only_outside=True),
                     name=args.name, pm_engine=args.pm_engine,
                     dry_run=args.dry_run)
    if args.dry_run:
        print(f"DRY-RUN {started['summary']}")
        print("起動するコマンド: " + shlex.join(started["command"]))
        return 0
    print(f"STARTED name={started['name']} {started['summary']} dir={started['dir']} record={started['record']}")
    print(f"次に実行する: {ENTRY} wait {started['name']}（RUNNING が返る間は同じコマンドを呼び直す）")
    if started["note"]:
        print(f"note: {started['note']}")
    return 0


def locate(ticket_dir):
    """Which ticket a call is about, decided the way `status` decides it."""
    sys.dont_write_bytecode = True
    import pdh_status
    try:
        return pdh_status.locate(ticket_dir)
    except pdh_status.Failed as failed:
        raise WorkerError(EX_CONFIG, failed.detail) from None


def forward(located, arguments):
    """Run the same call in the worktree that holds the started ticket, as `status` and `next` do."""
    import pdh_status
    try:
        return pdh_status.elsewhere(located, "worker", arguments)
    except pdh_status.Failed as failed:
        raise WorkerError(EX_CONFIG, failed.detail) from None


def find(name, located):
    paths = records(located.work)
    for path in paths:
        for worker in read_record(path)["workers"]:
            if isinstance(worker, dict) and worker.get("name") == name:
                return path, worker, places(located.work)[2]
    hint = ""
    if located.work is None and located.candidates:
        hint = ("。チケットで起こした worker は --ticket-dir <チケット> を付けて探す（候補: "
                + ", ".join(candidate.split()[0] for candidate in located.candidates) + "）")
    raise WorkerError(EX_NOINPUT, f"worker {name} の記録が無い（探した場所: "
                                  + ", ".join(display(path) for path in paths) + "）" + hint)


def absolute(path):
    path = Path(path)
    if path.is_absolute():
        return path
    here = ROOT / path
    if here.exists():
        return here
    # ticket.sh start brings the record into the ticket worktree, while ignored output stays where it ran.
    import pdh_status
    for checkout, _ in pdh_status.worktrees():
        if (checkout / path).exists():
            return checkout / path
    return here


def run_directory(worker):
    return absolute(worker["dir"])


def session_of(run, engine):
    """Read the original conversation id saved on resume, or the id printed by the first worker's CLI."""
    resumed = text(run / "session.txt")
    if resumed:
        return resumed
    if engine == "claude":
        for line in text(run / "stdout.txt").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and isinstance(event.get("session_id"), str) and event["session_id"]:
                return event["session_id"]
        return None
    found = re.search(r"^\s*session id:\s*([A-Za-z0-9._-]+)", text(run / "stderr.txt"), re.MULTILINE)
    return found[1] if found else None


def continuing(role, worker, pm_engine=None):
    """What a new worker of this role needs to go on with `worker`'s conversation, or None to start afresh:
    the earlier worker ended, ran on the engine this role runs on now, and left the id of its conversation."""
    if not worker or worker.get("state") != "DONE":
        return None
    try:
        engine = decide(role, load_config(), pm_engine, os.environ)["engine"]
    except WorkerError:
        return None  # starting the worker says why
    session = session_of(run_directory(worker), worker.get("engine"))
    # A reader goes on in a new checkout where its conversation's was; without that place it starts afresh.
    if worker.get("engine") != engine or not session or (role != "implement" and not worker.get("tree")):
        return None
    return {"session": session, "name": worker.get("name"), "tree": worker.get("tree")}


CAUSES = (
    (re.compile(r"failed to initialize in-process app-server client"),
     "Codex の app-server を起こせない。PM を起こす側で、~/.codex への書き込みを許す（worktree の外へ書けない sandbox の中から codex を起こすと、ここで止まる）"),
    (re.compile(r"Not logged in|Please run /login|authentication_failed|401 Unauthorized"),
     "認証できていない。PM を起こす側で、worker の CLI がログインの情報（keychain、~/.claude、~/.codex）と通信に届くようにする"),
    (re.compile(r"Operation not permitted"),
     "書き込みか通信を断られた（Operation not permitted）。PM を起こす側の sandbox で、ネットワーク、~/.codex、元の checkout の .git への書き込みを許す"),
)


def cause_of(run):
    """Why a worker ended with a failure, when its last output shows one of the known ways; else None."""
    try:
        shown = "".join(text(run / name)[-4000:] for name in ("stderr.txt", "stdout.txt"))
    except OSError:
        return None
    return next((cause for pattern, cause in CAUSES if pattern.search(shown)), None)


def observed(worker):
    """Say where a recorded worker stands without waiting for it. Reads only; `status` uses this.

    RECEIVED: `wait` has recorded how it ended, or has reported it LOST.
    UNRECEIVED: it ended and no `wait` has recorded that yet.
    RUNNING: its supervisor is alive.  LOST: it is gone without leaving an exit code.
    UNKNOWN: the record or its output directory cannot be read, so `wait` could not settle it either.
    """
    try:
        if worker.get("exit_code") is not None:
            return "RECEIVED"
        run = run_directory(worker)
        if not run.is_dir():
            return "RECEIVED" if worker.get("state") == "LOST" else "UNKNOWN"
    except (AttributeError, KeyError, TypeError, OSError):
        return "UNKNOWN"
    # A worker reported LOST may have left its exit code after all (a wait inside a sandbox could not see it running).
    if (run / "rc.txt").exists() or (run / "rc").exists():
        return "UNRECEIVED"
    if worker.get("state") == "LOST":
        # Reported lost while its supervisor is still there: it is running, and a second one is not to be started.
        return "RUNNING" if supervised(run) else "RECEIVED"
    return "RUNNING" if supervised(run) else "LOST"


def supervised(run):
    """True unless the worker's supervisor is known to be gone.

    A signal that is refused (EPERM) says the process is there: a sandbox refuses signals to the
    processes of another session, and spawn-worker.sh reads that refusal as `alive=no`.
    """
    try:
        pid = int((run / "pid.txt").read_text(encoding="utf-8").strip())
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, ValueError):
        return False
    try:
        stat = Path(f"/proc/{pid}/stat").read_bytes()
    except OSError:
        return True
    # comm can contain spaces and closing parentheses. The state follows the last ") ".
    state = stat.rpartition(b") ")[2].partition(b" ")[0]
    return state != b"Z"


def records(ticket=None):
    """The record files a worker of one ticket can be in: the ticket's, then the private one.

    Names are numbered per record file, so another ticket's record is never searched: its worker
    of the same name is another worker. `ticket` is as for `places`.
    """
    _, record_path, git_dir = record_location(ticket)
    return list(dict.fromkeys((record_path, git_dir / "pdh-workers" / RECORD)))


def text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def claude_lines(run):
    """Render the Claude event stream as the lines a person would follow, and return its result."""
    shown, result = [], None
    for line in text(run / "stdout.txt").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            event = None
        if not isinstance(event, dict):
            shown.append(line)
        elif event.get("type") == "assistant":
            content = (event.get("message") or {}).get("content") or []
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text":
                    shown.extend(str(block.get("text", "")).splitlines())
                elif block.get("type") == "tool_use":
                    given = block.get("input") if isinstance(block.get("input"), dict) else {}
                    detail = given.get("command") or given.get("file_path") or json.dumps(given, ensure_ascii=False)
                    shown.append(f"[{block.get('name')}] {' '.join(str(detail).split())}")
        elif event.get("type") == "result":
            result = event.get("result") if isinstance(event.get("result"), str) else ""
    return shown, result


def wait(args):
    located = locate(args.ticket_dir)
    if located.elsewhere:
        return forward(located, ["wait", args.name, "--seconds", str(args.seconds), "--lines", str(args.lines)])
    record_path, worker, git_dir = find(args.name, located)
    again = f"{ENTRY} wait {args.name}" + (f" --ticket-dir {located.work}" if args.ticket_dir else "")
    run = run_directory(worker)
    if not run.is_dir():
        raise WorkerError(EX_NOINPUT, f"worker {args.name} の出力ディレクトリが無い: {worker['dir']}")
    waited = subprocess.run(["bash", str(SPAWN), "--wait", str(run), str(args.seconds)],
                            capture_output=True, text=True, check=False)
    reported = waited.stdout.splitlines()[0] if waited.stdout.strip() else ""
    resumes = re.search(r" resumes=(\d+)", reported)
    details = [f"name={args.name}", f"engine={worker['engine']}"]
    if resumes:
        details.append(f"resumes={resumes[1]}")
    progress, result = claude_lines(run) if worker["engine"] == "claude" else (text(run / "stderr.txt").splitlines(), None)
    suite = worker.get("role") == "suite"
    if suite:
        progress = text(run / "stdout.txt").splitlines() + progress
    result_file = run / "result.md"
    finished = re.match(r"DONE rc=(-?\d+)", reported)
    commit_note = None
    if finished:
        code = int(finished[1])
        if result is not None and not result_file.exists():
            result_file.write_text(result if result.endswith("\n") or not result else result + "\n", encoding="utf-8")
        answer = text(result_file)
        details.insert(1, f"rc={code}")
        if code >= 128:
            state = "KILLED"
            details += [f"signal={code - 128}", f"diag={display(run / 'diag.txt')}"]
        elif code:
            state = "FAILED"
            details.append(f"stderr={display(run / 'stderr.txt')}")
        elif suite:
            state = "DONE"
            details.append(f"stdout={display(run / 'stdout.txt')}")
        elif answer.strip():
            state = "DONE"
            details.append(f"result={display(result_file)}")
        else:
            state = "EMPTY"
            details.append(f"stderr={display(run / 'stderr.txt')}")
        shown = answer.splitlines() if state == "DONE" and not suite else progress
        if state != "DONE" and worker["engine"] == "claude":
            shown = shown + text(run / "stderr.txt").splitlines()
        if not suite:
            ended = timestamp((run / ("rc.txt" if (run / "rc.txt").exists() else "rc")).stat().st_mtime)
            with Locked(git_dir, record_path):
                record = read_record(record_path)
                for entry in record["workers"]:
                    if entry.get("name") == args.name and (entry.get("exit_code"), entry.get("state")) != (code, state):
                        entry.update(exit_code=code, state=state, ended_at=ended)
                        write_record(record_path, record)
                        commit_note = commit_ticket_record(located.work, record_path,
                                                           f"worker {args.name} の終わりの記録（{state}）")
    elif waited.returncode == EX_TEMPFAIL:
        shown = progress
        if "alive=no" in reported and not (run / "rc.txt").exists() and not supervised(run):
            # The supervisor is gone without leaving an exit code: it was killed outright or the machine restarted.
            state = "LOST"
            details.append(f"dir={display(run)}")
            if not suite:
                # Recorded so that `status` stops listing a worker whose loss the PM has been told about.
                with Locked(git_dir, record_path):
                    record = read_record(record_path)
                    for entry in record["workers"]:
                        if entry.get("name") == args.name and entry.get("state") != state:
                            entry.update(state=state)
                            write_record(record_path, record)
                            commit_note = commit_ticket_record(located.work, record_path,
                                                               f"worker {args.name} の終わりの記録（{state}）")
        else:
            state = "RESUMING" if (run / "resume.log").exists() else "RUNNING"
            details.append(f"waited={args.seconds}s")
    else:
        raise WorkerError(EX_UNAVAILABLE, f"待てなかった: {waited.stderr.strip() or reported}")
    retired = []
    if worker.get("tree") and state not in ("RUNNING", "RESUMING"):
        retire_tree(worker, retired)
    print(f"{state} {' '.join(details)}")
    if state in ("FAILED", "EMPTY") and cause_of(run):
        print(f"detail: {cause_of(run)}")
    if state in ("RUNNING", "RESUMING"):
        print(f"まだ終わっていない（終了コード 75 は失敗ではない）。同じコマンドをそのまま呼び直す: {again}")
        if suite:
            print("終わったら pdh.py next で全体試験の結果を受け取る。")
        else:
            print("終わると、この出力の1行目が DONE／FAILED などになり、結果の場所（result=）が出る。出力を捨てず、自分で待つ仕組みを作らない")
    elif suite:
        print("全体試験の結果は pdh.py next で受け取る。")
    elif state == "DONE":
        print("DONE が示すのは、CLI が 0 で終わり結果が空でないことだけ。依頼どおりかは結果を読んで確かめる。")
        if worker.get("role") == "implement" and worker.get("ticket"):
            sys.dont_write_bytecode = True
            import pdh
            import pdh_status
            notes = []
            pdh_status.uncommitted_work(worker["ticket"], pdh.git("rev-parse", "HEAD").decode().strip(), notes)
            pdh_status.stopped_work(worker["ticket"], notes)
            for note in notes:
                print(f"note: {note}")
    if commit_note:
        print(f"note: {commit_note}")
    for note in retired:
        print(f"note: {note}")
    for line in reported and waited.stdout.splitlines()[1:]:
        print(line)
    tail = [line for line in shown if line.strip()][-args.lines:] if args.lines else []
    if tail:
        print(f"--- 出力の最後の {len(tail)} 行 ---")
        for line in tail:
            print(line if len(line) <= WIDTH else line[:WIDTH] + "…")
    return STATES[state]


def main(arguments):
    parser = argparse.ArgumentParser(prog="pdh.py worker", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    starting = commands.add_parser("start", help="役割と依頼ファイルを渡して worker を起こす")
    starting.add_argument("role", help=" / ".join(ROLES))
    starting.add_argument("request", help="依頼を書いたファイル")
    starting.add_argument("--name", help="worker の名前（既定は <役割>-<連番>）")
    starting.add_argument("--pm-engine", choices=ENGINES, help="PM が動いている engine")
    starting.add_argument("--dry-run", action="store_true", help="起こさずに、決まった engine とコマンドを表示する")
    waiting = commands.add_parser("wait", help="worker の状態を1行目に返す")
    waiting.add_argument("name")
    waiting.add_argument("--seconds", type=int, default=150, help="終わるのを待つ秒数（既定 150）")
    waiting.add_argument("--lines", type=int, default=8, help="返す出力の行数（既定 8）")
    waiting.add_argument("--ticket-dir", metavar="DIR",
                         help="worker を起こしたチケット。既定は status と同じ決め方（current-ticket、無ければ1件だけの候補）")
    args = parser.parse_args(arguments)
    if args.command == "wait" and (args.seconds < 0 or args.lines < 0):
        parser.error("--seconds と --lines は 0 以上")
    try:
        return start(args) if args.command == "start" else wait(args)
    except WorkerError as error:
        print(f"pdh worker: {error}", file=sys.stderr)
        return error.code
    except OSError as error:
        print(f"pdh worker: {refused_write(error) or error}", file=sys.stderr)
        return EX_UNAVAILABLE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
