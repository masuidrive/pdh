"""使い捨ての製品に、この版の PDH を install.py で入れ、利用者と同じ入口（pdh.py next、pdh.py worker start）で読み手を起こす。

読み手は偽の claude と偽の codex（checkout の中を書き出すだけ）。AC1〜AC3 の観察を1行ずつ出し、外れたら 1 で終わる。
AC2 の資料は、同じ commit の複製で、pdh/scripts/pdh_worker.py だけを直す前の版（--before の commit）に替えたものと比べる。

使い方: python3 e2e_reader_checkout.py <PDH の repo の root> <作業ディレクトリ（空か無いもの）> [--before <commit>]
codex を PATH から外し、OPENAI_API_KEY を外して動かす（偽の CLI だけを使う）。
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

MARK = "PDH_E2E_RECORD_MARK"
FAKE = r"""#!/usr/bin/env bash
cat > /dev/null
out="$FAKE_OUT/$PDH_WORKER-$(basename "$0")"
{
  echo "cwd=$PWD"
  find "$FAKE_TICKET" -type f | sort | sed 's/^/file /'
  grep -rl -F -- "$FAKE_MARK" . --exclude-dir=.git | sed 's/^/mark /'
  git log -1 --format=%H > /dev/null && echo "git-log ok"
  git show "HEAD:$FAKE_TICKET/progress.md" | grep -q -F -- "$FAKE_MARK" && echo "git-show ok"
  git diff --quiet "$FAKE_BASE" HEAD; [ $? -le 1 ] && echo "git-diff ok"
  git ls-files -z | while IFS= read -r -d '' p; do [ -f "$p" ] && printf 'sha %s %s\n' "$(git hash-object "$p")" "$p"; done
} > "$out.txt" 2>&1
case "$(basename "$0")" in
  claude) printf '%s\n' '{"type":"result","subtype":"success","is_error":false,"result":"fake reader"}' ;;
  codex)
    o=""; prev=""; for a in "$@"; do [ "$prev" = -o ] && o="$a"; prev="$a"; done
    echo "session id: 11111111-1111-1111-1111-111111111111" >&2; echo "fake reader" > "$o" ;;
