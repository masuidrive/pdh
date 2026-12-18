#!/usr/bin/env bash
set -euo pipefail
exec env -u OPENAI_API_KEY python3 - "$0" <<'PY'
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve().parents[3]
baseline = "1a1aabb7d7fbc5372e18c119c006051e7efb6ac5"
counterexample = "75f944844577a33acce1e0ab9af6102ec526fcc9"
test_file = Path("tests/test_install_minimal.py")
layouts = {
    "test_stage_update_skill_claude_directory_and_agents_link": ".claude/skills/pdh-update/SKILL.md",
    "test_stage_update_skill_agents_directory": ".agents/skills/pdh-update/SKILL.md",
}
hidden_files_test = "test_stage_update_skill_refuses_hidden_untracked_and_ignored_files"
tests = [*layouts, "test_stage_update_skill_refuses_dirty_directories",
         "test_locked_update_skill_refuses_a_custom_directory", hidden_files_test]

os.environ["PATH"] = os.pathsep.join(
    str(Path(entry).resolve()) for entry in os.get_exec_path() if entry
    and not any(shutil.which(cli, path=entry) for cli in ("claude", "codex"))
)


def run_tests(label, release, names, *, capture=False):
    result = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "-v",
         *(f"{test_file.stem}.InstallerTest.{name}" for name in names)],
        cwd=release / test_file.parent, text=True, stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )
    if capture:
        print(result.stdout, end="")
    print(f"{label} unittest exit: {result.returncode}", flush=True)
    return result


def run_archive(label, revision, names):
    with tempfile.TemporaryDirectory() as directory:
        release = Path(directory)
        archive = subprocess.check_output(["git", "archive", revision], cwd=root)
        subprocess.run(["tar", "-xf", "-"], cwd=release, input=archive, check=True)
        shutil.copyfile(root / test_file, release / test_file)
        print(f"{label} {revision}", flush=True)
        return run_tests(label, release, names, capture=True)


former = run_archive("Baseline", baseline, tests)
regression = run_archive("Counterexample", counterexample, [hidden_files_test])
print("Candidate", flush=True)
candidate = run_tests("Candidate", root, tests)

for name, path in layouts.items():
    expected = (f"PDH installation stopped: {path}: cannot replace the skill directory "
                "with a link while it contains project changes")
    if (former.returncode != 1 or f"FAIL: {name} (" not in former.stdout
            or expected not in former.stdout):
        sys.exit(f"Baseline did not reproduce the expected failure for {name}")
if (regression.returncode != 1 or f"FAIL: {hidden_files_test} (" not in regression.stdout
        or "AssertionError: 0 != 1 :" not in regression.stdout):
    sys.exit("Counterexample did not reproduce the installer proceeding with hidden files")
if candidate.returncode:
    sys.exit(candidate.returncode)
print("Baseline layout failures and the hidden files counterexample reproduced. All candidate checks passed.")
PY
