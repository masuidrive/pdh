"""Run `pdh.py request` in many argument orders against one PDH tree, and print what each one did as JSON.

Usage: python3 orders.py <tree> <work>
  <tree>  a directory holding one version of the PDH distribution (scripts/, pdh/, ticket.sh, ...)
  <work>  an empty directory to build throwaway repositories in

For every case a fresh copy of a template repository (one ticket, request Q1 open) is used, so the cases
do not see each other. The output keeps the exit code, stdout, the ticket's requests.md and progress.md,
and the subject of the last commit, with times, SHAs, the ticket name and the work path masked.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TREE, WORK = Path(sys.argv[1]), Path(sys.argv[2])
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
       "PYTHONDONTWRITEBYTECODE": "1"}
for name in ("PDH_WORKER", "CLAUDECODE"):
    ENV.pop(name, None)


def run(cwd, *command):
    return subprocess.run(command, cwd=cwd, env=ENV, capture_output=True, text=True, check=False)


def must(cwd, *command):
    result = run(cwd, *command)
    if result.returncode:
        raise SystemExit(f"setup failed: {command}: {result.stdout}{result.stderr}")
    return result.stdout


template = WORK / "template"
# Other tickets are left out: they only make every copy slower.
shutil.copytree(TREE, template, symlinks=True,
                ignore=lambda folder, names: [n for n in names if Path(folder).name == "tickets"
                                              and Path(folder).parent == TREE and (Path(folder) / n).is_dir()])
# The distribution runs pdh/scripts/pdh.py (its ROOT is two levels up); put the tree's scripts/ there,
# as the copy that a product gets from this version.
shutil.copytree(TREE / "scripts", template / "pdh" / "scripts", symlinks=True, dirs_exist_ok=True)
must(template, "git", "init", "-q", "-b", "main")
must(template, "git", "add", "-A")
must(template, "git", "commit", "-q", "-m", "tree")
must(template, "bash", "./ticket.sh", "new", "orders")
TICKET = next(p.name for p in (template / "tickets").iterdir() if p.name.endswith("-orders"))
T = f"tickets/{TICKET}"
must(template, "git", "add", "-A")
must(template, "git", "commit", "-q", "-m", "ticket")
must(template, sys.executable, "pdh/scripts/pdh.py", "request", "open", "--ticket-dir", T, "最初の質問")
(template / "tmp").mkdir(exist_ok=True)
(template / "tmp" / "body.txt").write_text("ファイルの本文\n", encoding="utf-8")
F = "tmp/body.txt"

CASES = {
    # option between the number and the body
    "close-between-ticket-dir": ["close", "Q1", "--ticket-dir", T, "返事"],
    "close-between-ticket-dir-eq": ["close", "Q1", f"--ticket-dir={T}", "返事"],
    "close-between-file": ["close", "Q1", "--file", F, "返事", "--ticket-dir", T],
    "close-before-and-between": ["close", "--file", F, "Q1", "--ticket-dir", T, "返事"],
    "close-between-dashdash": ["close", "Q1", "--ticket-dir", T, "--", "-返事"],
    "update-between-ticket-dir": ["update", "Q1", "--ticket-dir", T, "新しい本文"],
    "update-between-subject": ["update", "Q1", "--subject", "件名", "--ticket-dir", T, "新しい本文"],
    "update-between-file": ["update", "Q1", "--file", F, "--ticket-dir", T, "件名"],
    "update-before-and-between": ["update", "--subject", "件名", "Q1", "--ticket-dir", T, "新しい本文"],
    "cancel-between-ticket-dir": ["cancel", "Q1", "--ticket-dir", T, "理由"],
    "cancel-between-ticket-dir-eq": ["cancel", "Q1", f"--ticket-dir={T}", "理由"],
    "cancel-between-file": ["cancel", "Q1", "--file", F, "--ticket-dir", T, "理由"],
    # orders every version takes today
    "close-after": ["close", "Q1", "返事", "--ticket-dir", T],
    "close-before": ["close", "--ticket-dir", T, "Q1", "返事"],
    "close-file-only": ["close", "Q1", "--file", F, "--ticket-dir", T],
    "close-dashdash-then-option": ["close", "Q1", "--", "-返事", "--ticket-dir", T],
    "update-after": ["update", "Q1", "新しい本文", "--ticket-dir", T, "--subject", "件名"],
    "cancel-after": ["cancel", "Q1", "理由", "--ticket-dir", T],
    "open-body-last": ["open", "--ticket-dir", T, "二つ目の質問"],
    "open-options": ["open", "--to", "human", "--ticket-dir", T, "--subject", "件名", "二つ目の質問"],
    "open-body-first": ["open", "二つ目の質問", "--ticket-dir", T],
    "show-list": ["show", "--ticket-dir", T],
    "show-id-last": ["show", "--ticket-dir", T, "Q1"],
    "show-id-first": ["show", "Q1", "--ticket-dir", T],
    # mistakes
    "error-no-number": ["close", "--ticket-dir", T],
    "error-extra-positional": ["close", "Q1", "a", "b", "--ticket-dir", T],
    "error-unknown-option": ["close", "Q1", "--bogus", "x", "--ticket-dir", T],
    "error-option-without-value": ["update", "Q1", "a", "--ticket-dir", T, "--subject"],
    "error-unused-separator": ["close", "Q1", "--file", F, "返事", "--ticket-dir", T, "--"],
    "help": ["close", "--help"],
}

WORK_RE = re.compile(re.escape(str(WORK.resolve())) + r"/case-[a-z0-9-]+|" + re.escape(str(WORK)) + r"/case-[a-z0-9-]+")
TIME_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SHA_RE = re.compile(r"\b[0-9a-f]{7,40}\b")


def mask(text):
    text = WORK_RE.sub("<W>", text)
    text = text.replace(TICKET, "<T>")
    text = TIME_RE.sub("<TIME>", text)
    return SHA_RE.sub("<SHA>", text)


def read(path):
    return mask(path.read_text(encoding="utf-8")) if path.exists() else None


results = {"python": sys.version.split()[0], "cases": {}}
for name, arguments in CASES.items():
    repo = WORK / f"case-{name}"
    shutil.copytree(template, repo, symlinks=True)
    head = must(repo, "git", "rev-parse", "HEAD").strip()
    done = run(repo, sys.executable, "pdh/scripts/pdh.py", "request", *arguments)
    moved = must(repo, "git", "rev-parse", "HEAD").strip() != head
    stderr = done.stderr.strip().splitlines()
    results["cases"][name] = {
        "args": [mask(item) for item in arguments],
        "rc": done.returncode,
        "stdout": mask(done.stdout),
        "stderr_last": mask(stderr[-1]) if stderr else "",
        "requests": read(repo / T / "requests.md"),
        "progress": read(repo / T / "progress.md"),
        "committed": moved,
        "subject": mask(must(repo, "git", "log", "-1", "--format=%s")) if moved else None,
        "dirty": mask(must(repo, "git", "status", "--porcelain", "--", "tickets")),
    }
json.dump(results, sys.stdout, ensure_ascii=False, indent=1)