esac
"""
RECORDS = ("ticket.md", "progress.md", "evidence.md", "checklist.md", "requests.md", "suite-pass", "workers.json")
failures = []


def run(*args, cwd, env=None, check=True):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if check and result.returncode not in (0, 10, 11):  # pdh.py next: 10 is the human's turn, 11 a worker's
        raise SystemExit(f"{' '.join(map(str, args))} -> {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result


def expect(label, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + label + (f" ({detail})" if detail and not ok else ""))
    if not ok:
        failures.append(label)


def product(root, place):
    place.mkdir(parents=True)
    run("git", "init", "-q", "-b", "main", cwd=place)
    for key, value in (("user.name", "PDH e2e"), ("user.email", "e2e@example.invalid"), ("commit.gpgsign", "false")):
        run("git", "config", key, value, cwd=place)
    (place / "product-brief.md").write_text("# Product Brief: e2e\n\n- 使う人: CLI を使う人\n", encoding="utf-8")
    (place / "app.py").write_text('print("hi")\n', encoding="utf-8")
    run("git", "add", "-A", cwd=place)
    run("git", "commit", "-qm", "Product", cwd=place)
    base = run("git", "rev-parse", "HEAD", cwd=place).stdout.strip()
    run(sys.executable, str(root / "install.py"), "--target", str(place), cwd=place)
    run("git", "add", "-A", cwd=place)
    run("git", "commit", "-qm", "Install PDH", cwd=place)
    run("./ticket.sh", "new", "e2e", cwd=place)
    work = next(path for path in (place / "tickets").iterdir() if path.name.endswith("-e2e"))
    for name in RECORDS:
        if name == "ticket.md":  # ticket.sh needs its frontmatter
            (work / name).write_text((work / name).read_text(encoding="utf-8") + f"\n{MARK}\n", encoding="utf-8")
        else:
            (work / name).write_text(f"{MARK}\n", encoding="utf-8")
    (work / "workers.json").write_text(json.dumps({"version": 1, "workers": [], "marker": MARK}) + "\n", encoding="utf-8")
    (work / "scope.md").write_text("- `python3 app.py` が hi と表示する\n", encoding="utf-8")
    (work / "progress.md").write_text(f"- ac-check | `python3 app.py` が hi と表示する | app.py | {MARK}\n", encoding="utf-8")
    (work / "tests").mkdir(exist_ok=True)
    (work / "tests/test_app.py").write_text("print('ticket test')\n", encoding="utf-8")
    run("git", "add", "-A", cwd=place)
    run("git", "commit", "-qm", "Ticket with records", cwd=place)
    return base, f"tickets/{work.name}"


def seen(out, name, engine):
    return (out / f"{name}-{engine}.txt").read_text(encoding="utf-8").splitlines()


def check_checkout(label, lines, place, ticket, commit):
    files = sorted(line[5:] for line in lines if line.startswith("file "))
    kept = [f"{ticket}/scope.md", f"{ticket}/tests/coverage.tsv", f"{ticket}/tests/test_app.py"]
    expect(f"{label}: AC1 チケットのディレクトリは scope.md と tests/ だけ", files == kept, files)
    marks = [line for line in lines if line.startswith("mark ")]
    expect(f"{label}: AC1 grep -r で記録の印が出ない", not marks, marks)
    for word in ("git-log ok", "git-show ok", "git-diff ok"):
        expect(f"{label}: AC2 checkout の中で {word.split()[0]} が使える", word in lines)
    tree = dict(line.split(" ", 2)[1:][::-1] for line in lines if line.startswith("sha "))
    listed = run("git", "ls-tree", "-r", commit, cwd=place).stdout.splitlines()
    # Regular files only: a symlink (current_ticket) points outside the checkout.
    wanted = {path: blob for mode, _, rest in (line.split(" ", 2) for line in listed) for blob, path in [rest.split("\t")]
              if mode != "120000" and (not path.startswith(f"{ticket}/") or path == f"{ticket}/scope.md"
                                       or path.startswith(f"{ticket}/tests/"))}
    expect(f"{label}: AC2 残したファイルが対象の commit と同じ中身", tree == wanted,
           sorted(set(tree.items()) ^ set(wanted.items()))[:4])


def wait(place, name, env, ticket):
    for _ in range(60):
        done = run(sys.executable, "pdh/scripts/pdh.py", "worker", "wait", name, "--seconds", "5", "--ticket-dir", ticket,
                   cwd=place, env=env, check=False)
        if done.returncode != 75:
            return done.stdout
    raise SystemExit(f"{name} did not end")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--before")
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    fake, out = work / "fake", work / "out"
    fake.mkdir(parents=True)
    out.mkdir()
    for engine in ("claude", "codex"):
        (fake / engine).write_text(FAKE, encoding="utf-8")
        (fake / engine).chmod(0o755)
    place = work / "product"
    base, ticket = product(root, place)
    env = {key: value for key, value in os.environ.items() if key not in ("OPENAI_API_KEY", "PDH_WORKER")}
    env.update(PATH=f"{fake}:{env['PATH']}", FAKE_OUT=str(out), FAKE_TICKET=ticket, FAKE_MARK=MARK, FAKE_BASE=base,
               PDH_NEXT_EARLY_SECONDS="0")
    head = run("git", "rev-parse", "HEAD", cwd=place).stdout.strip()

    # Before start: next starts the AC reader (claude, the PM's engine) and the alternatives reader (codex).
    started = run(sys.executable, "pdh/scripts/pdh.py", "next", "--ticket-dir", ticket, "--pm-engine", "claude", cwd=place, env=env).stdout
    expect("next が ac-read-1 を起こす", "did=started-worker" in started and "ac-read-1" in started, started.splitlines()[:1])
    done = wait(place, "ac-read-1", env, ticket)
    check_checkout("next ac-read（claude、start の前）", seen(out, "ac-read-1", "claude"), place, ticket, head)
    expect("next ac-read: AC3 何も変えない読み手に「checkout を変えた」が出ない", "読むために作った checkout" not in done, done)
    prompt_after = (place / ticket / "tmp/workers/ac-read-1/prompt.md").read_bytes()
    (place / "request.md").write_text("一覧を直してほしい。\n", encoding="utf-8")
    run(sys.executable, "pdh/scripts/pdh.py", "next", "--ticket-dir", ticket, "--pm-engine", "claude", "--alternatives", "request.md",
        cwd=place, env=env)
    wait(place, "alternatives-1", env, ticket)
    check_checkout("next alternatives（codex、start の前）", seen(out, "alternatives-1", "codex"), place, ticket, head)

    # After start: worker start in the ticket's worktree finds the ticket by current-ticket.
    run("git", "add", "-A", cwd=place)
    run("git", "commit", "-qm", "Record the readers", cwd=place)
    run("./ticket.sh", "start", Path(ticket).name, cwd=place)
    tree = next((work / "product.worktrees").iterdir())
    head = run("git", "rev-parse", "HEAD", cwd=tree).stdout.strip()
    request = work / "request.md"
    request.write_text("差分を読む\n", encoding="utf-8")
    for role, pm, engine in (("review", "claude", "claude"), ("ac-read", "codex", "codex"), ("alternatives", "codex", "claude")):
        started = run(sys.executable, "pdh/scripts/pdh.py", "worker", "start", role, str(request), "--pm-engine", pm, cwd=tree, env=env).stdout
        name = started.split()[1].removeprefix("name=")
        done = wait(tree, name, env, ticket)
        check_checkout(f"worker start {role}（{engine}、start の後）", seen(out, name, engine), tree, ticket, head)
        expect(f"worker start {role}: AC3 何も変えない読み手に「checkout を変えた」が出ない", "読むために作った checkout" not in done, done)

    if args.before:
        # AC2: the same commit with only pdh_worker.py from before the change gives the same material.
        other = work / "before"
        run("git", "clone", "-q", str(place), str(other), cwd=work)
        for key, value in (("user.name", "PDH e2e"), ("user.email", "e2e@example.invalid")):
            run("git", "config", key, value, cwd=other)
        run("git", "checkout", "-q", run("git", "rev-list", "-1", "--grep", "Ticket with records", "HEAD", cwd=place).stdout.strip(), cwd=other)
        old = run("git", "-C", str(root), "show", f"{args.before}:scripts/pdh_worker.py", cwd=root).stdout
        (other / "pdh/scripts/pdh_worker.py").write_text(old, encoding="utf-8")
        before_env = {**env, "FAKE_OUT": str(work / "out-before")}
        (work / "out-before").mkdir()
        run(sys.executable, "pdh/scripts/pdh.py", "next", "--ticket-dir", ticket, "--pm-engine", "claude", cwd=other, env=before_env)
        wait(other, "ac-read-1", before_env, ticket)
        prompt_before = (other / ticket / "tmp/workers/ac-read-1/prompt.md").read_bytes()
        expect("AC2 ac-read の prompt.md が直す前の版と同じ", prompt_before == prompt_after,
               f"{hashlib.sha256(prompt_before).hexdigest()[:12]} != {hashlib.sha256(prompt_after).hexdigest()[:12]}")
        before_files = [line for line in seen(work / "out-before", "ac-read-1", "claude") if line.startswith("file ")]
        expect("直す前の版では checkout に記録がある（再現）", any("progress.md" in line for line in before_files), before_files)

    print(f"{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
