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

repo, candidate, tmp = sys.argv[1:]
former = "c17976227cf2af9132a012dc3d349a5733b710fd"
ticket = Path("tickets/261201-120000-sample")
local_fields = {"watched", "session"}
cases = (
    ("claude", "review", "claude", "requests/in-repo.md"),
    ("claude", "implement", "codex", None),
    ("codex", "review", "codex", "requests/in-repo.md"),
    ("codex", "implement", "claude", None),
)


def run_product(scratch, revision):
    product = scratch / "product"
    scripts = product / "pdh/scripts"
    scripts.mkdir(parents=True)
    for name in ("pdh.py", "pdh_relabel.py", "pdh_status.py", "pdh_worker.py", "pdh_next.py",
                 "pdh_request.py", "pdh_coverage.py", "spawn-worker.sh"):
        (scripts / name).write_bytes(subprocess.check_output(
            ["git", "-C", repo, "show", f"{revision}:scripts/{name}"]))

    home = scratch / "home/worker-test-user"
    settings = home / ".claude/settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text("{}\n")
    (home / ".codex").mkdir()
    (home / ".codex/config.toml").write_text('model = "test"\n')
    bin_dir = scratch / "bin"
    bin_dir.mkdir()
    (bin_dir / "claude").write_text(r"""#!/usr/bin/env bash
set -eu
cat > /dev/null
if [ "${PDH_WORKER:-}" = review-1 ]; then
  printf '%s\n' '{"changed":true}' > "$HOME/.claude/settings.json"
fi
printf '%s\n' '{"type":"system","session_id":"test-claude-session"}' \
  '{"type":"result","subtype":"success","is_error":false,"result":"claude result"}'
""")
    (bin_dir / "codex").write_text(r"""#!/usr/bin/env bash
set -eu
cat > /dev/null
while [ "$1" != -o ]; do shift; done
printf '%s\n' 'codex result' > "$2"
printf '%s\n' 'session id: test-codex-session' >&2
""")
    for cli in bin_dir.iterdir():
        cli.chmod(0o755)

    env = {**os.environ, "HOME": str(home), "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "CLAUDECODE", "CODEX_THREAD_ID", "PDH_PM_ENGINE", "PDH_WORKER"):
        env.pop(name, None)

    def run(*args):
        result = subprocess.run(args, cwd=product, env=env, capture_output=True, text=True)
        assert result.returncode == 0, (args, result.stdout, result.stderr)
        return result.stdout

    (product / ticket).mkdir(parents=True)
    (product / ticket / "ticket.md").write_text("---\ndescription: sample\n---\n")
    (product / "current-ticket").symlink_to(ticket)
    (product / ".gitignore").write_text("/current-ticket\n/tickets/*/tmp/\n")
    (product / ".pdh-config.json").write_text('{"order_check": "warn"}\n')
    (product / "requests").mkdir()
    (product / "requests/in-repo.md").write_text("依頼\n", encoding="utf-8")
    outside = scratch / "outside.md"
    outside.write_text("依頼\n", encoding="utf-8")
    run("git", "init", "-q")
    run("git", "add", "-A")
    run("git", "-c", "user.name=PDH Test", "-c", "user.email=pdh@example.invalid",
        "-c", "commit.gpgSign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Sample product")
    pdh = (sys.executable, "-EB", "pdh/scripts/pdh.py", "worker")
    notice = f"note: 利用者の設定 {settings} が、読み手を起こしたときから変わった"
    for pm, role, engine, request in cases:
        started = run(*pdh, "start", role, request or str(outside), "--pm-engine", pm)
        status, named, *_ = started.splitlines()[0].split()
        assert status == "STARTED" and named.startswith("name="), started
        name = named.removeprefix("name=")
        waited = run(*pdh, "wait", name, "--seconds", "30", "--lines", "0")
        assert waited.startswith(f"DONE name={name} rc=0 engine={engine} "), waited
        if role == "review" and pm == "claude":
            assert notice in waited, (name, waited)
        else:
            assert "note: 利用者の設定 " not in waited, (name, waited)
        run("git", "check-ignore", f"{ticket}/tmp/workers/{name}/prompt.md")
    workers = json.loads((product / ticket / "workers.json").read_text())["workers"]
    assert [(row["pm_engine"], row["role"], row["engine"]) for row in workers] == [
        (pm, role, engine) for pm, role, engine, _ in cases]
    return workers, outside, home


def strings(entry):
    if isinstance(entry, dict):
        for value in entry.values():
            yield from strings(value)
    elif isinstance(entry, list):
        for value in entry:
            yield from strings(value)
    elif isinstance(entry, str):
        yield entry


with tempfile.TemporaryDirectory(prefix="worker-record.", dir=tmp) as directory:
    scratch = Path(directory)
    old, old_outside, _ = run_product(scratch / "former", former)
    new, _, new_home = run_product(scratch / "candidate", candidate)
    for before, after, (_, role, _, request) in zip(old, new, cases, strict=True):
        name = before["name"]
        assert after["name"] == name, name
        assert before["session"], (name, "former session")
        if role == "review":
            assert before["watched"], (name, "former watched")
        assert before["request"] == (request or str(old_outside)), (name, "former request")
        expected = before.keys() - local_fields
        assert after.keys() == expected, (name, "candidate fields", after.keys() - expected, expected - after.keys())
        for value in strings(after):
            assert not value.startswith("/") and str(scratch) not in value and str(new_home) not in value, (
                name, "candidate absolute path")
        assert after["request"] == (request or old_outside.name), (name, "candidate request")
        print(f"AC1 {name}: fields and paths")
    print("AC2: Claude settings change reported on both revisions")
PY
