import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from migration import COMPACT_COMMAND, HOOK_FILES, STOP_COMMAND, plan_migration

ROOT = Path(__file__).resolve().parents[1]
# The entry as the last release with pdh-flow.md shipped it.
ENTRY = subprocess.check_output(
    ["git", "show", "3554f6a33b818ae41510bdbc9f772f2400936ab9:integration/pdh-flow.md"], cwd=ROOT, text=True)
READ_BRIEF = "作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。"
BRANCH_RULE = '製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。'
INSTRUCTIONS = READ_BRIEF + "\n" + BRANCH_RULE + "\n"
STOP_GROUP = {"hooks": [{"type": "command", "command": STOP_COMMAND, "timeout": 60}]}
COMPACT_PATH = "pdh/scripts/pdh-compact-hook.sh"
COMPACT_GROUP = {"matcher": "compact", "hooks": [{"type": "command", "command": COMPACT_COMMAND}]}


def entrypoints(project, entry_gone=True):
    """The planned files other than the two engine hook files, and the notes."""
    plan, notes = plan_migration(project, entry_gone)
    return {name: data for name, data in plan.items() if name not in HOOK_FILES}, notes


def hooks(project):
    return plan_migration(project, True)[0]


class ProjectEntrypointTest(unittest.TestCase):
    def test_generated_agents_file_follows_the_instructions_without_the_entry(self):
        for route in ("@PDH-AGENTS.md", "@pdh-flow.md"):
            with self.subTest(route=route), tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                (project / "scripts").mkdir()
                generator = project / "scripts/gen-agents-md.sh"
                generator.write_bytes(subprocess.check_output([
                    "git", "show", "5bd6cf936e4f69bc8dd18fc443d7074ee3f7dd41:claude/templates/gen-agents-md.sh"
                ], cwd=ROOT))
                (project / ".codex").mkdir()
                (project / ".codex/config.toml").write_text("")
                own = "@product-brief.md\nUse our disposable test database.\n"
                (project / "CLAUDE.md").write_text(own.replace("\n", f"\n{route}\n", 1))
                (project / "product-brief.md").write_text("Project intent\n")
                (project / route[1:]).write_text("Detailed PDH rules\n")
                subprocess.run(["bash", str(generator)], check=True)
                self.assertIn("Detailed PDH rules", (project / "AGENTS.md").read_text())

                plan, notes = entrypoints(project)
                self.assertEqual((set(plan), notes), ({"AGENTS.md", "CLAUDE.md"}, []))
                self.assertEqual(plan["CLAUDE.md"].decode(), own + INSTRUCTIONS)
                for line in INSTRUCTIONS.splitlines():
                    self.assertEqual(plan["AGENTS.md"].decode().splitlines().count(line), 1)
                self.assertNotIn("Detailed PDH rules", plan["AGENTS.md"].decode())
                self.assertIn("Use our disposable test database.", plan["AGENTS.md"].decode())
                # The installer deletes the imported file in the same update.
                (project / route[1:]).unlink()
                for name, data in plan.items():
                    (project / name).write_bytes(data)
                subprocess.run(["bash", str(generator), "--check"], check=True)
                self.assertEqual(entrypoints(project), ({}, []))

    def test_file_that_the_other_one_links_to_keeps_the_new_instruction(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "CLAUDE.md").write_text("@pdh-flow.md\n")
            (project / "pdh-flow.md").write_text(ENTRY)
            (project / "AGENTS.md").symlink_to("CLAUDE.md")
            plan, _ = entrypoints(project)
            # Deleting it would leave AGENTS.md pointing at nothing.
            self.assertEqual(plan.get("CLAUDE.md"), INSTRUCTIONS.encode())
            self.assertNotIn("AGENTS.md", plan)
            (project / "AGENTS.md").unlink()
            self.assertEqual(entrypoints(project)[0], dict.fromkeys(("CLAUDE.md", "AGENTS.md"), INSTRUCTIONS.encode()))

    def test_released_entry_leaves_and_every_other_byte_stays(self):
        block = ENTRY.rstrip()
        cases = {
            # What the former installer wrote above the project's text.
            "@pdh-flow.md\n\nOurs.\n": "Ours.\n",
            block + "\n\n\nOurs after an empty line.\n": "\nOurs after an empty line.\n",
            # In place of the stage import, between the project's lines.
            "@brief.md\n@pdh-flow.md\nOurs.\n": "@brief.md\nOurs.\n",
            "Ours.\n" + block + "\nMore of ours.": "Ours.\nMore of ours.",
            "@./PDH-AGENTS.md  \nOurs.\n": "Ours.\n",
            # 以前の案内だけを持つリンク先には、新しい案内の1行が残る。
            "@pdh-flow.md\n\n": "",
            block + "\n": "",
        }
        for before, after in cases.items():
            with self.subTest(before=before), tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                (project / "AGENTS.md").write_text(before)
                (project / "CLAUDE.md").symlink_to("AGENTS.md")
                plan, notes = entrypoints(project)
                self.assertEqual(notes, [])
                separator = "\n" if after and not after.endswith("\n") else ""
                self.assertEqual(plan, {"AGENTS.md": (after + separator + INSTRUCTIONS).encode()})

    def test_project_text_that_only_looks_like_the_entry_stays(self):
        block = ENTRY.rstrip()
        for text, entry_gone, noted in (
            # The project rewrote pdh-flow.md, so the file and its import stay.
            ("@pdh-flow.md\n\nOurs.\n", False, False),
            ("\nSee @pdh-flow.md and PDH-AGENTS.md for history.\n", True, False),
            ("  @pdh-flow.md\n", True, False),
            (block.replace("製品の変更", "Our change") + "\n\nOurs.\n", True, True),
        ):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                (project / "CLAUDE.md").write_text(text)
                plan, notes = entrypoints(project, entry_gone)
                self.assertEqual(plan, {"CLAUDE.md": (text + INSTRUCTIONS).encode(),
                                        "AGENTS.md": INSTRUCTIONS.encode()})
                self.assertEqual(len(notes), noted)
                if noted:
                    self.assertIn("CLAUDE.md: the block between the pdh-workflow markers differs", notes[0])

    def test_non_utf8_instructions_keep_their_bytes_and_a_missing_link_target_is_created(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "CLAUDE.md").write_bytes(b"\xff\xfe not UTF-8\n")
            (project / "AGENTS.md").symlink_to("missing.md")
            line = INSTRUCTIONS.encode()
            self.assertEqual(entrypoints(project),
                             ({"CLAUDE.md": b"\xff\xfe not UTF-8\n" + line, "missing.md": line}, []))

    def test_only_session_start_commands_using_the_project_helper_are_moved(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            templates = {
                ".claude/settings.json": (
                    '"$CLAUDE_PROJECT_DIR/scripts/pdh-session-hook.sh"',
                    '"$CLAUDE_PROJECT_DIR/pdh/scripts/pdh-session-context.sh"',
                ),
                ".codex/hooks.json": (
                    """sh -c 'exec "$(git rev-parse --show-toplevel)/scripts/pdh-session-context.sh"'""",
                    """sh -c 'exec "$(git rev-parse --show-toplevel)/pdh/scripts/pdh-session-context.sh"'""",
                ),
            }
            expected_text = {}
            for name, (old, new) in templates.items():
                path = project / name
                path.parent.mkdir()
                doc = json.dumps({
                    "hooks": {
                        "SessionStart": [{"hooks": [
                            {"type": "command", "command": old},
                            {"type": "command", "command": "/opt/other/scripts/pdh-session-hook.sh"},
                        ]}],
                        "Stop": [{"hooks": [{"type": "command", "command": old}]}],
                    },
                    "comment": "Keep existing formatting",
                }, indent=4) + "\n"
                path.write_text(doc)
                # The project's own Stop hook stays and the PDH one follows it.
                moved = json.loads(doc.replace(json.dumps(old), json.dumps(new), 1))
                moved["hooks"]["Stop"].append(STOP_GROUP)
                if name == ".claude/settings.json":
                    moved["hooks"]["SessionStart"].append(COMPACT_GROUP)
                expected_text[name] = json.dumps(moved, indent=4) + "\n"
            plan = hooks(project)
            for name, expected in expected_text.items():
                self.assertEqual(plan[name].decode(), expected)
                (project / name).write_text(expected)
            self.assertFalse(set(templates) & hooks(project).keys())

    def test_hooks_are_added_once_beside_the_projects_own_settings(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            own = {"type": "command", "command": "bash scripts/notify.sh"}
            settings = {
                "permissions": {"allow": ["Bash(npm test)"]},
                "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [own]}], "Stop": [{"hooks": [own]}]},
                "名前": "製品の設定",
            }
            (project / ".claude").mkdir()
            (project / ".claude/settings.json").write_text(json.dumps(settings, indent="\t", ensure_ascii=False) + "\n")
            plan = hooks(project)
            self.assertLessEqual(set(HOOK_FILES), set(plan))
            # A missing file is created with the hook alone.
            self.assertEqual(json.loads(plan[".codex/hooks.json"]), {"hooks": {"Stop": [STOP_GROUP]}})
            settings["hooks"]["Stop"].append(STOP_GROUP)
            settings["hooks"]["SessionStart"] = [COMPACT_GROUP]
            self.assertEqual(plan[".claude/settings.json"].decode(),
                             json.dumps(settings, indent="\t", ensure_ascii=False) + "\n")
            for name in HOOK_FILES:
                (project / name).parent.mkdir(exist_ok=True)
                (project / name).write_bytes(plan[name])
            self.assertFalse(set(HOOK_FILES) & hooks(project).keys())
            # A project that rewrote the command, for example to switch the hook off, keeps its version.
            off = (project / ".codex/hooks.json").read_text().replace("sh -c ", ": sh -c ")
            (project / ".codex/hooks.json").write_text(off)
            self.assertFalse(set(HOOK_FILES) & hooks(project).keys())
            settings["hooks"]["SessionStart"] = [
                {"matcher": "startup", "hooks": [{"type": "command", "command": ": " + COMPACT_COMMAND}]},
            ]
            (project / ".claude/settings.json").write_text(json.dumps(settings) + "\n")
            self.assertFalse(set(HOOK_FILES) & hooks(project).keys())
            # Removing the entry is not remembered: the next update adds it again.
            (project / ".codex/hooks.json").write_text('{"hooks": {}}\n')
            self.assertEqual(json.loads(hooks(project)[".codex/hooks.json"]),
                             {"hooks": {"Stop": [STOP_GROUP]}})

    def test_registered_compact_command_notifies_only_in_product_checkouts_outside_workers(self):
        notice = (
            "PDH: 会話が要約された。Claude Code が要約のあとに付け直すスキルには合計の上限があり、"
            "PDH のスキルが付け直されないことがある。この会話で PDH のチケットを進めていて、"
            "PDH のスキルの本文が今の会話に無ければ、続ける前に pdh/skills/pdh/SKILL.md を読み直し、"
            "python3 pdh/scripts/pdh.py status を実行する。\n"
        )
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "product"
            project.mkdir()
            group, = json.loads(hooks(project)[".claude/settings.json"])["hooks"]["SessionStart"]
            command = group["hooks"][0]["command"]
            self.assertIn(COMPACT_PATH, command)
            env = {key: value for key, value in os.environ.items()
                   if key not in ("CLAUDE_PROJECT_DIR", "PDH_WORKER")}

            def check(cwd, expected, **overrides):
                result = subprocess.run(command, shell=True, cwd=cwd, env={**env, **overrides},
                                        capture_output=True, text=True, stdin=subprocess.DEVNULL)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, expected, ""))

            nested = project / "src/deep"
            nested.mkdir(parents=True)
            check(nested, "")
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            check(nested, "")

            hook = project / COMPACT_PATH
            hook.parent.mkdir(parents=True)
            shutil.copy2(ROOT / "scripts" / hook.name, hook)
            check(nested, notice)
            check(nested, notice, PDH_WORKER="")
            check(nested, "", PDH_WORKER="implement-1")

            source = Path(temp) / "library source"
            subprocess.run(["git", "init", "-q", str(source)], check=True, env=env)
            subprocess.run(
                ["git", "-c", "user.name=PDH test", "-c", "user.email=pdh@example.test",
                 "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "Initial library commit"],
                cwd=source, check=True, env=env,
            )
            lib = project / "vendor/lib"
            inner = lib / "deps/inner"
            for parent, path in ((project, lib), (lib, inner)):
                subprocess.run(
                    ["git", "-c", "protocol.file.allow=always", "submodule", "add", "-q",
                     str(source), str(path.relative_to(parent))],
                    cwd=parent, check=True, env=env,
                )
            for checkout in (lib, inner):
                subdir = checkout / "src"
                subdir.mkdir()
                for cwd in (checkout, subdir):
                    with self.subTest(cwd=cwd.relative_to(project)):
                        check(cwd, notice)
                        check(cwd, "", PDH_WORKER="implement-1")

    def test_hook_file_that_cannot_take_the_stop_hook_stops_the_plan(self):
        for name in HOOK_FILES:
            for text in ("// comment\n{}\n", "[]\n", '{"hooks": {"Stop": {}}}\n', ""):
                with self.subTest(name=name, text=text), tempfile.TemporaryDirectory() as temp:
                    project = Path(temp)
                    path = project / name
                    path.parent.mkdir()
                    path.write_text(text)
                    with self.assertRaisesRegex(ValueError, "cannot add the PDH Stop hook") as error:
                        hooks(project)
                    self.assertIn(name, str(error.exception))
