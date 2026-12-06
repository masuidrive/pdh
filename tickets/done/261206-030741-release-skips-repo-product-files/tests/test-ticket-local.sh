#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
revision=$(git -C "$repo" rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
mkdir -p "$ticket_dir/tmp"

python3 -IB - "$repo" "$revision" "$ticket_dir/tmp" <<'PY'
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

repo, revision, tmp = sys.argv[1:]
excluded_dirs = ("pdh/", "tickets/", ".claude/", ".agents/", ".codex/")
excluded_files = {".pdh-install.lock", ".ticket-config.yaml", "ticket.sh",
                  "current_ticket", "scripts/test-all.sh"}
required = {"CLAUDE.md", "AGENTS.md", "product-brief.md", "PRINCIPLES.md"}


def git(directory, *args):
    return subprocess.check_output(["git", "-C", str(directory), *args])


def clone(destination, commit):
    git(repo, "clone", "--quiet", "--no-checkout", ".", str(destination))
    git(destination, "checkout", "--quiet", "-B", "main", commit)


def commit(product, message):
    git(product, "add", "-A")
    git(product, "-c", "user.name=PDH Test", "-c", "user.email=pdh@example.invalid",
        "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", message)


def new_product(product):
    product.mkdir()
    git(product, "init", "--quiet", "--initial-branch=main")
    (product / "README.md").write_text("# Test product\n")
    commit(product, "Create product")


def install(source, product, scratch, *flags):
    env = {**os.environ, "PATH": "/usr/bin:/bin", "TMPDIR": str(scratch)}
    env.pop("PDH_TICKET_SH", None)
    return subprocess.check_output(
        [sys.executable, "-B", str(source / "install.py"), "--target", str(product), *flags],
        env=env, text=True,
    )


def release_inventory(source):
    expected = {}
    for record in git(source, "ls-tree", "-rz", "HEAD").split(b"\0"):
        if not record:
            continue
        meta, raw_name = record.split(b"\t", 1)
        name = os.fsdecode(raw_name)
        if name in excluded_files or name.startswith(excluded_dirs):
            continue
        mode, kind, oid = meta.split()
        assert kind == b"blob", (name, kind)
        expected[name] = (mode, git(source, "cat-file", "blob", oid.decode()))
    assert required <= expected.keys(), f"missing release files: {sorted(required - expected.keys())}"
    return expected


def assert_installed(product, expected):
    snapshot = product / "pdh"
    paths = {path.relative_to(snapshot).as_posix() for path in snapshot.rglob("*")
             if path.is_file() or path.is_symlink()}
    missing = sorted(expected.keys() - paths)
    extra = sorted(paths - expected.keys())
    assert not (missing or extra), f"{product.name}/pdh: missing={missing}, extra={extra}"
    for name in (*excluded_dirs, *sorted(excluded_files)):
        assert not os.path.lexists(snapshot / name), f"{product.name}/pdh: unexpected {name}"
    for name, (mode, data) in expected.items():
        path = snapshot / name
        assert path.is_symlink() == (mode == b"120000"), f"{product.name}/pdh/{name}: type"
        if path.is_symlink():
            assert os.fsencode(os.readlink(path)) == data, f"{product.name}/pdh/{name}: link target"
        else:
            assert path.read_bytes() == data, f"{product.name}/pdh/{name}: contents"
            assert bool(path.stat().st_mode & 0o111) == (mode == b"100755"), f"{product.name}/pdh/{name}: mode"


def assert_current(source, product, scratch):
    result = install(source, product, scratch, "--check")
    changes = [line for line in result.splitlines() if line.startswith(("create\t", "update\t", "delete\t"))]
    assert not changes, f"{product.name}: second --check planned changes: {changes}"


with tempfile.TemporaryDirectory(dir=tmp, prefix="release-test.") as directory:
    scratch = Path(directory)
    candidate = scratch / "candidate"
    clone(candidate, revision)
    expected = release_inventory(candidate)

    fresh = scratch / "fresh"
    new_product(fresh)
    install(candidate, fresh, scratch)
    commit(fresh, "Install PDH from candidate")
    assert_installed(fresh, expected)
    assert_current(candidate, fresh, scratch)
    print(f"AC1 fresh install: {len(expected)} paths, second --check has no changes", flush=True)

    former = scratch / "former"
    clone(former, "19cce4c")
    upgrade = scratch / "upgrade"
    new_product(upgrade)
    install(former, upgrade, scratch)
    commit(upgrade, "Install PDH from 19cce4c")
    result = install(candidate, upgrade, scratch)
    retired = [line for line in result.splitlines() if line.startswith(("delete\t", "retain\t"))]
    print(f"AC1 upgrade from 19cce4c, delete/retain: {retired or 'none'}", flush=True)
    commit(upgrade, "Upgrade PDH to candidate")
    assert_installed(upgrade, expected)
    assert_current(candidate, upgrade, scratch)

    self_hosted = scratch / "self-hosted"
    clone(self_hosted, revision)
    install(candidate, self_hosted, scratch)
    commit(self_hosted, "Upgrade the PDH repository's installation")
    changed = git(self_hosted, "diff", "--no-renames", "--name-only", "-z", revision, "HEAD")
    outside = sorted(os.fsdecode(path) for path in changed.split(b"\0")
                     if path and path != b".pdh-install.lock" and not path.startswith(b"pdh/"))
    print(f"AC2 self-upgrade, changes outside pdh/ and the lock: {outside or 'none'}", flush=True)
    protected = {"product-brief.md", "scripts/test-all.sh", "CLAUDE.md", "AGENTS.md"}
    overwritten = [name for name in outside if name in protected or name.startswith("tickets/")]
    assert not overwritten, f"AC2 modified product files: {overwritten}"
    assert_installed(self_hosted, expected)
    lock = json.loads((self_hosted / ".pdh-install.lock").read_text())
    assert lock["release"] == git(candidate, "rev-parse", "HEAD").decode().strip(), lock["release"]
    assert_current(candidate, self_hosted, scratch)
PY
printf '%s\n' 'チケットの試験に合格（AC1・AC2）'
