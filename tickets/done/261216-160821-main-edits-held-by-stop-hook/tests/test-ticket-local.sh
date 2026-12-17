#!/usr/bin/env bash
set -euo pipefail
tests_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
release=$(git -C "$tests_dir" rev-parse --show-toplevel)
exec python3 - "$release" "$tests_dir/../scope.md" <<'PY'
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

release = Path(sys.argv[1]).resolve()
previous = "d0dc4476432eb0c0be2e5cce685e333a9727b2d3"
scope = Path(sys.argv[2])
rule = re.search(r"1行: 「(.*?)」", scope.read_text())[1]
env = {key: value for key, value in os.environ.items() if key != "PDH_WORKER"}


def run(cwd, *args, input=None):
    result = subprocess.run(args, cwd=cwd, text=True, input=input, capture_output=True, env=env)
    if result.returncode:
        raise AssertionError(f"{args}: exit {result.returncode}\n{result.stdout}{result.stderr}")
    return result.stdout


def git(cwd, *args):
    return run(cwd, "git", *args).strip()


def new_product(path):
    git(path.parent, "init", "-q", "-b", "main", str(path))
    git(path, "config", "user.name", "PDH ticket test")
    git(path, "config", "user.email", "pdh@example.invalid")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "config", "core.hooksPath", ".git/no-hooks")
    (path / "calc.py").write_text("value = 1\n")
    (path / "product-brief.md").write_text("# 計算の試験\n")
    (path / ".gitignore").write_text("tmp/\n")
    commit(path, "製品を作る")


def commit(path, subject):
    git(path, "add", "-A")
    git(path, "commit", "-qm", subject)
    return git(path, "rev-parse", "--short", "HEAD")


def install(path, source=release, *options):
    return run(source, sys.executable, "install.py", "--target", str(path), *options)


def instructions(path):
    return {name: (path / name).read_text().splitlines().count(rule) for name in ("CLAUDE.md", "AGENTS.md")}


def stop(path, engine):
    event = {"cwd": str(path), "session_id": str(uuid.uuid4()), "hook_event_name": "Stop",
             "stop_hook_active": False, "last_assistant_message": "計算を確認しました。",
             "transcript_path": str(scratch / f"{engine}.jsonl")}
    if engine == "codex":
        event.update(turn_id="turn-1", model="gpt-5")
    else:
        event["permission_mode"] = "default"
    output = run(path, sys.executable, "pdh/scripts/pdh-stop-hook.py", input=json.dumps(event))
    if not output:
        return None
    result = json.loads(output)
    assert result["decision"] == "block", result
    assert result["reason"].endswith(rule), result
    return result["reason"]


def check_stop(path, *expected, omitted=()):
    for engine in ("claude", "codex"):
        reason = stop(path, engine)
        if not expected:
            assert reason is None, (engine, reason)
        else:
            assert reason is not None and all(part in reason for part in expected), (engine, reason, expected)
            assert all(part not in reason for part in omitted), (engine, reason, omitted)


