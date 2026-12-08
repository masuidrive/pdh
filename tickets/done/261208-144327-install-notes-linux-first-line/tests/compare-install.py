#!/usr/bin/env python3
"""Compare the committed installers on the same product suite fixtures."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

TICKET = Path(__file__).resolve().parents[1]
ROOT = Path(subprocess.check_output(
    ["git", "-C", str(TICKET), "rev-parse", "--show-toplevel"], text=True
).strip())
# Keep the branch's original merge base, even after the ticket lands on main.
BASE = "30495e4afa170204984726b40626c87e1051f379"
LOCK = ".pdh-install.lock"
CHANGED_RELEASE_FILES = ("install.py", "tests/test_install_minimal.py", "docs/known-limits.md")

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from tests.test_install_minimal import (  # noqa: E402
    LINUX_SHEBANG_CASES, LINUX_SHEBANG_NOTE, OTHER_SHEBANG_CASES, write_suite,
)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def init_repo(repo):
    git(repo, "init", "-q", "--initial-branch=trunk")
    git(repo, "config", "user.name", "Fixture")
    git(repo, "config", "user.email", "fixture@example.test")


def commit(repo):
    git(repo, "add", "-f", "-A")
    git(repo, "commit", "-qm", "Snapshot")


def archive_release(work, name, revision):
    release = work / name
    release.mkdir()
    subprocess.run(["tar", "-xf", "-"], cwd=release, input=git(ROOT, "archive", revision), check=True)
    init_repo(release)
    commit(release)
    return release


def snapshot(product):
    entries = {}
    for directory, subdirs, files in os.walk(product):
        parent = Path(directory)
        if parent == product:
            subdirs.remove(".git")
        for name in (*subdirs, *files):
            path = parent / name
            mode = path.lstat().st_mode
            data = os.readlink(path) if stat.S_ISLNK(mode) else path.read_bytes() if stat.S_ISREG(mode) else None
            entries[path.relative_to(product).as_posix()] = mode, data
    return entries


def installed_tree(product, release):
    tree = snapshot(product)
    lock_path = product / LOCK
    lock = json.loads(lock_path.read_bytes())
    assert lock_path.read_bytes() == (json.dumps(lock, indent=2, sort_keys=True) + "\n").encode(), LOCK
    # These payloads and the revision differ because they describe the two
    # archives. Check each against its own release before comparing the rest.
    assert lock.pop("release") == git(release, "rev-parse", "HEAD").decode().strip(), LOCK
    for name in CHANGED_RELEASE_FILES:
        shipped = f"pdh/{name}"
        source = release / name
        mode, data = tree.pop(shipped)
        # The release's own mode depends on who extracted the archive (root keeps 0664), so
        # compare the bytes and the executable bit that the lock records.
        assert data == source.read_bytes(), shipped
        assert bool(mode & 0o111) == bool(source.stat().st_mode & 0o111), shipped
        assert lock["files"].pop(shipped) == {
            "sha256": hashlib.sha256(data).hexdigest(),
            "kind": "file",
            "executable": bool(mode & 0o111),
        }, shipped
    tree[LOCK] = (tree[LOCK][0], lock)
    return tree


def compare_trees(former, current):
    assert former.keys() == current.keys(), sorted(former.keys() ^ current.keys())
    for path, entry in former.items():
        assert entry == current[path], f"different worktree entry: {path}"


def run_installer(release, product, env, flags):
    return subprocess.run(
        [sys.executable, str(release / "install.py"), "--target", str(product), *flags],
        capture_output=True, env=env,
    )


def compare_case(folder, releases, env, first_line, kind, helper, expect_note):
    products = [folder / name for name in ("former", "current")]
    for product in products:
        product.mkdir(parents=True)
        init_repo(product)
        (product / "product-brief.md").write_text("# Product\n", encoding="utf-8")
        write_suite(product, first_line, kind, helper=helper)
        commit(product)
    initial = snapshot(products[0])
    for flags in (("--check",), ()):
        former, current = [run_installer(release, product, env, flags)
                           for release, product in zip(releases, products)]
        assert former.returncode == current.returncode == 0, (former.stderr, current.stderr)
        assert former.stderr == current.stderr, (former.stderr, current.stderr)
        prefix = LINUX_SHEBANG_NOTE.encode()
        current_lines = current.stdout.splitlines(keepends=True)
        notes = [line for line in current_lines if line.startswith(prefix)]
        assert len(notes) == int(expect_note), notes
        if expect_note:
            shown = first_line.replace("\r", r"\r")
            assert f"`{shown}`".encode() in notes[0], notes[0]
            current_lines.remove(notes[0])
        assert former.stdout == b"".join(current_lines), (former.stdout, b"".join(current_lines))
        assert git(products[0], "status", "--porcelain=v1", "-uall") == git(
            products[1], "status", "--porcelain=v1", "-uall"
        )
        if flags:
            for product in products:
                compare_trees(initial, snapshot(product))
        else:
            former_tree, current_tree = [installed_tree(product, release)
                                         for product, release in zip(products, releases)]
            compare_trees(former_tree, current_tree)


def main():
    env = {**os.environ, "PATH": os.defpath}
    for name in ("OPENAI_API_KEY", "PDH_TICKET_SH"):
        env.pop(name, None)
    if shutil.which("codex", path=env["PATH"]):
        raise SystemExit("A Codex-free system PATH is required")
    cases = [(line, kind, helper, True) for line, kind in LINUX_SHEBANG_CASES for helper in (False, True)]
    cases.extend((line, kind, False, False) for line, kind in OTHER_SHEBANG_CASES)
    scratch = TICKET / "tmp"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="compare-install-", dir=scratch) as directory:
        work = Path(directory)
        releases = (archive_release(work, "former-release", BASE), archive_release(work, "current-release", "HEAD"))
        for number, case in enumerate(cases):
            folder = work / f"case-{number}"
            try:
                compare_case(folder, releases, env, *case)
            except AssertionError as exc:
                raise AssertionError(f"Suite {case!r}: {exc}") from exc
            shutil.rmtree(folder)
    print(f"{len(cases)} suite fixtures matched the former installer in both --check and write mode")


if __name__ == "__main__":
    main()
