#!/usr/bin/env bash
set -euo pipefail
exec env -u OPENAI_API_KEY python3 -B - <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


SOURCE = Path.cwd()
TICKET = "261216-120000-reader-output"
WORK = Path("tickets") / TICKET
NAME = "ac-read-1"
RUN = WORK / "tmp/workers" / NAME
TREE = RUN / ".tree"
WAIT = ("worker", "wait", NAME, "--seconds", "15")
WAIT_FROM_BASE = (*WAIT, "--ticket-dir", str(WORK))
ANSWER = "AC を読みました。"
AC = "利用者が結果を確認できる"


def require(condition, evidence):
    if not condition:
        raise SystemExit(f"FAIL: {evidence}")


def run(cwd, *args, code=0, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=40)
    require(result.returncode == code, f"{args!r} returned {result.returncode}, expected {code}\n"
                                      f"{result.stdout}{result.stderr}")
    return result.stdout


def check_result(cwd, shown):
    path = cwd / shown
    require(path.is_file() and path.read_text(encoding="utf-8").strip() == ANSWER, f"Cannot read answer at {shown}")
    print(f"result.md opened: {shown}")


def scenario(root, first_wait):
    print(f"\nFirst wait: {first_wait}", flush=True)
    base = root / "base"
    base.mkdir()
    fake = root / "claude"
    release = root / "release-reader"
    fake.write_text(
        '#!/usr/bin/env bash\n'
        'while [[ ! -f "$RELEASE_READER" ]]; do\n'
        '  [[ -d "$PWD" ]] || exit 1\n'
        '  sleep 0.05\n'
        'done\n'
        'cat >/dev/null\n'
        f"printf '%s\\n' '{json.dumps({'type': 'result', 'result': ANSWER}, ensure_ascii=False)}'\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{root}{os.pathsep}{os.environ['PATH']}", "PDH_WORKER": "",
           "PDH_NEXT_EARLY_SECONDS": "0", "RELEASE_READER": str(release)}

    def pdh(cwd, *args, code=0):
        return run(cwd, sys.executable, "pdh/scripts/pdh.py", *args, code=code, env=env)

    def record(cwd, state):
        workers = json.loads((cwd / WORK / "workers.json").read_text(encoding="utf-8"))["workers"]
        require(len(workers) == 1, workers)
        reader = workers[0]
        observed = {key: reader[key] for key in ("name", "dir", "tree", "state", "exit_code", "ended_at")}
        print(json.dumps(observed, ensure_ascii=False))
        require((reader["name"], reader["dir"], reader["tree"], reader["state"]) ==
                (NAME, str(RUN), str(TREE), state), observed)
        require((reader["exit_code"], bool(reader["ended_at"])) ==
                ((0, True) if state == "DONE" else (None, False)), observed)
        return observed

    def receive(cwd, args):
        line = pdh(cwd, *args).splitlines()[0]
        print(line)
        require(line.startswith(f"DONE name={NAME} ") and " result=" in line, line)
        check_result(cwd, line.split(" result=", 1)[1])

    run(base, "git", "init", "-qb", "main")
    run(base, "git", "config", "user.name", "PDH Test")
    run(base, "git", "config", "user.email", "pdh@example.invalid")
    run(base, "git", "config", "commit.gpgsign", "false")
    (base / "product-brief.md").write_text("# Brief\n", encoding="utf-8")
    run(base, sys.executable, str(SOURCE / "install.py"), "--target", str(base))
    run(base, "git", "add", ".")
    run(base, "git", "commit", "-qm", "Install PDH")
    run(base, "./ticket.sh", "new", "reader-output", "--created-at", "261216-120000")
    (base / WORK / "scope.md").write_text(f"- {AC}\n", encoding="utf-8")
    (base / WORK / "progress.md").write_text(f"- ac-check | {AC} | 画面 | 表示できる\n", encoding="utf-8")
    run(base, "git", "add", ".")
    run(base, "git", "commit", "-qm", "Check the AC")

    try:
        line = pdh(base, "next", "--ticket-dir", str(WORK), "--pm-engine", "claude", code=11).splitlines()[0]
        require("did=started-worker" in line and f"worker wait {NAME} --ticket-dir {WORK}" in line, line)
        record(base, "RUNNING")
        require(not (base / RUN / "rc.txt").exists(), "Reader exited before release")
        if first_wait == "before start":
            release.touch()
            receive(base, WAIT_FROM_BASE)
            record(base, "DONE")

        started = run(base, "./ticket.sh", "start", TICKET, env=env)
        status = next(line for line in started.splitlines() if line.startswith("pdh-status:"))
        worktree = Path(next(line.removeprefix("WORKTREE:") for line in started.splitlines()
                             if line.startswith("WORKTREE:"))).resolve()
        print(f"post_start_command: {status}")
        require(not (worktree / RUN).exists(), "Worker output copied into the ticket worktree")
        require("は出力のディレクトリが無く" not in started, started)
        if first_wait != "before start":
            require(status.endswith(f"waiting=worker next=python3 pdh/scripts/pdh.py worker wait {NAME}"), status)
            require(not (base / RUN / "rc.txt").exists(), "Reader exited during start")
            release.touch()
            waits = [(worktree, WAIT), (base, WAIT_FROM_BASE)]
            if first_wait == "base checkout":
                waits.reverse()
            receive(*waits[0])
            finished = record(worktree, "DONE")
            receive(*waits[1])
            require(record(worktree, "DONE") == finished, "The second wait changed the result record")
        else:
            receive(worktree, WAIT)
            record(worktree, "DONE")

        for command in ("status", "next"):
            first, *lines = pdh(worktree, command).splitlines()
            print(first)
            if command == "next":
                require("next=write-record" in first and "did=started-worker" not in first, first)
            results = [line.split("結果は ", 1)[1].split("。", 1)[0]
                       for line in lines if "結果は " in line and "result.md" in line]
            require(results, "\n".join(lines))
            for result in dict.fromkeys(results):
                check_result(worktree, result)
        listing = run(base, "git", "worktree", "list")
        print(listing, end="")
        require(str(TREE) not in listing and not (base / TREE).exists(), listing)
    finally:
        release.touch()


for first_wait in ("ticket worktree", "base checkout", "before start"):
    with tempfile.TemporaryDirectory(prefix="pdh-reader-output-") as temporary:
        scenario(Path(temporary).resolve(), first_wait)
PY