with tempfile.TemporaryDirectory(prefix="pdh-stop-ticket-") as workspace:
    scratch = Path(workspace).resolve()
    (scratch / "claude.jsonl").write_text(json.dumps({
        "type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "tool_use", "name": "Edit", "input": {"file_path": "calc.py"}}
        ]}
    }) + "\n")
    (scratch / "codex.jsonl").write_text(json.dumps({
        "type": "response_item", "payload": {"type": "function_call", "name": "exec_command",
                                             "arguments": json.dumps({"cmd": "printf '%s' 'value = 2' > calc.py"})}
    }) + "\n")
    env["TMPDIR"] = str(scratch)
    product = scratch / "product"
    new_product(product)
    install(product)
    commit(product, "PDH を導入する")
    remote = scratch / "remote.git"
    git(scratch, "init", "-q", "--bare", str(remote))
    git(product, "remote", "add", "origin", str(remote))
    git(product, "push", "-qu", "origin", "main")

    # 1. Both Stop input formats see the base checkout and the same paths.
    (product / "calc.py").write_text("value = 2\n")
    (product / "notes.py").touch()
    (product / "tmp").mkdir(exist_ok=True)
    (product / "tmp/ignored.py").touch()
    check_stop(product, str(product), "- calc.py", "- notes.py", "戻すか", "`./ticket.sh start` で作ったブランチへ移",
               "この会話が変えたものでなければ戻さずに人に知らせ", omitted=("tmp/ignored.py",))
    print("1: Claude Code と Codex CLI の Stop 入力で作業ツリーの変更を検出")

    # 2. Record changes and changes during installation are allowed.
    git(product, "restore", "calc.py")
    (product / "notes.py").unlink()
    (product / "tickets").mkdir(exist_ok=True)
    (product / "tickets/note.md").touch()
    (product / ".pdh-config.json").write_text("{}\n")
    (product / "product-brief.md").write_text("# 計算の試験を更新\n")
    check_stop(product)
    lock = product / ".pdh-install.lock"
    lock.write_text(lock.read_text() + "\n")
    (product / "CLAUDE.md").write_text("導入途中\n")
    check_stop(product)
    git(product, "restore", ".pdh-install.lock", "CLAUDE.md")
    print("2: 記録・設定・無視ファイルと、ロックが変わっている間の変更を通過")

    # 3. Exempt commits, including a merge that only brings pushed product changes.
    commit(product, "チケットの記録と設定を更新")
    (product / "tickets/done/example").mkdir(parents=True)
    (product / "tickets/done/example/ticket.md").touch()
    (product / "calc.py").write_text("value = 3\n")
    commit(product, "チケットを閉じる squash の形")
    lock.write_text(lock.read_text() + "\n")
    (product / "calc.py").write_text("value = 4\n")
    commit(product, "PDH を更新する")
    git(product, "switch", "-c", "remote-change", "origin/main")
    (product / "remote.txt").touch()
    commit(product, "リモート側の製品変更")
    git(product, "push", "-q", "origin", "HEAD:main")
    git(product, "switch", "main")
    git(product, "merge", "-q", "--no-ff", "--no-edit", "origin/main")
    check_stop(product)

    (product / "direct.txt").touch()
    direct_sha = commit(product, "ベースに直接入れた製品変更")
    check_stop(product, f"{direct_sha} ベースに直接入れた製品変更")
    git(product, "switch", "-c", "unpublished-change")
    (product / "calc.py").write_text("value = 5\n")
    subject = "未 push の製品変更"
    sha = commit(product, subject)
    assert not git(product, "status", "--porcelain")
    check_stop(product, direct_sha, omitted=(sha,))
    git(product, "switch", "main")
    git(product, "merge", "-q", "--no-ff", "-m", "未 push の変更を取り込む", "unpublished-change")
    check_stop(product, f"{sha} {subject}", "commit を消さず push もせずに人に知らせ",
               omitted=("未 push の変更を取り込む",))
    git(product, "branch", "--unset-upstream")
    check_stop(product, f"{sha} {subject}")
    git(product, "remote", "remove", "origin")
    check_stop(product)
    print("3: 未 push の commit、upstream 無し、remote 無し、各除外を照合")

    # 5. Start a real ticket worktree and verify the original checkout is listed and inspected.
    ticket = "261216-160821-stop-check"
    run(product, "./ticket.sh", "new", "stop-check", "--created-at", "261216-160821")
    run(product, "./ticket.sh", "start", "--worktree", ticket)
    listing = git(product, "worktree", "list", "--porcelain").split("\n\n")
    assert listing[0].splitlines()[0] == f"worktree {product}", listing
    worktree = Path(next(record.splitlines()[0].removeprefix("worktree ") for record in listing
                         if f"refs/heads/features/{ticket}" in record.splitlines()[-1]))
    (product / "calc.py").write_text("value = 6\n")
    check_stop(worktree, str(product), "- calc.py")
    print("5: チケットの worktree から元の checkout の変更を検出")

    # 6. A fresh install and update from the previous release, including an external link.
    fresh = scratch / "fresh"
    new_product(fresh)
    install(fresh)
    assert instructions(fresh) == {"CLAUDE.md": 1, "AGENTS.md": 1}
    assert install(fresh, release, "--check") == "PDH already up to date\n"

    before = scratch / "previous-release"
    git(scratch, "clone", "-q", "--shared", "--no-checkout", str(release), str(before))
    git(before, "checkout", "-q", "--detach", previous)
    updated = scratch / "updated"
    new_product(updated)
    install(updated, before)
    assert instructions(updated) == {"CLAUDE.md": 0, "AGENTS.md": 0}
    commit(updated, "更新前の版を導入する")
    hook_files = (".claude/settings.json", ".codex/hooks.json")
    hook_settings = {name: (updated / name).read_bytes() for name in hook_files}
    install(updated)
    assert instructions(updated) == {"CLAUDE.md": 1, "AGENTS.md": 1}
    assert {name: (updated / name).read_bytes() for name in hook_files} == hook_settings
    assert install(updated, release, "--check") == "PDH already up to date\n"

    external = scratch / "external"
    new_product(external)
    external_instructions = scratch / "shared-agents.md"
    old_text = (fresh / "AGENTS.md").read_text().replace(rule + "\n", "")
    external_instructions.write_text(old_text)
    (external / "AGENTS.md").symlink_to(external_instructions)
    commit(external, "外部の手順書へのリンクを作る")
    result = install(external)
    note = f"note\tAGENTS.md -> {external_instructions}: target is outside the project. Add this line to the target: {rule}"
    assert note in result.splitlines(), result
    assert external_instructions.read_text() == old_text
    assert install(external, release, "--check").splitlines() == ["PDH already up to date", note]
    print("6: 新規導入・更新・外部リンクの note と再チェックを照合")
PY
