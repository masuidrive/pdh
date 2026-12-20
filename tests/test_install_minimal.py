"""Exercise the release's ordinary installer and its ticket entrypoints."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

# This suite may itself be run inside a worker that `pdh.py worker` started: what it tests runs as the PM's.
os.environ.pop("PDH_WORKER", None)
ROOT = Path(__file__).resolve().parents[1]
FORMER_RELEASE = "cc95056cc1cd59958fbbcf1125e3c9d1eb21161e"
# The last release that placed pdh-flow.md in the project and pointed CLAUDE.md and AGENTS.md at it.
ENTRY_RELEASE = "3554f6a33b818ae41510bdbc9f772f2400936ab9"
PRE_SUITE_TREE_CHECK_RELEASE = "c2b2afd44ff83ec6544d38a8496973c8bf9ce622"  # Parent of 5d09514.
STATUS_AFTER_START = 'post_start_command: "python3 pdh/scripts/pdh.py status || true"'
NOTE_AFTER_START = ("note\t.ticket-config.yaml keeps the project's post_start_command; to show the PDH step "
                    "after ./ticket.sh start, append: ; python3 pdh/scripts/pdh.py status || true\n")
NOTE_CODEX_HOOK = ("note\t.codex/hooks.json: PDH の hook の項目を足すか書き換える。"
                   "Codex を使うなら、適用したあと Codex の /hooks で信頼する")
SUITE_HEADER = (ROOT / "scripts/test-all.sh").read_text().splitlines()[1].replace("../scripts", "../pdh/scripts")
SUITE_NOTE = "note\tscripts/test-all.sh: "
SUITE_TREE_CHECK_NOTE = (
    SUITE_NOTE + "この版から、起動時に tickets/ の外に commit していない変更が無い全体試験は、"
    "本体が終わったときに tickets/ の外が変わっていると（試験の中の commit を含む）、"
    "変わったパスを表示し、成功を記録せずに失敗で終わる。試験が作るファイルは .gitignore に入れ、"
    "追跡しているファイルを書き換える試験は作業ツリーの外の一時ディレクトリに写して書き換える"
)
LINUX_SHEBANG_NOTE = SUITE_NOTE + "1行目 "
LINUX_SHEBANG_CASES = (
    ("#!/bin/bash -e -u", "file"),
    ("#!/bin/bash -euo pipefail", "file"),
    ("#!/bin/bash -o errexit", "file"),
    ("#!/usr/bin/env bash -eu", "file"),
    ("#!/bin/sh -e -u", "file"),
    ("#!/bin/dash -e -u", "file"),
    ("#!/bin/zsh -e -u", "file"),
    ("#!/bin/bash -e\t-u", "file"),
    ("#!/usr/bin/env -i bash", "file"),
    ("#!/bin/bash -e -u", "symlink"),
    ("#!/bin/bash -e -u\r", "file"),
)
OTHER_SHEBANG_CASES = (
    ("", "missing"),
    ("", "directory"),
    ("", "broken symlink"),
    ("#!/bin/bash -e -u", "nonexecutable"),
    ("# /bin/bash -e -u", "file"),
    ("#!/usr/bin/perl -w -l", "file"),
    ("#!/usr/bin/python3 -u -B", "file"),
    ("#!/bin/bash -eu", "file"),
    ("#!/bin/bash -e ", "file"),
    ("#! /bin/bash -e", "file"),
    ("#!/usr/bin/env bash", "file"),
    ("#!/usr/bin/env -S bash -e -u", "file"),
    ("#!/usr/bin/env -Sbash -e -u", "file"),
)
CONFIG = """default_branch: "trunk"
branch_prefix: "features/"
repository: "product-remote"
worktree_mode: true
auto_push: false
delete_remote_on_close: false
pre_close_command: "bash scripts/check-pdh-ticket.sh"
require_checklist: true
require_checklist_groups:
  - "Required-Probes"
  - "Checklist"
post_start_command: "printf preparing"
ticket_files:
  - path: progress.md
    content: |
      # Progress: $$TICKET_NAME$$
note_content: |
  ## Status: PDH-ticket-write

  ## Required-Probes
  - [x] Keep the old probe

  ## Checklist
  - [x] Keep the old checklist
default_content: |
  ### Why
  Keep an old ticket workflow.
