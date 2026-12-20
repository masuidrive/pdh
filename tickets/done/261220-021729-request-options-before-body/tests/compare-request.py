"""Compare real request commands against a reference captured with Python 3.14.2.

Pass a source checkout and a JSON path. Run once with --record-reference using
9bce801b61508aa9574bfcac5d7cbfb05cfd3ee4, then use the same JSON with each
candidate interpreter. Use --expect-old-failure to reproduce the original bug.
"""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


WORK = "tickets/261220-000000-request"
RECORDS = (f"{WORK}/progress.md", f"{WORK}/requests.md")
ENTRY = ("pdh/scripts/pdh.py", "request")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z(?:@[0-9a-f]{40})?")


def cases():
    for action in ("close", "update", "cancel"):
        for label, options in (
            ("directory", ["--ticket-dir", WORK]),
            ("directory-equals", [f"--ticket-dir={WORK}"]),
            ("file-and-body", ["--file", "body.txt"]),
            ("literal-body", ["--ticket-dir", WORK, "--"]),
        ):
            body = "--help" if label == "literal-body" else "短い本文"
            yield f"{action}/{label}", [action, "Q1", *options, body], 0, True
        if action == "update":
            yield "update/subject", [action, "Q1", "--subject", "新しい件名", "短い本文"], 0, True
        yield f"{action}/before-and-between", [action, "--ticket-dir", WORK, "Q1", "--file", "body.txt", "本文"], 0, True
        yield f"{action}/before", [action, "--ticket-dir", WORK, "Q1", "前に option"], 0, False
        yield f"{action}/after", [action, "Q1", "後ろに option", "--ticket-dir", WORK], 0, False
        yield f"{action}/file-only", [action, "Q1", "--file", "body.txt"], 0, False
        yield f"{action}/no-number", [action], 2, False
        yield f"{action}/extra-positional", [action, "Q1", "本文", "余分な引数"], 2, False
        yield f"{action}/unknown-option", [action, "Q1", "--bogus", "本文"], 2, False
        yield f"{action}/missing-value", [action, "Q1", "本文", "--file"], 2, False
        yield f"{action}/help", [action, "--help"], 0, False
    yield "close/options-after-separator", ["close", "Q1", "--", "-本文", "--ticket-dir", WORK], 2, False
    yield "close/unused-separator", ["close", "Q1", "本文", "--ticket-dir", WORK, "--"], 2, False
    yield "open", ["open", "--to", "browser-agent", "次の質問"], 0, False
    yield "show", ["show", "--ticket-dir", WORK, "Q1"], 0, False


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


def observe(source, words):
    with tempfile.TemporaryDirectory(prefix="pdh262-") as directory:
        root = Path(directory)
        shutil.copytree(source / "scripts", root / "pdh/scripts")
        (root / WORK).mkdir(parents=True)
        (root / WORK / "ticket.md").write_text("# Request comparison\n", encoding="utf-8")
        (root / "current-ticket").symlink_to(WORK)
        (root / "body.txt").write_text("ファイルの本文\n", encoding="utf-8")
        git(root, "init", "-q")
        git(root, "config", "user.name", "PDH Test")
        git(root, "config", "user.email", "pdh@example.invalid")
        git(root, "config", "commit.gpgsign", "false")
        git(root, "add", "--", WORK)
        git(root, "commit", "-qm", "Create ticket")
        subprocess.run([sys.executable, "-B", *ENTRY, "open", "--to", "browser-agent", "元の質問"],
                       cwd=root, check=True, capture_output=True)
        before = git(root, "rev-parse", "HEAD").strip()
        result = subprocess.run([sys.executable, "-B", *ENTRY, *words], cwd=root, capture_output=True, text=True)
        committed = git(root, "diff", "--name-only", before, "HEAD").splitlines()
        assert not git(root, "status", "--porcelain", "--", *RECORDS), words
        return {
            "exit": result.returncode,
            "stdout": STAMP.sub("<time>", result.stdout),
            "stderr": result.stderr,
            "records": {path: STAMP.sub("<time>", (root / path).read_text(encoding="utf-8")) for path in RECORDS},
            "committed": committed,
            "subject": git(root, "show", "-s", "--format=%s").strip() if committed else None,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("reference", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--record-reference", action="store_true")
    modes.add_argument("--expect-old-failure", action="store_true")
    args = parser.parse_args()
    if args.record_reference and sys.version_info[:3] != (3, 14, 2):
        parser.error("--record-reference requires Python 3.14.2")
    reference = {} if args.record_reference else json.loads(args.reference.read_text(encoding="utf-8"))
    observed = {}
    for label, words, success_or_error, interleaved in cases():
        actual = observe(args.source, words)
        expected = 2 if args.expect_old_failure and interleaved else success_or_error
        assert actual["exit"] == expected, (label, actual)
        if args.expect_old_failure and interleaved:
            assert "unrecognized arguments" in actual["stderr"], (label, actual)
            print(f"{label}: unrecognized arguments (2)")
        if expected == 0:
            if label.endswith("/help"):
                assert actual["stdout"].startswith("usage: "), (label, actual)
            elif label != "show":
                assert actual["committed"] == list(RECORDS), (label, actual)
            if not args.record_reference:
                assert actual == reference[label], (label, reference[label], actual)
        observed[label] = actual
    if args.record_reference:
        args.reference.write_text(json.dumps(observed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Python {sys.version.split()[0]}: {len(observed)} cases matched")


if __name__ == "__main__":
    main()