"""
OLD_CHECK = """#!/usr/bin/env bash
set -e
printf '%s\\n' legacy-pre-close
ticket_is_on_this_branch() { return 0; }
tickets_dir=tickets
for t in "$tickets_dir"/*/ticket.md; do
  [ -f "$t" ] || continue
  d=${t%/ticket.md}
  ticket_is_on_this_branch "$d" || continue
  seen=1
  printf 'legacy ticket: %s\\n' "$d"
done
"""
READ_BRIEF = "作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。"
BRANCH_RULE = '製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。'
INSTRUCTIONS = READ_BRIEF + "\n" + BRANCH_RULE + "\n"


def write_suite(project, first_line, kind, *, helper=False):
    suite = project / "scripts/test-all.sh"
    suite.unlink(missing_ok=True)
    if kind == "missing":
        return suite
    suite.parent.mkdir(parents=True, exist_ok=True)
    if kind == "directory":
        suite.mkdir()
    elif kind == "broken symlink":
        suite.symlink_to("missing.sh")
    else:
        script = suite.with_name("product-suite.sh") if kind == "symlink" else suite
        body = SUITE_HEADER + "\n" if helper else ""
        script.write_bytes(f"{first_line}\n{body}exit 0\n".encode())
        script.chmod(0o644 if kind == "nonexecutable" else 0o755)
        if kind == "symlink":
            suite.symlink_to(script.name)
    return suite


class InstallerTest(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.work = Path(self.scratch.name)
        self.release = self.work / "release"
        self.release.mkdir()
        for name in ("install.py", "migration.py", "README.md", "USAGE.md"):
            shutil.copyfile(ROOT / name, self.release / name)
        for name in ("integration", "scripts", "checks", "skills"):
            shutil.copytree(ROOT / name, self.release / name, symlinks=True,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        self.init_repo(self.release)
        template = self.release / "claude/templates/.ticket-config.yaml"
        self.write(template, CONFIG)
        self.commit(self.release, "legacy template")
        self.old_revision = self.run_git(self.release, "rev-parse", "HEAD").strip()
        self.project = self.work / "product"
        self.init_repo(self.project)
        self.write(self.project / "product-brief.md", "# My product\n")
        self.write(self.project / "tickets/README.md", "Product-specific ticket notes.\n")
        self.write(self.project / "scripts/test-all.sh", "#!/usr/bin/env bash\n" + SUITE_HEADER + "\nexit 0\n", 0o755)
        self.write(self.project / "scripts/checks/product.sh", "local check\n", 0o755)
        self.write(self.project / ".gitignore", "local-generated.txt\n")
        self.commit(self.project, "product settings")

    def test_rejects_other_suite_commands_without_writing_anything(self):
        for name, command in (("AGENTS.md", "tools/test-all.sh"), ("CLAUDE.md", "pdh/tools/test-all.sh"),
                              ("README.md", "tools/test-all.sh"), ("README.md", "tools/test-all.sh."),
                              (".github/workflows/ci.yml", "tools/test-all.sh"),
                              (".github/workflows/ci.yaml", "pdh/tools/test-all.sh")):
            with self.subTest(path=name, command=command):
                path = self.project / name
                self.write(path, f"# Project steps\nrun: bash {command}\n")
                self.commit(self.project, "Name a different suite command")
                for options in (("--check",), ()):
                    result = self.install(*options, expect=1)
                    self.assertIn(f"{name}:2:", result.stderr)
                    self.assertEqual(self.run_git(self.project, "status", "--porcelain"), "")
                    self.assertFalse((self.project / "pdh").exists())
                    self.assertFalse((self.project / ".pdh-install.lock").exists())
                self.write(path, "# scripts/test-all.sh ./scripts/test-all.sh myscripts/test-all.sh e2e-test-all.sh\n"
                                 "# The backup is tools/test-all.sh.bak.\n")
                self.commit(self.project, "Use the product suite command")
        self.install("--check")
        self.install()

    def test_installs_a_nonpassing_suite_template_and_leaves_it_on_the_next_check(self):
        self.project = self.work / "unborn"
        self.init_repo(self.project)
        script = self.project / "scripts/test-all.sh"
        self.install()
        self.assertEqual(script.read_text().splitlines()[1], SUITE_HEADER)
        self.assertIn(SUITE_HEADER, (ROOT / "INSTALL.md").read_text().splitlines())
        self.assertTrue(os.access(script, os.X_OK))
        for committed in (False, True):
            with self.subTest(committed=committed):
                if committed:
                    self.commit(self.project, "Install the suite template")
                result = subprocess.run(["bash", "scripts/test-all.sh"], cwd=self.project, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stderr.splitlines(), ["このファイルに製品の全体試験を書いてください。"])
                self.assertFalse(list((self.project / ".git/pdh-suite").glob("*.txt")))
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_preserves_an_existing_suite_and_shows_the_same_helper_line_on_update(self):
        script = self.project / "scripts/test-all.sh"
        self.write(script, "#!/bin/bash\nexit 0\n", 0o755)
        original = script.read_bytes()
        self.commit(self.project, "Use a suite without the helper")
        for message in ("Install PDH", "Update PDH"):
            self.write(self.release / "README.md", message + "\n")
            self.commit(self.release, message)
            for options in (("--check",), ()):
                result = self.install(*options)
                notes = [line for line in result.stdout.splitlines() if line.startswith("note\tscripts/test-all.sh:")]
                self.assertEqual(len(notes), 1, result.stdout)
                self.assertTrue(notes[0].endswith(SUITE_HEADER), notes)
                self.assertEqual(script.read_bytes(), original)
            self.commit(self.project, message)
        self.write(script, "#!/bin/bash\n" + SUITE_HEADER + "\nexit 0\n", 0o755)
        self.commit(self.project, "Add the suite helper")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_update_from_before_suite_tree_check_warns_once(self):
        self.install_former(revision=PRE_SUITE_TREE_CHECK_RELEASE)
        for flags in (("--check",), ()):
            with self.subTest(flags=flags):
                self.assertEqual(self.install(*flags).stdout.splitlines().count(SUITE_TREE_CHECK_NOTE), 1)
        self.commit(self.project, "Update PDH")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_update_from_before_suite_tree_check_without_suite_helper(self):
        self.write(self.project / "scripts/test-all.sh", "#!/bin/bash\nexit 0\n", 0o755)
        self.commit(self.project, "Use a suite without the helper")
        self.install_former(revision=PRE_SUITE_TREE_CHECK_RELEASE)
        for flags in (("--check",), ()):
            with self.subTest(flags=flags):
                notes = [line for line in self.install(*flags).stdout.splitlines() if line.startswith(SUITE_NOTE)]
                self.assertEqual(notes, [SUITE_NOTE + "結果を使い回すには shebang の次にこの1行を足す: " + SUITE_HEADER])

    def test_constraint_suite_entry_text_mid_line_counts_as_the_helper_line(self):
        """制約: 行の途中のコメントにある pdh.suite_entry( も PDH の1行と見なす。"""
        self.write(self.project / "scripts/test-all.sh",
                   "#!/bin/bash\nexit 0  # This suite does not call pdh.suite_entry(\n", 0o755)
        self.commit(self.project, "Use a suite that only mentions the helper in an inline comment")
        self.install_former(revision=PRE_SUITE_TREE_CHECK_RELEASE)
        result = self.install("--check")
        notes = [line for line in result.stdout.splitlines() if line.startswith(SUITE_NOTE)]
        self.assertEqual(notes, [SUITE_TREE_CHECK_NOTE])

    def test_installer_notes_linux_shebang_in_plan_apply_and_current_install(self):
        original = self.project
        for number, (first_line, kind) in enumerate(LINUX_SHEBANG_CASES):
            for helper in (False, True):
                with self.subTest(first_line=first_line, kind=kind, helper=helper):
                    self.project = self.work / f"linux-{number}-{helper}"
                    shutil.copytree(original, self.project, symlinks=True)
                    suite = write_suite(self.project, first_line, kind, helper=helper)
                    before = suite.read_bytes(), suite.stat().st_mode
                    link = os.readlink(suite) if kind == "symlink" else None
                    self.commit(self.project, "Set product suite shebang")
                    for phase, flags in (("plan", ("--check",)), ("apply", ()), ("current", ("--check",))):
                        with self.subTest(phase=phase):
                            result = self.install(*flags)
                            lines = result.stdout.splitlines()
                            if phase == "current":
                                self.assertEqual(lines[0], "PDH already up to date")
                            notes = [line for line in lines if line.startswith(SUITE_NOTE)]
                            linux_notes = [line for line in notes if line.startswith(LINUX_SHEBANG_NOTE)]
                            self.assertEqual(len(linux_notes), 1, result.stdout)
                            note, = linux_notes
                            helper_note = SUITE_NOTE + "結果を使い回すには shebang の次にこの1行を足す: " + SUITE_HEADER
                            self.assertEqual(notes, [note] if helper else [helper_note, note])
                            if not helper:
                                self.assertEqual(lines[lines.index(note) - 1], helper_note)
                            shown = first_line.replace("\r", r"\r")
                            for fragment in (
                                f"`{shown}`",
                                "Linux では interpreter より後ろが1つの語として渡されるため、本体の前で止まる",
                                "./scripts/test-all.sh でも pdh.py next の全体試験でも本体は回らない",
                                "interpreter より後ろを1語以下",
                                "`#!/bin/bash`", "`#!/usr/bin/env bash`",
                                "本体の set で指定する", "`set -euo pipefail`",
                            ):
                                self.assertIn(fragment, note)
                            self.assertEqual((suite.read_bytes(), suite.stat().st_mode), before)
                            self.assertEqual(os.readlink(suite) if suite.is_symlink() else None, link)
                        if phase == "apply":
                            self.commit(self.project, "Install PDH")

    def test_installer_omits_linux_shebang_note_for_other_suites(self):
        original = self.project
        for number, (first_line, kind) in enumerate(OTHER_SHEBANG_CASES):
            with self.subTest(first_line=first_line, kind=kind):
                self.project = self.work / f"other-{number}"
                shutil.copytree(original, self.project, symlinks=True)
                write_suite(self.project, first_line, kind)
                self.assertNotIn(LINUX_SHEBANG_NOTE, self.install("--check").stdout)

    def test_constraint_installer_only_exempts_env_options_starting_with_uppercase_s(self):
        """制約: env の語分割のうち、2つ目の語が -S で始まる形を除く。"""
        for option, expected in (("-vS", True), ("-S", False)):
            with self.subTest(option=option):
                write_suite(self.project, f"#!/usr/bin/env {option} bash -e -u", "file")
                result = self.install("--check")
                self.assertEqual(LINUX_SHEBANG_NOTE in result.stdout, expected, result.stdout)

    def init_repo(self, path):
        path.mkdir(exist_ok=True)
        self.run_git(path, "init", "--initial-branch=trunk")
        self.run_git(path, "config", "user.name", "Fixture")
        self.run_git(path, "config", "user.email", "fixture@example.test")

    @staticmethod
    def write(path, value, mode=0o644):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
        path.chmod(mode)

    @staticmethod
    def run_git(path, *args):
        return subprocess.run(
            ["git", "-C", str(path), *args], check=True,
            capture_output=True, text=True,
        ).stdout

    def commit(self, path, message):
        self.run_git(path, "add", "-A")
        self.run_git(path, "commit", "-m", message)

    def path_without_codex(self):
        """PATH for an installer that must not reach a Codex CLI the machine happens to have."""
        kept = []
        for number, directory in enumerate(os.environ["PATH"].split(os.pathsep)):
            if os.path.exists(os.path.join(directory, "codex")):
                mirror = self.work / f"path-{number}"
                if not mirror.exists():
                    mirror.mkdir()
                    for entry in os.listdir(directory):
                        if entry != "codex":
                            (mirror / entry).symlink_to(os.path.join(directory, entry))
                directory = str(mirror)
            kept.append(directory)
        return os.pathsep.join(kept)

    def install(self, *flags, expect=0, env=None, encoding=None):
        """Run the release's installer; a value of None in env takes that variable away."""
        environment = {**os.environ, "PATH": self.path_without_codex(), **(env or {})}
        result = subprocess.run(
            [sys.executable, str(self.release / "install.py"), "--target", str(self.project), *flags],
            cwd=self.work, capture_output=True, text=True, encoding=encoding,
            env={key: value for key, value in environment.items() if value is not None},
        )
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return result

    def install_former(self, *, real_agents=False, revision=FORMER_RELEASE):
        former = self.work / "former-release"
        former.mkdir()
        archive = subprocess.check_output(["git", "-C", str(ROOT), "archive", revision])
        subprocess.run(["tar", "-xf", "-"], cwd=former, input=archive, check=True)
        if revision != FORMER_RELEASE:
            # Later installers read their files from the release's own commit.
            self.init_repo(former)
            self.commit(former, "the former release")
        if real_agents:
            (self.project / ".agents/skills/pdh").mkdir(parents=True)
        subprocess.run([sys.executable, str(former / "install.py"), "--target", str(self.project)],
                       check=True, capture_output=True, env={**os.environ, "PATH": self.path_without_codex()})
        self.commit(self.project, "install the previous shared distribution")

    def ticket(self, *args, extra=None):
        return subprocess.run(
            ["bash", "ticket.sh", *args], cwd=self.project, capture_output=True, text=True,
            env={**os.environ, **(extra or {})},
        )

    def legacy(self, *, with_workflow=False):
        config = CONFIG + (
            "# Based on https://github.com/masuidrive/pdh/blob/"
            f"{self.old_revision}/claude/templates/.ticket-config.yaml\n"
        )
        self.write(self.project / ".ticket-config.yaml", config)
        self.write(self.project / "scripts/check-pdh-ticket.sh", OLD_CHECK, 0o755)
        self.write(self.project / ".pdh-lock", (
            f"# upstream: masuidrive/pdh@{self.old_revision}\n"
            f"scripts/check-pdh-ticket.sh\tclaude/templates/check-pdh-ticket.sh\t"
            f"{hashlib.sha256(OLD_CHECK.encode()).hexdigest()}\n"
        ))
        name = "261125-090000-keep-legacy"
        self.write(self.project / "tickets" / name / "ticket.md", "---\npriority: 2\ncreated_at: '2026-11-25T09:00:00Z'\nstarted_at: null\nclosed_at: null\n---\n\n# Retain\n")
        self.write(self.project / "tickets" / name / "note.md", "## Required-Probes\n- [x] Done\n\n## Checklist\n- [x] Done\n")
        if with_workflow:
            self.write(self.project / ".github/workflows/product-checks.yml", "name: Product checks\n")
        self.commit(self.project, "legacy project")
        return name

    def test_fresh_check_is_read_only_and_reapply_is_a_no_op(self):
        status = self.run_git(self.project, "status", "--short")
        checked = self.install("--check")
        self.assertIn("create\tcurrent_ticket", checked.stdout)
        self.assertFalse(any(line.startswith(SUITE_NOTE) for line in checked.stdout.splitlines()))
        self.assertEqual(self.run_git(self.project, "status", "--short"), status)
        self.assertFalse((self.project / ".ticket-config.yaml").exists())
        self.assertFalse((self.release / "__pycache__").exists())

        self.assertEqual(checked.stdout, self.install().stdout)
        self.assertIn('default_branch: "trunk"', (self.project / ".ticket-config.yaml").read_text())
        self.assertEqual(os.readlink(self.project / "current_ticket"), "current-ticket")
        for engine in (".agents", ".claude"):
            for skill in ("pdh", "pdh-update", "pdh-file-issue"):
                alias = self.project / engine / "skills" / skill
                self.assertEqual(os.readlink(alias), f"../../pdh/skills/{skill}")
                self.assertTrue((alias / "SKILL.md").is_file())
        self.assertTrue(os.access(self.project / "ticket.sh", os.X_OK))
        self.assertEqual((self.project / "tickets/README.md").read_text(), "Product-specific ticket notes.\n")
        self.assertEqual((self.project / "scripts/checks/product.sh").read_text(), "local check\n")
        for name in (".claude/settings.json", ".codex/hooks.json"):
            self.assertIn(f"create\t{name}", checked.stdout)
            (handler,), = [group["hooks"] for group in json.loads((self.project / name).read_text())["hooks"]["Stop"]]
            self.assertIn("pdh/scripts/pdh-stop-hook.py", handler["command"])
        self.assertTrue((self.project / "pdh/scripts/pdh-stop-hook.py").is_file())
        self.assert_installed_compact_hook()
        self.commit(self.project, "Install PDH")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        self.assertEqual(self.install().stdout, "PDH already up to date\n")

    def assert_installed_compact_hook(self):
        claude = json.loads((self.project / ".claude/settings.json").read_text())
        codex = json.loads((self.project / ".codex/hooks.json").read_text())
        group, = claude["hooks"]["SessionStart"]
        self.assertEqual(group["matcher"], "compact")
        handler, = group["hooks"]
        self.assertEqual(handler["type"], "command")
        hook = "pdh/scripts/pdh-compact-hook.sh"
        self.assertIn(hook, handler["command"])
        self.assertTrue(os.access(self.project / hook, os.X_OK))
        self.assertNotIn("SessionStart", codex["hooks"])

    def assert_installed_brief_guide(self):
        guide = Path("skills/pdh/references/brief.md")
        expected = (ROOT / guide).read_bytes()
        for directory in ("pdh", ".claude", ".agents"):
            with self.subTest(directory=directory):
                self.assertEqual((self.project / directory / guide).read_bytes(), expected)

    def test_fresh_install_ships_the_brief_guide(self):
        self.install()
        self.assert_installed_brief_guide()

    def test_update_adds_the_brief_guide_once(self):
        guide = Path("skills/pdh/references/brief.md")
        (self.release / guide).unlink()
        self.commit(self.release, "Release without the Brief guide")
        self.install()
        self.assertFalse((self.project / "pdh" / guide).exists())
        self.commit(self.project, "Install the release without the guide")

        shutil.copyfile(ROOT / guide, self.release / guide)
        self.commit(self.release, "Release the Brief guide")
        self.assertIn(f"create\tpdh/{guide}\n", self.install("--check").stdout)
        self.install()
        self.assert_installed_brief_guide()
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_update_adds_the_file_issue_skill_once(self):
        self.install_former(revision="55cdf91de4df32f6667479b61cd26ee709239ae8")
        skill = Path("skills/pdh-file-issue/SKILL.md")
        installed = self.project / "pdh" / skill
        aliases = [self.project / engine / skill.parent for engine in (".claude", ".agents")]
        for path in (installed, *aliases):
            self.assertFalse(os.path.lexists(path), path)

        planned = self.install("--check").stdout.splitlines()
        for path in (installed, *aliases):
            self.assertIn(f"create\t{path.relative_to(self.project)}", planned)
        self.install()
        self.assertEqual(installed.read_bytes(), (ROOT / skill).read_bytes())
        for alias in aliases:
            self.assertEqual(os.readlink(alias), "../../pdh/skills/pdh-file-issue")
            self.assertEqual((alias / "SKILL.md").resolve(strict=True), installed.resolve(strict=True))
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_installs_and_updates_the_default_report_prompt(self):
        relative = Path("scripts/report-prompt.txt")
        self.install()
        installed = self.project / "pdh" / relative
        self.assertEqual(installed.read_bytes(), (self.release / relative).read_bytes())
        self.commit(self.project, "Install PDH")
        changed = "更新後のデフォルトのプロンプト。\n"
        self.write(self.release / relative, changed)
        self.commit(self.release, "Update the report prompt")
        self.install()
        self.assertEqual(installed.read_text(encoding="utf-8"), changed)
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_update_rewrites_the_former_labels_of_the_records_once(self):
        self.install()
        self.commit(self.project, "install PDH")
        sha = "a" * 40
        records = {
            "tickets/261201-000000-open/progress.md": (f"- AC確認 | 条件 | 画面 | 見えた\n- 初回合意 | {sha} | Q1=1\n",
                                                       f"- ac-check | 条件 | 画面 | 見えた\n- first-agreement | {sha} | Q1=1\n"),
            "tickets/261201-000000-open/checklist.md": ("- [x] 見る。\n  根拠: 見えた。\n", "- [x] 見る。\n  basis: 見えた。\n"),
            "tickets/done/261101-000000-closed/evidence.md": (f"## 反例確認\n- 問題なし | {sha} | 操作 | 観察 | 継続\n",
                                                              f"## counterexample\n- ok | {sha} | 操作 | 観察 | 継続\n"),
            "tickets/done/261101-000000-closed/requests.md": ("## Q1 閉 | human | t | 件名\n    Q1=1\n",
                                                              "## Q1 closed | human | t | 件名\n    Q1=1\n"),
            "tickets/done/261101-000000-closed/scope.md": ("## 独立検収\n- 条件\n", "## independent-acceptance\n- 条件\n"),
            "pdh/checks/product-own.sh": ("#!/usr/bin/env bash\n# 検査: 製品の検査。\n# 理由: 製品の理由。\nexit 0\n",
                                          "#!/usr/bin/env bash\n# check: 製品の検査。\n# why: 製品の理由。\nexit 0\n"),
        }
        for name, (former, _) in records.items():
            self.write(self.project / name, former)
        self.write(self.project / "tickets/261201-000000-open/scope.md", "## 独立検収\n- 条件\n")
        self.commit(self.project, "records of the former release")
        checked = self.install("--check")
        for name in records:
            self.assertIn(f"update\t{name}", checked.stdout)
        self.assertNotIn("261201-000000-open/scope.md", checked.stdout)
        self.assertEqual(checked.stdout, self.install().stdout)
        for name, (_, current) in records.items():
            self.assertEqual((self.project / name).read_text(), current, name)
        self.assertEqual((self.project / "tickets/261201-000000-open/scope.md").read_text(), "## 独立検収\n- 条件\n")
        self.commit(self.project, "relabel")
        self.assertEqual(self.install().stdout, "PDH already up to date\n")

    def assert_install_is_current(self):
        lock = json.loads((self.project / ".pdh-install.lock").read_text())
        self.assertFalse({"CLAUDE.md", "AGENTS.md"} & lock["files"].keys())
        self.commit(self.project, "install")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def prepare_generated_instructions(self):
        generator = self.project / "scripts/gen-agents-md.sh"
        generator.write_text(self.run_git(
            ROOT, "show", "5bd6cf9:claude/templates/gen-agents-md.sh"))
        own = "@product-brief.md\n使い捨てのデータベースで試験する。\n"
        self.write(self.project / "CLAUDE.md", own)
        self.write(self.project / ".codex/config.toml", "")
        self.write(self.project / ".claude/rules/db.md", "テーブルは削除しない。\n")
        subprocess.run(["bash", str(generator)], check=True)
        return generator, own

    def test_install_preserves_the_stage_generator_check_with_product_rules(self):
        """旧い入口が消えたあとも、導入した AGENTS.md が生成元と一致する。"""
        generator, own = self.prepare_generated_instructions()
        self.assert_install_preserves_generated_instructions(generator, own)

    def test_install_keeps_the_branch_rule_once_when_a_stage_rule_already_supplies_it(self):
        generator, own = self.prepare_generated_instructions()
        self.write(self.project / ".claude/rules/branch.md", BRANCH_RULE + "\n")
        subprocess.run(["bash", str(generator)], check=True)
        self.commit(self.project, "generate AGENTS.md with the branch rule")

        self.install()

        self.assertEqual((self.project / "CLAUDE.md").read_text(), own + INSTRUCTIONS)
        agents = (self.project / "AGENTS.md").read_text().splitlines()
        self.assertEqual(agents.count(BRANCH_RULE), 1)
        self.assertEqual(agents.count(READ_BRIEF), 1)
        self.assert_install_is_current()

    def test_install_preserves_the_stage_generator_check_with_a_local_instruction_link(self):
        """CLAUDE.local.md が別名のファイルを指していても、導入後に生成元の検査が通る。"""
        generator, own = self.prepare_generated_instructions()
        own += "@CLAUDE.local.md\n"
        self.write(self.project / "CLAUDE.md", own)
        self.write(self.project / "notes.md", "ローカルの指示。\n")
        (self.project / "CLAUDE.local.md").symlink_to("notes.md")
        subprocess.run(["bash", str(generator)], check=True)
        subprocess.run(["bash", str(generator), "--check"], check=True)
        self.assert_install_preserves_generated_instructions(generator, own)

    def test_install_preserves_the_stage_generator_check_after_a_comment_edit(self):
        """生成器にコメントを足した製品でも、導入後に生成元の検査が通る。"""
        generator, own = self.prepare_generated_instructions()
        generator.write_bytes(generator.read_bytes() + b"# project comment\n")
        subprocess.run(["bash", str(generator), "--check"], check=True)
        self.assert_install_preserves_generated_instructions(generator, own)

    def test_install_preserves_the_stage_generator_check_with_a_custom_header(self):
        """製品の見出しと本文を保ち、導入後も生成元の検査が通る。"""
        generator, own = self.prepare_generated_instructions()
        generator.write_text(generator.read_text().replace("手で直さない。", "製品の生成器。", 1))
        subprocess.run(["bash", str(generator)], check=True)
        subprocess.run(["bash", str(generator), "--check"], check=True)
        self.assert_install_preserves_generated_instructions(generator, own)

    def assert_install_preserves_generated_instructions(self, generator, own):
        agents = self.project / "AGENTS.md"
        before = agents.read_bytes()
        self.commit(self.project, "generate project instructions")

        self.install()
        self.assert_install_is_current()

        checked = subprocess.run(["bash", str(generator), "--check"], capture_output=True, text=True)
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        line = INSTRUCTIONS.encode()
        for instruction in line.splitlines(keepends=True):
            self.assertEqual(agents.read_bytes().splitlines(keepends=True).count(instruction), 1)
        self.assertEqual(agents.read_bytes().replace(line, b""), before)
        self.assertEqual((self.project / "CLAUDE.md").read_bytes(), own.encode() + line)

    def test_install_keeps_custom_or_out_of_sync_generated_instructions(self):
        """制約: 生成器の出力を再現できないときは、案内を追記して note を出す。"""
        generator, _ = self.prepare_generated_instructions()
        agents = self.project / "AGENTS.md"
        claude = self.project / "CLAUDE.md"
        self.commit(self.project, "generate project instructions")
        initial = self.run_git(self.project, "rev-parse", "HEAD").strip()
        line = INSTRUCTIONS.encode()
        hand_edit = "製品の追記。\n".encode()
        for change, expect_note in (
            ("manual edit", False),
            ("manual edit without rules", False),
            ("stale after editing CLAUDE.md", False),
            ("brief instruction only in AGENTS.md", False),
            ("manual edit with a generator comment", True),
            ("import outside the project", True),
            ("different generated output", True),
        ):
            with self.subTest(change=change):
                self.run_git(self.project, "reset", "--hard", initial)
                if change == "manual edit":
                    agents.write_bytes(agents.read_bytes() + hand_edit)
                elif change == "manual edit without rules":
                    (self.project / ".claude/rules/db.md").unlink()
                    subprocess.run(["bash", str(generator)], check=True)
                    agents.write_bytes(agents.read_bytes() + hand_edit)
                elif change == "stale after editing CLAUDE.md":
                    claude.write_bytes(claude.read_bytes() + hand_edit)
                elif change == "brief instruction only in AGENTS.md":
                    agents.write_bytes(agents.read_bytes() + (READ_BRIEF + "\n").encode())
                elif change == "manual edit with a generator comment":
                    generator.write_bytes(generator.read_bytes() + b"# project comment\n")
                    agents.write_bytes(agents.read_bytes() + hand_edit)
                elif change == "import outside the project":
                    self.write(self.work / "outside.md", "Shared instruction.\n")
                    claude.write_bytes(claude.read_bytes() + b"@../outside.md\n")
                    subprocess.run(["bash", str(generator)], check=True)
                elif change == "different generated output":
                    script = generator.read_text().replace(
                        '+ expand(root / "CLAUDE.md")',
                        '+ expand(root / "CLAUDE.md") + "製品の生成器が足す本文。\\n"', 1)
                    generator.write_text(script)
                    subprocess.run(["bash", str(generator)], check=True)
                before_agents = agents.read_bytes()
                before_claude = claude.read_bytes()
                self.commit(self.project, change)

                result = self.install()

                expected_agents = before_agents
                if change == "brief instruction only in AGENTS.md":
                    expected_agents += (BRANCH_RULE + "\n").encode()
                else:
                    expected_agents += line
                self.assertEqual(agents.read_bytes(), expected_agents)
                self.assertEqual(claude.read_bytes(), before_claude + line)
                self.assert_install_is_current()
                notes = [row for row in result.stdout.splitlines()
                         if row.startswith("note\t") and row != NOTE_CODEX_HOOK]
                self.assertEqual(len(notes), int(expect_note), result.stdout)
                if expect_note:
                    self.assertTrue(notes[0].startswith("note\tAGENTS.md: PDH could not reproduce"))
                    self.assertIn("appended the instructions to both CLAUDE.md and AGENTS.md", notes[0])
                    self.assertIn("bash scripts/gen-agents-md.sh", notes[0])
                    self.assertIn("will remove lines that exist only in AGENTS.md", notes[0])
                    self.assertIn("git diff AGENTS.md before committing", notes[0])

    def test_install_keeps_the_stage_generator_check_when_removing_an_old_import(self):
        """旧い入口を消すときは、生成器が書き換えられていれば導入を止める。"""
        generator, own = self.prepare_generated_instructions()
        generator.write_bytes(generator.read_bytes() + b"# project comment\n")
        self.write(self.project / "PDH-AGENTS.md", "以前の案内。\n")
        claude = self.project / "CLAUDE.md"
        claude.write_text(own + "@PDH-AGENTS.md\n")
        subprocess.run(["bash", str(generator)], check=True)
        self.commit(self.project, "generate project instructions with the old import")

        result = self.install(expect=1)

        self.assertIn("custom AGENTS generator", result.stderr)
        self.assertEqual(self.run_git(self.project, "status", "--porcelain"), "")

    def test_install_removes_the_stage_instructions_from_edited_agents(self):
        generator, own = self.prepare_generated_instructions()
        claude = self.project / "CLAUDE.md"
        agents = self.project / "AGENTS.md"
        stage = self.project / "PDH-AGENTS.md"
        instructions = self.run_git(ROOT, "show", "5bd6cf9:docs/PDH-AGENTS.md").encode()
        entry = b"@PDH-AGENTS.md\n"
        brief = INSTRUCTIONS.encode()
        addition = "Codex だけが読む指示。\n".encode()
        self.commit(self.project, "prepare stage generator")
        initial = self.run_git(self.project, "rev-parse", "HEAD").strip()

        for change in ("appended line", "without rules", "edited line", "stale CLAUDE.md",
                       "no final newline in PDH-AGENTS.md", "import removed"):
            with self.subTest(change=change):
                self.run_git(self.project, "reset", "--hard", initial)
                if change == "without rules":
                    (self.project / ".claude/rules/db.md").unlink()
                stage.write_bytes(instructions.rstrip(b"\n") if change == "no final newline in PDH-AGENTS.md"
                                  else instructions)
                claude.write_bytes(own.encode() + entry)
                subprocess.run(["bash", str(generator)], check=True)
                self.commit(self.project, "generate AGENTS.md with stage instructions")

                expected_claude = own.encode() + brief
                if change in ("appended line", "without rules"):
                    generated = self.run_git(self.project, "rev-parse", "HEAD").strip()
                    self.install()
                    self.assertEqual(claude.read_bytes(), expected_claude)
                    expected_claude = claude.read_bytes()
                    self.commit(self.project, "install with unedited AGENTS.md")
                    self.run_git(self.project, "reset", "--hard", generated)
                if change == "edited line":
                    agents.write_bytes(agents.read_bytes().replace(own.splitlines()[1].encode(),
                                                                   addition.rstrip(b"\n"), 1))
                elif change == "stale CLAUDE.md":
                    claude.write_bytes(claude.read_bytes() + addition)
                    expected_claude = own.encode() + addition + brief
                else:
                    agents.write_bytes(agents.read_bytes() + addition)
                if change == "import removed":
                    claude.write_bytes(own.encode())

                # The generator adds a newline to an import even if the source lacks it.
                before_agents = agents.read_bytes()
                self.assertEqual(before_agents.count(instructions), 1)
                expected_agents = before_agents.replace(instructions, b"", 1) + brief
                self.commit(self.project, change)

                result = self.install()

                self.assertEqual(agents.read_bytes(), expected_agents)
                self.assertEqual(claude.read_bytes(), expected_claude)
                self.assertFalse(stage.exists())
                self.assertNotIn("note\tAGENTS.md:", result.stdout)
                self.assert_install_is_current()

    def test_install_keeps_edited_agents_without_a_note_when_the_removed_import_is_unreadable(self):
        generator, own = self.prepare_generated_instructions()
        claude = self.project / "CLAUDE.md"
        agents = self.project / "AGENTS.md"
        stage = self.project / "PDH-AGENTS.md"
        self.write(stage, self.run_git(ROOT, "show", "5bd6cf9:docs/PDH-AGENTS.md"))
        claude.write_text(own + "@PDH-AGENTS.md\n")
        subprocess.run(["bash", str(generator)], check=True)

        claude.write_text(own)
        before_agents = agents.read_bytes() + "Codex だけが読む指示。\n".encode()
        agents.write_bytes(before_agents)
        stage.write_bytes(b"\xff\n")
        self.commit(self.project, "remove the old import and edit generated instructions")

        result = self.install()

        brief = INSTRUCTIONS.encode()
        self.assertEqual(agents.read_bytes(), before_agents + brief)
        self.assertEqual(claude.read_bytes(), own.encode() + brief)
        self.assertNotIn("note\tAGENTS.md:", result.stdout)

    def test_install_explains_how_to_restore_edits_when_agents_must_be_regenerated(self):
        generator, own = self.prepare_generated_instructions()
        claude = self.project / "CLAUDE.md"
        agents = self.project / "AGENTS.md"
        addition = "Codex だけが読む指示。\n".encode()
        self.commit(self.project, "prepare stage generator")
        initial = self.run_git(self.project, "rev-parse", "HEAD").strip()

        for entry, edit in (("PDH-AGENTS.md", "annotated heading"),
                            ("pdh-flow.md", "appended line only"),
                            ("PDH-AGENTS.md", "demoted heading")):
            with self.subTest(entry=entry, edit=edit):
                self.run_git(self.project, "reset", "--hard", initial)
                if entry == "pdh-flow.md":
                    self.install_former(revision=ENTRY_RELEASE)
                else:
                    instructions = self.run_git(ROOT, "show", "5bd6cf9:docs/PDH-AGENTS.md")
                    self.write(self.project / entry, instructions)
                    claude.write_text(own + f"@{entry}\n")
                    subprocess.run(["bash", str(generator)], check=True)
                subprocess.run(["bash", str(generator), "--check"], check=True)
                self.assertIn(f"@{entry}", claude.read_text().splitlines())
                before = agents.read_bytes()
                if entry == "PDH-AGENTS.md":
                    heading = instructions.splitlines()[0].encode()
                    self.assertIn(heading, before)
                    edited_heading = b"#" + heading if edit == "demoted heading" else heading + "（製品の注）".encode()
                    before = before.replace(heading, edited_heading, 1)
                agents.write_bytes(before + addition)
                self.commit(self.project, "edit generated AGENTS.md")

                result = self.install(expect=1)

                self.assertEqual(self.run_git(self.project, "status", "--porcelain"), "")
                message, = result.stderr.splitlines()
                self.assertTrue(message.startswith("PDH installation stopped: AGENTS.md differs from its inputs"))
                self.assertIn("Run bash scripts/gen-agents-md.sh to regenerate it", message)
                self.assertIn("will remove lines that exist only in AGENTS.md", message)
                self.assertIn("git diff AGENTS.md to review the removed lines, then commit", message)
                self.assertIn("After installing PDH, restore the lines you want to keep in AGENTS.md", message)

                subprocess.run(["bash", str(generator)], check=True)
                diff = self.run_git(self.project, "diff", "--", "AGENTS.md")
                self.assertIn("-" + addition.decode().rstrip("\n"), diff.splitlines())
                self.commit(self.project, "regenerate AGENTS.md")
                self.install()
                self.assertFalse((self.project / entry).exists())
                before_restore = agents.read_bytes()
                self.assertNotIn(addition, before_restore)
                agents.write_bytes(before_restore + addition)
                self.assert_install_is_current()

    def test_install_adds_the_line_to_an_ignored_instruction_link_target(self):
        """Git が無視するリンク先に追記しても、製品の行とリンクは残る。"""
        with (self.project / ".gitignore").open("a") as ignored:
            ignored.write("/local.md\n")
        own = "使い捨てのデータベースで試験する。\r\n\r\n改行なし".encode()
        local = self.project / "local.md"
        local.write_bytes(own)
        link = self.project / "AGENTS.md"
        link.symlink_to("local.md")
        self.commit(self.project, "link to ignored instructions")
        self.run_git(self.project, "check-ignore", "-q", "--", "local.md")

        self.install()

        self.assertEqual(link.readlink(), Path("local.md"))
        self.assertEqual(local.read_bytes(), own + ("\r\n" + INSTRUCTIONS.replace("\n", "\r\n")).encode())
        self.assert_install_is_current()
        self.run_git(self.project, "check-ignore", "-q", "--", "local.md")

    def test_fresh_install_adds_missing_lines_and_keeps_the_projects_instructions(self):
        """製品の行とリンクを保ち、案内が各ファイルで1回だけ読めることを確かめる。"""
        claude = self.project / "CLAUDE.md"
        agents = self.project / "AGENTS.md"
        line = READ_BRIEF.encode()
        initial = self.run_git(self.project, "rev-parse", "HEAD").strip()
        for link, already in ((None, False), (None, True), (claude, False), (agents, False)):
            with self.subTest(link=link, already=already):
                self.run_git(self.project, "reset", "--hard", initial)
                own = {claude: "製品の手順\n\n改行なし".encode(), agents: "試験の手順\r\n\r\n".encode()}
                if already:
                    own[agents] += line + b"\r\n"
                for path in own:
                    path.unlink(missing_ok=True)
                if link:
                    del own[link]
                    link.symlink_to(next(iter(own)).name)
                for path, data in own.items():
                    path.write_bytes(data)
                self.commit(self.project, "product instructions")
                self.install()
                for path, data in own.items():
                    ending = b"\r\n" if path == agents else b"\n"
                    separator = b"" if data.endswith(b"\n") else ending
                    missing = [entry for entry in INSTRUCTIONS.encode().splitlines() if entry not in data.splitlines()]
                    expected = data + separator + ending.join(missing) + ending
                    self.assertEqual(path.read_bytes(), expected)
                if link:
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(link.readlink(), Path(next(iter(own)).name))
                for path in (claude, agents):
                    for instruction in INSTRUCTIONS.encode().splitlines():
                        self.assertEqual(path.read_bytes().splitlines().count(instruction), 1)
                self.assertFalse((self.project / "pdh-flow.md").exists())
                self.assertFalse((self.project / "pdh/integration/pdh-flow.md").exists())
                self.assertNotIn("pdh-flow.md", (self.project / ".pdh-install.lock").read_text())
                self.assertIn(STATUS_AFTER_START + "\n", (self.project / ".ticket-config.yaml").read_text())
                self.assert_install_is_current()

    def test_fresh_install_adds_one_line_to_the_target_shared_by_instruction_links(self):
        own = "製品の手順\r\n\r\n試験の手順".encode()
        destination = self.project / "docs/agents.md"
        destination.parent.mkdir()
        destination.write_bytes(own)
        links = {"AGENTS.md": Path("docs/agents.md"), "CLAUDE.md": Path("docs/claude.md"),
                 "docs/claude.md": Path("agents.md")}
        for name, link in links.items():
            (self.project / name).symlink_to(link)
        self.commit(self.project, "link to project instructions")

        self.install()

        self.assertEqual(destination.read_bytes(), own + ("\r\n" + INSTRUCTIONS.replace("\n", "\r\n")).encode())
        for name, link in links.items():
            self.assertEqual((self.project / name).readlink(), link)
        self.assert_install_is_current()

    def test_fresh_install_creates_the_missing_target_of_an_instruction_link(self):
        link = self.project / "AGENTS.md"
        destination = Path("docs/agents.md")
        link.symlink_to(destination)
        self.commit(self.project, "link to future instructions")

        self.install()

        self.assertEqual(link.readlink(), destination)
        self.assertEqual((self.project / destination).read_bytes(), INSTRUCTIONS.encode())
        self.assert_install_is_current()

    def test_fresh_install_stops_before_writing_if_an_instruction_link_target_is_unusable(self):
        link = self.project / "AGENTS.md"
        outside = self.work / "agents.md"
        outside.write_text("別の製品の手順\n")
        directory = self.project / "docs"
        directory.mkdir()
        for destination, reason in ((outside, "target is outside the project"),
                                    (directory, "target is not a regular file")):
            with self.subTest(destination=destination):
                link.unlink(missing_ok=True)
                link.symlink_to(destination)
                self.commit(self.project, "link to an unusable target")
                before = sorted(path.name for path in self.project.iterdir())

                result = self.install(expect=1)

                self.assertIn("PDH installation stopped: AGENTS.md", result.stderr)
                self.assertIn(str(destination.resolve()), result.stderr)
                self.assertIn(reason, result.stderr)
                self.assertIn(READ_BRIEF, result.stderr)
                self.assertIn("point the link inside the project", result.stderr)
                self.assertEqual(sorted(path.name for path in self.project.iterdir()), before)
                self.assertEqual(self.run_git(self.project, "status", "--porcelain"), "")
                self.assertEqual(link.readlink(), destination)
                self.assertEqual(outside.read_text(), "別の製品の手順\n")

    def test_external_instruction_with_only_the_brief_line_gets_a_note(self):
        outside = self.work / "agents.md"
        original = "別の製品の手順\n" + READ_BRIEF + "\n"
        outside.write_text(original)
        link = self.project / "AGENTS.md"
        link.symlink_to(outside)
        self.commit(self.project, "link to external instructions")

        result = self.install()
        note = f"note\tAGENTS.md -> {outside.resolve()}: target is outside the project. Add this line to the target: {BRANCH_RULE}"
        self.assertIn(note, result.stdout.splitlines())
        self.assertEqual(link.readlink(), outside)
        self.assertEqual(outside.read_text(), original)
        self.assertEqual(self.install("--check").stdout.splitlines(), ["PDH already up to date", note])
        outside.write_text(original + BRANCH_RULE + "\n")
        self.assert_install_is_current()

    def test_fresh_install_checks_uncommitted_and_shared_instruction_link_targets(self):
        own = self.project / "docs/agents.md"
        self.write(own, "製品の手順\n")
        link = self.project / "AGENTS.md"
        link.symlink_to("docs/agents.md")
        self.commit(self.project, "link to project instructions")
        updated = "作業中の手順\n"
        own.write_text(updated)
        result = self.install(expect=1)
        self.assertIn("docs/agents.md: commit existing changes before installing", result.stderr)
        self.assertEqual(own.read_text(), updated)
        self.assertFalse((self.project / "pdh").exists())

        link.unlink()
        link.symlink_to("pdh/README.md")
        self.commit(self.project, "link to a shared path")
        result = self.install(expect=1)
        self.assertIn("pdh/README.md: migration overlaps with a shared file", result.stderr)
        self.assertFalse((self.project / "pdh").exists())

        link.unlink()
        self.commit(self.project, "remove the link")
        self.install()
        ticket = self.project / "ticket.sh"
        original = ticket.read_bytes()
        link.unlink()
        link.symlink_to("ticket.sh")
        self.commit(self.project, "link to the installed ticket script")
        result = self.install(expect=1)
        self.assertIn("ticket.sh: migration overlaps with a shared file", result.stderr)
        self.assertEqual(ticket.read_bytes(), original)

    def test_update_from_the_release_without_instructions(self):
        own = {"CLAUDE.md": "製品の手順\n", "AGENTS.md": "試験の手順\n"}
        for name, text in own.items():
            self.write(self.project / name, text)
        self.commit(self.project, "product instructions")
        self.install_former(revision="19cce4c")
        claude = json.loads((self.project / ".claude/settings.json").read_text())
        self.assertNotIn("SessionStart", claude["hooks"])
        for name, text in own.items():
            self.assertEqual((self.project / name).read_text(), text)
        self.install()
        self.assert_installed_compact_hook()
        for name, text in own.items():
            self.assertEqual((self.project / name).read_text(), text + INSTRUCTIONS)
        self.assert_install_is_current()

    def test_update_takes_the_former_entry_out_and_keeps_the_projects_text(self):
        own = {"CLAUDE.md": "Use our disposable test database.\n", "AGENTS.md": "Use our test server.\n"}
        for name, text in own.items():
            self.write(self.project / name, text)
        self.commit(self.project, "product instructions")
        self.install_former(revision=ENTRY_RELEASE)
        self.assertEqual((self.project / "CLAUDE.md").read_text(), "@pdh-flow.md\n\n" + own["CLAUDE.md"])
        self.assertTrue((self.project / "AGENTS.md").read_text().startswith("<!-- pdh-workflow -->\n"))
        updated = self.install().stdout
        for name, text in own.items():
            self.assertIn(f"update\t{name}\n", updated)
            self.assertEqual((self.project / name).read_text(), text + INSTRUCTIONS)
        self.assertIn("delete\tpdh-flow.md\n", updated)
        self.assertFalse((self.project / "pdh-flow.md").exists())
        self.assertEqual([line for line in updated.splitlines() if line.startswith("note\t")],
                         [SUITE_TREE_CHECK_NOTE, NOTE_CODEX_HOOK])
        self.assert_install_is_current()

    def test_update_keeps_instructions_that_held_only_the_former_entry(self):
        self.install_former(revision=ENTRY_RELEASE)
        self.assertEqual((self.project / "CLAUDE.md").read_text(), "@pdh-flow.md\n\n")
        updated = self.install().stdout
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.assertIn(f"update\t{name}\n", updated)
            self.assertEqual((self.project / name).read_text(), INSTRUCTIONS)
        self.assertIn("delete\tpdh-flow.md\n", updated)
        self.assertFalse((self.project / "pdh-flow.md").exists())
        self.assert_install_is_current()

    def test_update_keeps_a_former_entry_the_project_rewrote(self):
        self.write(self.project / "AGENTS.md", "Use our test server.\n")
        self.commit(self.project, "product instructions")
        self.install_former(revision=ENTRY_RELEASE)
        entry = (self.project / "pdh-flow.md").read_text().replace("# 新しいチケットを開くとき", "# Our own heading")
        self.write(self.project / "pdh-flow.md", entry)
        agents = (self.project / "AGENTS.md").read_text().replace("# 新しいチケットを開くとき", "# Our own heading")
        self.write(self.project / "AGENTS.md", agents)
        self.commit(self.project, "rewrite the entry")
        updated = self.install().stdout
        self.assertIn("retain\tpdh-flow.md\n", updated)
        note = ("note\tAGENTS.md: the block between the pdh-workflow markers differs from every "
                "released text and stays; PDH no longer reads it\n")
        self.assertIn(note, updated)
        self.assertEqual((self.project / "pdh-flow.md").read_text(), entry)
        self.assertEqual((self.project / "AGENTS.md").read_text(), agents + INSTRUCTIONS)
        # The import stays with the file it reads.
        self.assertEqual((self.project / "CLAUDE.md").read_text(), "@pdh-flow.md\n\n" + INSTRUCTIONS)
        self.assertEqual(self.install().stdout, "PDH already up to date\n" + note)

    def test_start_before_the_agreement_says_that_the_person_has_not_answered(self):
        self.install()
        self.commit(self.project, "install")
        name = "261201-093000-issue-7"
        self.assertEqual(self.ticket("new", "issue-7", "--created-at", "261201-093000").returncode, 0)
        ticket = self.project / "tickets" / name
        criterion = "利用者が一覧で結果を見られる"
        self.write(ticket / "scope.md", f"- {criterion}\n")
        self.write(ticket / "progress.md", f"- ac-check | {criterion} | 一覧の画面 | 表示できる\n"
                                           "- alternatives | 表示の条件 | 同じ原因の記録なし | 今の AC、作らない案\n"
                                           "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
        self.commit(self.project, "propose the scope")
        started = self.ticket("start", name)
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        self.assertIn(f"pdh-status: ticket={name} step=PDH-agree-scope waiting=human next=ask-human\n", started.stdout)
        self.assertIn("初回合意の記録が無い", started.stdout)
        self.assertLess(started.stdout.index("pdh-status:"), started.stdout.index("Active ticket paths:"))
        # The status ends with 10 here. That is not shown as a failed start.
        self.assertNotIn("post_start_command failed", started.stderr)

    def test_post_start_command_of_the_project_is_never_rewritten(self):
        for own, note in (('post_start_command: "npm ci"', NOTE_AFTER_START), ('post_start_command: ""', "")):
            with self.subTest(own=own):
                self.write(self.project / ".ticket-config.yaml", f'default_branch: "trunk"\n{own}\n')
                self.commit(self.project, "product preparation")
                result = self.install()
                notes = [line for line in result.stdout.splitlines()
                         if line.startswith("note\t.ticket-config.yaml keeps the project's post_start_command;")]
                self.assertEqual(notes, [note.rstrip("\n")] if note else [], result.stdout)
                configuration = (self.project / ".ticket-config.yaml").read_text()
                self.assertIn(own + "\n", configuration)
                self.assertNotIn("pdh.py status", configuration)
                self.commit(self.project, "install")
                self.assertEqual(self.install().stdout, "PDH already up to date\n" + note)

    def test_stop_hook_joins_committed_engine_settings_and_waits_for_uncommitted_ones(self):
        own = {"hooks": [{"type": "command", "command": "bash scripts/notify.sh"}]}
        settings = self.project / ".claude/settings.json"
        self.write(settings, json.dumps({"model": "sonnet", "hooks": {"Stop": [own]}}, indent=2) + "\n")
        before = settings.read_text()
        self.assertIn(".claude/settings.json: commit existing changes", self.install(expect=1).stderr)
        self.assertEqual(settings.read_text(), before)
        self.assertFalse((self.project / ".codex/hooks.json").exists())
        self.commit(self.project, "product hook")
        self.assertIn("update\t.claude/settings.json", self.install().stdout)
        updated = json.loads(settings.read_text())
        self.assertEqual(updated["model"], "sonnet")
        self.assertEqual(updated["hooks"]["Stop"][0], own)
        self.assertEqual(len(updated["hooks"]["Stop"]), 2)
        self.commit(self.project, "install")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        # The registered command runs the installed hook from anywhere in the product.
        command = updated["hooks"]["Stop"][1]["hooks"][0]["command"]
        self.write(self.project / "pdh/scripts/pdh.py",
                   "print('pdh-status: ticket=t step=PDH-implement waiting=agent')\n")
        result = subprocess.run(command, shell=True, cwd=self.project / "tickets", capture_output=True, text=True,
                                input='{"stop_hook_active": false}', env={**os.environ, "TMPDIR": str(self.work)})
        self.assertEqual(json.loads(result.stdout)["decision"], "block", result.stderr)

    def test_installer_leaves_codex_config_to_the_user(self):
        """制約: docs/known-limits.md の「インストーラーは Codex の信頼を書かない」の行。"""
        fake = self.work / "codex-bin" / "codex"
        calls = self.work / "codex.log"
        self.write(fake, f"#!{sys.executable}\n" + r"""
import json
import os
from pathlib import Path
import sys

with open(os.environ["CODEX_CALLS"], "a") as log:
    print(json.dumps(sys.argv[1:]), file=log)
with (Path(os.environ["CODEX_HOME"]) / "config.toml").open("a") as config:
    config.write("# Codex was started\n")
""", 0o755)
        path = f"{fake.parent}{os.pathsep}{self.path_without_codex()}"
        initial = self.run_git(self.project, "rev-parse", "HEAD").strip()

        for original in (None, b'model = "fixture"\r\n'):
            with self.subTest(config_exists=original is not None):
                codex_home = self.work / ("populated" if original is not None else "empty")
                codex_home.mkdir()
                config = codex_home / "config.toml"
                if original is not None:
                    config.write_bytes(original)
                calls.unlink(missing_ok=True)
                env = {"PATH": path, "CODEX_HOME": str(codex_home), "CODEX_CALLS": str(calls)}

                for phase, action in (("install", "create"), ("update", "update")):
                    if phase == "update":
                        self.commit(self.project, "install PDH")
                        self.write(self.release / "README.md", f"# Update for {codex_home.name} config\n")
                        self.commit(self.release, "update PDH")
                    for flags in (("--check",), ()):
                        with self.subTest(phase=phase, flags=flags):
                            result = self.install(*flags, env=env)
                            self.assertIn(f"{action}\tpdh/README.md", result.stdout.splitlines())
                            self.assertEqual(
                                (calls.read_text() if calls.exists() else None,
                                 config.read_bytes() if config.exists() else None,
                                 [line for line in result.stdout.splitlines() if line.startswith("codex\t")]),
                                (None, original, []),
                            )
                self.commit(self.project, "apply the PDH update")
                self.run_git(self.project, "reset", "--hard", initial)

    def test_installer_notifies_codex_users_when_hooks_json_changes(self):
        hooks = ".codex/hooks.json"

        def check_plan(action=None, other_change=None):
            for flags in (("--check",), ()):
                with self.subTest(action=action, other_change=other_change, flags=flags):
                    lines = self.install(*flags).stdout.splitlines()
                    hook_changes = [line for line in lines if line in (f"create\t{hooks}", f"update\t{hooks}")]
                    self.assertEqual(hook_changes, [f"{action}\t{hooks}"] if action else [], lines)
                    notes = [line for line in lines if line.startswith(f"note\t{hooks}:")]
                    self.assertEqual(notes, [NOTE_CODEX_HOOK] if action else [], lines)
                    if other_change:
                        self.assertIn(other_change, lines)

        check_plan("create")
        self.commit(self.project, "install PDH")
        check_plan()

        self.write(self.release / "README.md", "# Update without hook changes\n")
        self.commit(self.release, "update the PDH readme")
        check_plan(other_change="update\tpdh/README.md")
        self.commit(self.project, "apply the readme update")

        hook_file = self.project / hooks
        settings = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "bash scripts/notify.sh"}]}]}}
        self.write(hook_file, json.dumps(settings, indent=2) + "\n")
        self.commit(self.project, "keep only the project's Stop hook")
        check_plan("update")

        settings = json.loads(hook_file.read_text())
        settings["hooks"]["SessionStart"] = [
            {"hooks": [{"type": "command", "command": "bash scripts/pdh-session-hook.sh"}]},
        ]
        self.write(hook_file, json.dumps(settings, indent=2) + "\n")
        self.commit(self.project, "add the stage SessionStart hook")
        check_plan("update")

    def test_installer_writes_the_codex_hook_note_in_utf8(self):
        for flags in (("--check",), ()):
            with self.subTest(flags=flags):
                result = self.install(*flags, env={"PYTHONIOENCODING": "latin-1"}, encoding="utf-8")
                lines = result.stdout.splitlines()
                self.assertIn("create\t.codex/hooks.json", lines)
                notes = [line for line in lines if line.startswith("note\t.codex/hooks.json:")]
                self.assertEqual(notes, [NOTE_CODEX_HOOK])

    def test_worker_configuration_survives_install_and_update(self):
        config = '{"workers": {"implement": {"engine": "pm", "effort": "high"}}}\n'
        self.write(self.project / ".pdh-config.json", config)
        self.commit(self.project, "worker configuration")
        self.assertNotIn(".pdh-config.json", self.install().stdout)
        self.commit(self.project, "install")
        new = self.release / "scripts/pdh_worker.py"
        new.write_text(new.read_text() + "\n# A second release.\n")
        self.commit(self.release, "update the distribution")
        updated = self.install().stdout
        self.assertIn("update\tpdh/scripts/pdh_worker.py\n", updated)
        self.assertNotIn(".pdh-config.json", updated)
        self.assertEqual((self.project / ".pdh-config.json").read_text(), config)
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        decided = subprocess.run(
            [sys.executable, "pdh/scripts/pdh.py", "worker", "start", "implement", "product-brief.md",
             "--dry-run", "--pm-engine", "codex"], cwd=self.project, capture_output=True, text=True)
        self.assertIn("DRY-RUN role=implement engine=codex model=default effort=high", decided.stdout, decided.stderr)

    def test_fresh_project_can_use_its_unborn_branch(self):
        self.project = self.work / "unborn"
        self.init_repo(self.project)
        self.install()
        self.assertIn('default_branch: "trunk"', (self.project / ".ticket-config.yaml").read_text())
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_versions_update_only_owned_bytes(self):
        self.install()
        self.commit(self.project, "install")
        new = self.release / "skills/pdh/SKILL.md"
        new.write_text(new.read_text() + "\nA second release.\n")
        config = self.release / "integration/.ticket-config.yaml"
        config.write_text(config.read_text().replace("## 利用場面の試験計画", "## 利用場面の試験計画\n      New shared template line"))
        self.commit(self.release, "update the distribution")
        checked = self.install("--check").stdout
        self.assertIn("update\tpdh/skills/pdh/SKILL.md", checked)
        self.assertIn("update\t.ticket-config.yaml", checked)
        self.install()
        self.assertIn("New shared template line", (self.project / ".ticket-config.yaml").read_text())
        self.assertTrue((self.project / ".agents/skills/pdh/SKILL.md").read_text().endswith("A second release.\n"))
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        installed = self.project / ".claude/skills/pdh/SKILL.md"
        local = installed.read_text() + "Project edit.\n"
        installed.write_text(local)
        self.assertIn("existing contents differ", self.install(expect=1).stderr)
        self.assertEqual(installed.read_text(), local)

    def test_refuses_unknown_pre_close_and_symlink_before_writing(self):
        path = self.project / ".ticket-config.yaml"
        self.write(path, 'pre_close_command: "custom command"\n')
        self.commit(self.project, "custom gate")
        self.assertIn("cannot classify", self.install("--check", expect=1).stderr)
        self.assertFalse((self.project / "ticket.sh").exists())
        self.assertEqual(path.read_text(), 'pre_close_command: "custom command"\n')

        path.unlink()
        self.commit(self.project, "remove custom gate")
        outside = self.work / "outside"
        outside.mkdir()
        (self.project / ".agents").symlink_to(outside)
        self.install(expect=1)
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.project / ".ticket-config.yaml").exists())

    def test_fresh_install_ignores_finished_ticket_tmp(self):
        self.install()
        for path in ("tickets/example/tmp/output.txt", "tickets/done/example/tmp/output.txt"):
            with self.subTest(path=path):
                self.assertEqual(self.run_git(self.project, "check-ignore", "--no-index", "--", path).strip(),
                                 path)

    def test_install_ignores_ticket_tmp_when_product_ignores_extensionless_files(self):
        self.write(self.project / ".gitignore", "*\n!*/\n!*.*\n")
        self.commit(self.project, "ignore extensionless files")

        self.install()

        for path in ("tickets/x/tmp/result.md", "tickets/done/x/tmp/result.md"):
            with self.subTest(path=path):
                self.assertEqual(self.run_git(self.project, "check-ignore", "--no-index", "--", path).strip(),
                                 path)

    def test_update_adds_only_the_finished_ticket_tmp_rule(self):
        ignore = self.project / ".gitignore"
        previous = ("local-generated.txt\n\n# PDH-generated paths\n"
                    "/current-ticket\n/current-ticket.md\n/current-note.md\n/tickets/*/tmp/\n")
        self.write(ignore, previous)
        self.commit(self.project, "keep the previous installer's ignore rules")

        self.install()

        updated = ignore.read_bytes()
        previous_bytes = previous.encode()
        self.assertTrue(updated.startswith(previous_bytes))
        added = updated[len(previous_bytes):].splitlines()
        self.assertEqual([line for line in added if line and not line.startswith(b"#")],
                         [b"/tickets/done/*/tmp/"])
        self.assert_install_is_current()

    def test_only_known_untracked_worktree_local_files_are_ignored(self):
        config = """default_branch: trunk
worktree_copy_files:
  - .env
  - "CLAUDE.local.md"
  - product-local.txt
"""
        self.write(self.project / ".ticket-config.yaml", config)
        self.write(self.project / "CLAUDE.local.md", "tracked project data\n")
        self.commit(self.project, "track one of the configured names")
        self.write(self.project / ".env", "untracked private fixture\n")
        self.install()
        ignored = (self.project / ".gitignore").read_text().splitlines()
        self.assertIn("/.env", ignored)
        self.assertNotIn("/CLAUDE.local.md", ignored)
        self.assertNotIn("/product-local.txt", ignored)
        self.assertEqual((self.project / ".env").read_text(), "untracked private fixture\n")

    def test_stage_upgrade_keeps_records_without_installing_the_stage_workflow(self):
        name = self.legacy()
        old_ticket = self.project / "tickets" / name / "ticket.md"
        before = old_ticket.read_bytes()
        self.install()
        self.assertEqual(before, old_ticket.read_bytes())
        self.assertFalse((self.project / ".pdh-legacy").exists())
        # The stage checker and its inventory leave with the stage workflow.
        self.assertFalse((self.project / "scripts/check-pdh-ticket.sh").exists())
        self.assertFalse((self.project / ".pdh-lock").exists())
        self.assertIn("pdh-ticket-ready.sh", (self.project / ".ticket-config.yaml").read_text())
        # The project's own preparation stays as written, and the installer says how to add the status.
        self.assertIn('post_start_command: "printf preparing"', (self.project / ".ticket-config.yaml").read_text())
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n" + NOTE_AFTER_START)

    def test_migration_with_product_workflow_keeps_records_and_one_configuration(self):
        name = self.legacy(with_workflow=True)
        workflow = self.project / ".github/workflows/product-checks.yml"
        before = workflow.read_bytes()
        self.install()
        self.assertEqual(workflow.read_bytes(), before)
        configuration = (self.project / ".ticket-config.yaml").read_text()
        self.assertIn('post_start_command: "printf preparing"', configuration)
        self.assertIn('repository: "product-remote"', configuration)
        self.assertIn('pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"', configuration)
        self.assertTrue((self.project / "tickets" / name / "ticket.md").is_file())
        # ticket.sh reads a single configuration after the migration.
        self.assertFalse((self.project / ".pdh-legacy").exists())
        self.commit(self.project, "migrate")
        new = self.ticket("new", "issue-12", "--created-at", "261126-093000", "--branch", "agent/issue-12",
                          extra={"GITHUB_ACTIONS": "true", "ISSUE_NUMBER": "12"})
        self.assertEqual(new.returncode, 0, new.stdout + new.stderr)
        ticket = self.project / "tickets/261126-093000-issue-12"
        self.assertNotIn("pdh_workflow", (ticket / "ticket.md").read_text())
        self.assertTrue((ticket / "scope.md").is_file())

    def test_stage_distribution_is_deleted_and_project_files_stay(self):
        stage = "stage skill\n"
        self.write(self.project / ".claude/skills/pdh-pm/SKILL.md", stage)
        self.write(self.project / ".claude/skills/pdh-pm/_records.md", "edited in this product\n")
        self.write(self.project / ".claude/skills/pdh-decision-board/kit/board.css", "body {}\n")
        self.write(self.project / ".claude/skills/deploy/SKILL.md", "product skill\n")
        self.write(self.project / ".claude/skills/pdhx/SKILL.md", "product skill\n")
        (self.project / ".agents/skills").mkdir(parents=True)
        os.symlink("../../.claude/skills/pdh-pm", self.project / ".agents/skills/pdh-pm")
        os.symlink("../../.claude/skills/deploy", self.project / ".agents/skills/deploy")
        self.write(self.project / ".pdh-lock", (
            f"# upstream: masuidrive/pdh@{self.old_revision}\n"
            f".claude/skills/pdh-pm/SKILL.md\tclaude/skills/pdh-pm/SKILL.md\t{hashlib.sha256(stage.encode()).hexdigest()}\n"
        ))
        stage_paths = (
            "PDH-AGENTS.md", ".claude/agents/pdh-reviewer.md", ".codex/agents/pdh-reviewer.toml",
            "scripts/check-pdh-ticket.sh", "scripts/pdh-stage-checklist.sh", "scripts/gen-codex-agents.sh",
            "scripts/checks/required-pdh-files.check", "scripts/checks/bin/pdh-stage-skill-sections.sh",
            ".pdh-legacy/ticket-config.yaml",
        )
        kept = (".claude/agents/reviewer.md", ".codex/agents/reviewer.toml", "scripts/fast-checks.sh", "scripts/spawn-worker.sh",
                "scripts/checks/product.check", "scripts/pdh-own.sh", "docs/pdh-review-eval/results/one.md")
        for name in (*stage_paths, *kept):
            self.write(self.project / name, "from the stage release or the product\n")
        self.commit(self.project, "project with stage skills")
        planned = self.install("--check").stdout
        for name in (".claude/skills/pdh-pm", ".claude/skills/pdh-decision-board", ".agents/skills/pdh-pm"):
            self.assertIn(f"delete\t{name}\n", planned)
            self.assertTrue(os.path.lexists(self.project / name))
        self.install()
        for name in (*stage_paths, ".pdh-lock", ".pdh-legacy"):
            self.assertFalse(os.path.lexists(self.project / name), name)
        for name in kept:
            self.assertTrue((self.project / name).is_file(), name)
        for engine in (".claude", ".agents"):
            self.assertEqual(sorted(path.name for path in (self.project / engine / "skills").iterdir()
                                    if path.name.startswith("pdh")),
                             ["pdh", "pdh-file-issue", "pdh-update"] + (["pdhx"] if engine == ".claude" else []))
        self.assertEqual((self.project / ".claude/skills/deploy/SKILL.md").read_text(), "product skill\n")
        self.assertEqual(os.readlink(self.project / ".agents/skills/deploy"), "../../.claude/skills/deploy")
        self.commit(self.project, "installed")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")
        # A skill that reappears is deleted by the next update as well.
        self.write(self.project / ".claude/skills/pdh-review/SKILL.md", stage)
        self.commit(self.project, "stage skill restored by hand")
        self.assertEqual(self.install().stdout.count("delete\t"), 1)
        self.assertFalse((self.project / ".claude/skills/pdh-review").exists())

    def test_stage_path_with_uncommitted_files_stops_the_update(self):
        self.write(self.project / ".claude/skills/pdh-pm/SKILL.md", "stage skill\n")
        self.commit(self.project, "project with a stage skill")
        self.write(self.project / ".claude/skills/pdh-pm/draft.md", "not in Git\n")
        stopped = self.install(expect=1)
        self.assertIn(".claude/skills/pdh-pm: commit or remove", stopped.stderr)
        self.assertEqual((self.project / ".claude/skills/pdh-pm/draft.md").read_text(), "not in Git\n")
        self.assertFalse((self.project / "pdh").exists())

    def setup_stage_update_skill(self, engine):
        name = f".{engine}/skills/pdh-update"
        self.write(self.project / name / "SKILL.md", "Committed product version of the stage skill.\n")
        if engine == "claude":
            alias = self.project / ".agents/skills/pdh-update"
            alias.parent.mkdir(parents=True)
            alias.symlink_to("../../.claude/skills/pdh-update")
        self.commit(self.project, "Install the stage update skill")
        self.assertFalse((self.project / ".pdh-install.lock").exists())
        self.assertEqual(self.run_git(self.project, "status", "--porcelain", "--ignored"), "")
        return name

    def check_stage_update_skill_replacement(self, engine):
        name = self.setup_stage_update_skill(engine)
        self.assertIn(f"update\t{name}", self.install("--check").stdout.splitlines())
        self.assertEqual(self.run_git(self.project, "status", "--porcelain", "--ignored"), "")
        self.install()
        for alias in (".claude/skills/pdh-update", ".agents/skills/pdh-update"):
            self.assertEqual(os.readlink(self.project / alias), "../../pdh/skills/pdh-update")
        skill = "skills/pdh-update/SKILL.md"
        self.assertEqual((self.project / "pdh" / skill).read_bytes(), (self.release / skill).read_bytes())
        self.commit(self.project, "Replace the stage update skill")
        self.assertTrue(self.install("--check").stdout.startswith("PDH already up to date\n"))

    def test_stage_update_skill_claude_directory_and_agents_link(self):
        self.check_stage_update_skill_replacement("claude")

    def test_stage_update_skill_agents_directory(self):
        self.check_stage_update_skill_replacement("agents")

    def test_stage_update_skill_refuses_dirty_directories(self):
        self.check_stage_update_skill_refuses_dirty_directories(
            ((" M", "SKILL.md"), ("??", "draft.md"), ("!!", "local-generated.txt"))
        )

    def test_stage_update_skill_refuses_hidden_untracked_and_ignored_files(self):
        self.check_stage_update_skill_refuses_dirty_directories(
            (("??", "draft.md"), ("!!", "local-generated.txt")), hide_untracked=True
        )

    def check_stage_update_skill_refuses_dirty_directories(self, cases, *, hide_untracked=False):
        status_args = ("status", "--porcelain", "--ignored", "--untracked-files=all")
        for engine in ("claude", "agents"):
            for status, filename in cases:
                self.project = self.work / f"product-{engine}-{filename}"
                self.init_repo(self.project)
                self.write(self.project / ".gitignore", "local-generated.txt\n")
                name = self.setup_stage_update_skill(engine)
                if hide_untracked:
                    self.run_git(self.project, "config", "status.showUntrackedFiles", "no")
                path = f"{name}/{filename}"
                draft = self.project / path
                self.write(draft, "Local work in progress.\n")
                before = self.run_git(self.project, *status_args)
                self.assertEqual(before, f"{status} {path}\n")
                for flags in (("--check",), ()):
                    with self.subTest(engine=engine, filename=filename, flags=flags):
                        result = self.install(*flags, expect=1)
                        self.assertEqual(result.stderr.splitlines(), [
                            f"PDH installation stopped: {name}: commit or remove its uncommitted files "
                            "before the installer deletes this former PDH path",
                        ])
                        self.assertEqual(self.run_git(self.project, *status_args), before)
                        self.assertEqual(draft.read_text(), "Local work in progress.\n")
                        self.assertFalse((self.project / "pdh").exists())

    def test_locked_update_skill_refuses_a_custom_directory(self):
        self.install()
        self.assertTrue((self.project / ".pdh-install.lock").is_file())
        name = ".claude/skills/pdh-update/SKILL.md"
        skill = self.project / name
        skill.parent.rename(self.work / "installed-update-link")
        self.write(skill, "Custom skill replacing the installed link.\n")
        self.commit(self.project, "Use a custom update skill directory")
        for flags in (("--check",), ()):
            result = self.install(*flags, expect=1)
            self.assertEqual(result.stderr.splitlines(), [
                f"PDH installation stopped: {name}: cannot replace the skill directory with a link "
                "while it contains project changes",
            ])
            self.assertEqual(self.run_git(self.project, "status", "--porcelain", "--ignored"), "")
            self.assertEqual(skill.read_text(), "Custom skill replacing the installed link.\n")

    def test_ticket_script_is_the_copy_the_release_ships(self):
        # The release's own copy, told apart from whatever upstream publishes today.
        shipped = (self.release / "integration/ticket.sh").read_bytes() + b"# the copy of this release\n"
        (self.release / "integration/ticket.sh").write_bytes(shipped)
        self.commit(self.release, "a release with its own ticket.sh")
        # The installer is not to fetch anything: every request through a proxy fails.
        offline = {"PDH_TICKET_SH": None, "NO_PROXY": None, "no_proxy": None,
                   **{name: "http://127.0.0.1:9" for name in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")}}
        # A copy patched by an earlier PDH release is replaced by the shipped script.
        self.write(self.project / "ticket.sh", "#!/bin/bash\ncmd_decision() {\n  :\n}\n", 0o755)
        self.commit(self.project, "ticket.sh from an earlier PDH release")
        self.install(env=offline)
        self.assertEqual((self.project / "ticket.sh").read_bytes(), shipped)
        self.assertTrue(os.access(self.project / "ticket.sh", os.X_OK))
        self.assertEqual((self.project / "pdh/integration/ticket.sh").read_bytes(), shipped)
        self.assertNotIn("ticket.sh", json.loads((self.project / ".pdh-install.lock").read_text())["files"])
        self.commit(self.project, "installed")
        self.assertEqual(self.install("--check", env=offline).stdout, "PDH already up to date\n")
        # One the project took from upstream itself (a later one, say) goes back to the copy PDH was tested with.
        self.write(self.project / "ticket.sh", shipped.decode() + "# a later upstream line\n", 0o755)
        self.commit(self.project, "ticket.sh selfupdate")
        self.assertIn("update\tticket.sh\n", self.install("--check", env=offline).stdout)
        self.install(env=offline)
        self.assertEqual((self.project / "ticket.sh").read_bytes(), shipped)

    def test_ticket_script_named_in_pdh_ticket_sh_is_installed_instead(self):
        own = self.work / "own-ticket.sh"
        own.write_bytes((self.release / "integration/ticket.sh").read_bytes() + b"# a local build\n")
        self.install(env={"PDH_TICKET_SH": str(own)})
        self.assertEqual((self.project / "ticket.sh").read_bytes(), own.read_bytes())
        self.commit(self.project, "installed")
        self.assertEqual(self.install("--check", env={"PDH_TICKET_SH": str(own)}).stdout, "PDH already up to date\n")
        # A name that does not lead to a ticket.sh stops the installer before it writes anything.
        notes = self.work / "notes.md"
        notes.write_text("# not a script\n")
        for wrong in (self.work / "unreachable", notes):
            stopped = self.install(env={"PDH_TICKET_SH": str(wrong)}, expect=1)
            self.assertIn("PDH_TICKET_SH", stopped.stderr)
            self.assertEqual((self.project / "ticket.sh").read_bytes(), own.read_bytes())

    def test_new_close_stays_on_shared_gate_with_missing_scope(self):
        self.legacy(with_workflow=True)
        self.install()
        self.commit(self.project, "migrate")
        new = self.ticket("new", "issue-42", "--created-at", "261126-093000")
        self.assertEqual(new.returncode, 0, new.stdout + new.stderr)
        ticket = self.project / "tickets/261126-093000-issue-42"
        self.assertTrue((ticket / "scope.md").is_file())
        self.commit(self.project, "create with shared workflow")
        started = self.ticket("start", ticket.name, "--no-worktree", "--no-post-start")
        self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
        (ticket / "scope.md").unlink()
        self.commit(self.project, "simulate missing scope")
        result = self.ticket("close", "--dry-run", "--no-push")
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("bash pdh/scripts/pdh-ticket-ready.sh", result.stdout)
        self.assertNotIn("legacy-pre-close", result.stdout)

    def test_installs_the_committed_git_snapshot_with_modes_and_links(self):
        excluded_dirs = ("pdh/", "tickets/", ".claude/", ".agents/", ".codex/")
        excluded_files = {".pdh-install.lock", ".ticket-config.yaml", "ticket.sh",
                          "current_ticket", "scripts/test-all.sh"}
        for name in sorted(excluded_files - {"current_ticket"}):
            self.write(self.release / name, f"source project file: {name}\n")
        (self.release / "current_ticket").symlink_to("current-ticket")
        for directory in excluded_dirs:
            self.write(self.release / directory / "product-only", "source project data\n")
        for directory in (".claude", ".agents", ".codex"):
            (self.release / directory / "product-link").symlink_to("product-only")

        # These paths resemble the exclusions, but are part of the distribution.
        for name in ("pdh-header.png", "claude/example.md", "codex/example.toml",
                     "CLAUDE.md", "AGENTS.md", "product-brief.md"):
            self.write(self.release / name, f"distributed file: {name}\n")
        self.write(self.release / "tools/test-all.sh", "#!/bin/sh\nexit 0\n", 0o755)
        self.write(self.release / "tools/pdh-extra", "#!/bin/sh\nexit 0\n", 0o755)
        (self.release / "tools/pdh-link").symlink_to("pdh-extra")
        self.write(self.release / ".github/pdh-example.md", "downstream must get tracked files\n")
        self.commit(self.release, "commit all fixture paths")
        self.write(self.release / "tools/pdh-extra", "local source edit\n")
        self.write(self.release / "tools/untracked", "untracked source data\n")
        self.install()
        tracked = self.run_git(self.release, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        paths = [name for name in tracked
                 if name not in excluded_files and not name.startswith(excluded_dirs)]
        snapshot = self.project / "pdh"
        observed = [path.relative_to(snapshot).as_posix()
                    for path in snapshot.rglob("*") if path.is_file() or path.is_symlink()]
        self.assertCountEqual(observed, paths)
        for name in paths:
            path = snapshot / name
            mode = self.run_git(self.release, "ls-tree", "HEAD", "--", name).split()[0]
            expected = subprocess.check_output(["git", "-C", str(self.release), "show", f"HEAD:{name}"])
            if mode == "120000":
                self.assertEqual(os.fsencode(os.readlink(path)), expected)
            else:
                self.assertEqual(path.read_bytes(), expected)
                self.assertEqual(path.stat().st_mode & 0o777, 0o755 if mode == "100755" else 0o644)
        state = json.loads((self.project / ".pdh-install.lock").read_text())
        self.assertEqual(state["release"], self.run_git(self.release, "rev-parse", "HEAD").strip())
        self.assertFalse((snapshot / ".git").exists())
        self.assertFalse((snapshot / "install.lock").exists())
        self.assertEqual(self.run_git(self.project, "diff", "HEAD", "--",
                                      "tickets/", "product-brief.md", "scripts/test-all.sh"), "")
        self.commit(self.project, "install the release")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_constraint_a_product_file_outside_the_fixed_list_is_shipped(self):
        """制約: docs/known-limits.md の「インストーラーが製品の `pdh/` に置かないのは」の行。"""
        config = self.release / ".pdh-config.json"
        self.write(config, '{"workers": {}}\n')
        self.commit(self.release, "track the source project's worker configuration")

        self.install()

        installed = self.project / "pdh" / config.name
        self.assertTrue(installed.is_file(), "the tracked .pdh-config.json should be shipped under pdh/")
        self.assertEqual(installed.read_bytes(), config.read_bytes())
        self.assertFalse((self.project / config.name).exists())

    def test_previous_shared_installation_removes_only_proven_old_distribution_paths(self):
        self.install_former(real_agents=True)
        custom = "scripts/test-ticket-local.sh"
        self.write(self.project / custom, "#!/bin/sh\nprintf project\n", 0o755)
        harmless = self.project / "scripts/local-kept.sh"
        self.write(harmless, "project check\n")
        known_stage = "scripts/pdh.py"
        stage_data = (self.project / known_stage).read_bytes()
        legacy = (
            f"# upstream: masuidrive/pdh@{self.old_revision}\n"
            f"{known_stage}\tclaude/templates/pdh.py\t{hashlib.sha256(stage_data).hexdigest()}\n"
        )
        self.write(self.project / ".pdh-lock", legacy)
        evidence = self.project / "tickets/261125-090000-old/evidence.md"
        self.write(evidence, "Existing signed-off observation\n")
        self.commit(self.project, "retain project-owned work and legacy inventory")
        staged = "scripts/pdh_judge_api.py"
        staged_file = self.project / staged
        prior_bytes = staged_file.read_bytes()
        staged_file.write_bytes(b"staged custom edit\n")
        self.run_git(self.project, "add", staged)
        staged_file.write_bytes(prior_bytes)

        before = self.run_git(self.project, "status", "--porcelain")
        check = self.install("--check").stdout
        self.assertIn("delete\tscripts/pdh_coverage.py\n", check)
        self.assertEqual(
            [line for line in check.splitlines() if line.startswith("delete\tscripts/pdh-checks/")],
            [f"delete\tscripts/pdh-checks/{name}" for name in
             ("check-headers.sh", "ticket-name.sh", "verify-checklist.sh", "verify-coverage.sh")],
        )
        self.assertIn("delete\ttickets/PDH.md\n", check)
        self.assertIn(f"delete\t{known_stage}\n", check)
        self.assertIn("delete\t.pdh-lock\n", check)
        for preserved in (custom, staged):
            self.assertIn(f"retain\t{preserved}\n", check)
        self.assertEqual(self.run_git(self.project, "status", "--porcelain"), before)
        self.assertFalse((self.project / "pdh").exists())
        self.assertEqual(self.install().stdout, check)
        self.assertFalse((self.project / "scripts/pdh-checks").exists())
        self.assertTrue((self.project / "scripts").is_dir())
        self.assertFalse((self.project / ".pdh-lock").exists())
        self.assertFalse((self.project / known_stage).exists())
        self.assertIn("printf project", (self.project / custom).read_text())
        self.assertEqual(staged_file.read_bytes(), prior_bytes)
        self.assertEqual(self.run_git(self.project, "show", f":{staged}"), "staged custom edit\n")
        self.assertEqual(evidence.read_text(), "Existing signed-off observation\n")
        self.assertEqual(harmless.read_text(), "project check\n")
        self.assertFalse((self.project / "scripts/pdh_coverage.py").exists())
        self.assertTrue((self.project / "pdh/scripts/pdh_coverage.py").is_file())
        self.assertEqual(os.readlink(self.project / ".claude/skills/pdh"), "../../pdh/skills/pdh")
        self.assertEqual(os.readlink(self.project / ".agents/skills/pdh"), "../../pdh/skills/pdh")
        lock = json.loads((self.project / ".pdh-install.lock").read_text())
        for preserved in (known_stage, custom, staged):
            self.assertNotIn(preserved, lock["files"])
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_existing_private_skill_file_prevents_alias_swap_without_changes(self):
        self.install_former(real_agents=True)
        extra = self.project / ".agents/skills/pdh/project-notes.md"
        self.write(extra, "private instructions\n")
        before = self.run_git(self.project, "status", "--porcelain")
        for flags in (("--check",), ()):
            stopped = self.install(*flags, expect=1)
            self.assertIn(".agents/skills/pdh/project-notes.md", stopped.stderr)
            self.assertEqual(self.run_git(self.project, "status", "--porcelain"), before)
            self.assertFalse((self.project / "pdh").exists())
            self.assertEqual(extra.read_text(), "private instructions\n")

    def test_snapshot_retirement_prunes_empty_github_bot_directories(self):
        paths = (
            "github-bot/.devcontainer/devcontainer.json",
            "github-bot/.github/coding-bot/engines/a.sh",
            "github-bot/.github/workflows/w.yml",
        )
        for path in paths:
            self.write(self.release / path, "old bot asset\n")
        link = self.release / paths[1]
        link.unlink()
        link.symlink_to("missing.sh")
        self.commit(self.release, "ship bot assets")
        self.install()
        self.commit(self.project, "initial snapshot")
        self.run_git(self.release, "rm", "-r", "github-bot")
        self.run_git(self.release, "commit", "-m", "drop bot assets")

        expected = "".join(f"delete\tpdh/{path}\n" for path in paths) + "update\t.pdh-install.lock\n"
        self.assertEqual(self.install("--check").stdout, expected)
        for path in paths:
            self.assertTrue(os.path.lexists(self.project / "pdh" / path))
        self.assertEqual(self.install().stdout, expected)
        self.assertFalse((self.project / "pdh/github-bot").exists())
        self.assertTrue((self.project / "pdh").is_dir())
        self.commit(self.project, "update snapshot")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_stage_retirement_prunes_empty_directories_outside_pdh(self):
        self.install()
        names = (
            ".claude/agents/pdh-implementer.md",
            ".codex/agents/pdh-implementer.toml",
            "scripts/checks/bin/pdh-stage-skill-sections.sh",
        )
        for name in names:
            self.write(self.project / name, "old stage asset\n")
        link = self.project / names[1]
        link.unlink()
        link.symlink_to("former-agent.toml")
        self.commit(self.project, "add stage assets")

        expected = "".join(f"delete\t{name}\n" for name in names)
        self.assertEqual(self.install("--check").stdout, expected)
        for name in names:
            self.assertTrue(os.path.lexists(self.project / name), name)
        self.assertEqual(self.install().stdout, expected)
        for name in names:
            self.assertFalse(os.path.lexists((self.project / name).parent), name)
        for name in (".", "scripts/checks", ".claude", ".codex"):
            self.assertTrue((self.project / name).is_dir(), name)
        self.commit(self.project, "retire stage assets")
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_snapshot_retirement_preserves_custom_content(self):
        obsolete = [f"tools/{case}/old.sh" for case in ("kept", "retained", "untracked", "ignored", "empty-child")]
        for path in obsolete:
            self.write(self.release / path, "old tool\n")
        self.write(self.release / "tools/kept/current.sh", "current tool\n")
        self.write(self.release / "tools/retained/editable.sh", "unchanged source\n")
        self.commit(self.release, "ship old and current tools")
        self.install()
        outside = self.project / "scripts/checks/bin/pdh-stage-skill-sections.sh"
        other_stage_files = [
            self.project / name for name in (
                "scripts/checks/required-pdh-files.check", ".claude/agents/pdh-implementer.md",
                ".codex/agents/pdh-implementer.toml", "docs/pdh-glossary.md",
            )
        ]
        skill = self.project / ".claude/skills/pdh-pm"
        for path in (outside, *other_stage_files, skill / "SKILL.md"):
            self.write(path, "old stage asset\n")
        self.commit(self.project, "initial snapshot and former stage assets")
        preserved = {
            "pdh/tools/kept/current.sh": "current tool\n",
            "pdh/tools/retained/editable.sh": "local project adaptation\n",
            "pdh/tools/untracked/notes.md": "untracked project notes\n",
            "pdh/tools/ignored/local-generated.txt": "ignored project output\n",
            ".claude/agents/notes.md": "untracked project notes\n",
            ".codex/agents/local-generated.txt": "ignored project output\n",
        }
        for path, contents in preserved.items():
            if path != "pdh/tools/kept/current.sh":
                self.write(self.project / path, contents)
        preserved["scripts/checks/product.sh"] = "local check\n"
        empty = [self.project / name for name in
                 ("pdh/already-empty", "pdh/tools/empty-child/empty", "docs/empty", "already-empty")]
        for directory in empty:
            directory.mkdir()
        self.run_git(self.release, "rm", *obsolete, "tools/retained/editable.sh")
        self.run_git(self.release, "commit", "-m", "drop obsolete tool files")

        result = self.install("--check").stdout
        deleted = [self.project / "pdh" / path for path in obsolete] + other_stage_files
        for path in deleted:
            self.assertIn(f"delete\t{path.relative_to(self.project)}\n", result)
            self.assertTrue(path.is_file())
        self.assertIn("retain\tpdh/tools/retained/editable.sh\n", result)
        self.assertIn(f"delete\t{outside.relative_to(self.project)}\n", result)
        self.assertIn(f"delete\t{skill.relative_to(self.project)}\n", result)
        self.assertTrue(outside.is_file())
        self.assertTrue((skill / "SKILL.md").is_file())
        for directory in empty:
            self.assertTrue(directory.is_dir())
        self.assertEqual(self.install().stdout, result)
        for path in deleted:
            self.assertFalse(path.exists())
            self.assertTrue(path.parent.is_dir())
        self.assertFalse(outside.parent.exists())
        self.assertFalse(skill.exists())
        self.assertTrue(skill.parent.is_dir())
        for directory in empty:
            self.assertTrue(directory.is_dir())
        for path, contents in preserved.items():
            self.assertEqual((self.project / path).read_text(), contents)
        self.assertEqual(self.install("--check").stdout, "PDH already up to date\n")

    def test_install_succeeds_when_a_retired_assets_directory_cannot_be_removed(self):
        from install import Plan, main, read_file

        for former in ("pdh/obsolete/tools/old.sh", "scripts/checks/bin/pdh-stage-skill-sections.sh"):
            with self.subTest(path=former):
                path = self.project / former
                self.write(path, "old tool\n")
                plan = Plan(self.project)
                plan.add(former, None, read_file(self.project, former))
                with (
                    patch("install.sys.argv", ["install.py", "--target", str(self.project)]),
                    patch("install.build_plan", return_value=plan),
                    patch("install.sys.stdout"),
                    patch("install.sys.stderr") as stderr,
                    patch.object(Path, "rmdir", autospec=True, side_effect=PermissionError("injected rmdir failure")) as rmdir,
                ):
                    self.assertEqual(main(), 0)
                rmdir.assert_called_once_with(path.parent)
                stderr.write.assert_not_called()
                self.assertFalse(path.exists())
                self.assertTrue(path.parent.is_dir())

    def test_rejects_nested_git_data_and_uninitialized_gitlink_before_writing(self):
        metadata = self.project / "pdh/.git"
        self.write(metadata, "gitdir: ../unrelated-worktree\n")
        self.assertIn("without its own Git data", self.install("--check", expect=1).stderr)
        self.assertEqual(metadata.read_text(), "gitdir: ../unrelated-worktree\n")
        self.assertFalse((self.project / "ticket.sh").exists())
        metadata.unlink()
        metadata.parent.rmdir()
        project_commit = self.run_git(self.project, "rev-parse", "HEAD").strip()
        self.run_git(self.project, "update-index", "--add", "--cacheinfo", f"160000,{project_commit},pdh")
        self.assertIn("contains a Git submodule", self.install("--check", expect=1).stderr)
        self.run_git(self.project, "commit", "-m", "track a gitlink")
        self.run_git(self.project, "rm", "--cached", "pdh")
        self.assertIn("contains a Git submodule", self.install(expect=1).stderr)
        self.assertFalse((self.project / "pdh").exists())
        self.assertFalse((self.project / "ticket.sh").exists())

    def test_apply_failure_restores_removed_assets_and_real_skill_directory(self):
        from install import File, Plan, read_file

        former = ("pdh/obsolete/tools/old.sh", "scripts/checks/bin/pdh-stage-skill-sections.sh")
        skill = ".agents/skills/pdh"
        self.write(self.project / skill / "SKILL.md", "skill backup\n")
        plan = Plan(self.project)
        for name in former:
            self.write(self.project / name, "removed only on success\n")
            plan.add(name, None, read_file(self.project, name))
        plan.add(skill, File(b"../../pdh/skills/pdh", 0, True), read_file(self.project, skill, directory_ok=True))
        plan.add("simulate-write-failure", File(b"new"), None)
        import install
        put = install._put

        def fail_last(path, file, directories):
            if path.name == "simulate-write-failure":
                raise OSError("injected write failure")
            return put(path, file, directories)

        with patch("install._put", side_effect=fail_last):
            with self.assertRaisesRegex(OSError, "injected write failure"):
                plan.apply()
        for name in former:
            self.assertEqual((self.project / name).read_text(), "removed only on success\n")
            self.assertTrue((self.project / name).parent.is_dir())
        self.assertFalse((self.project / skill).is_symlink())
        self.assertEqual((self.project / skill / "SKILL.md").read_text(), "skill backup\n")
        self.assertFalse(list(self.project.glob(".pdh-install-backup-*")))


if __name__ == "__main__":
    unittest.main()
