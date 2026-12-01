import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from migration import ENTRY, HOOK_FILES, IMPORT_ROUTE, MARKER, STOP_COMMAND, plan_migration

ROOT = Path(__file__).resolve().parents[1]
USAGE = (ROOT / "integration" / ENTRY).read_bytes()
STOP_GROUP = {"hooks": [{"type": "command", "command": STOP_COMMAND, "timeout": 60}]}


def entrypoints(plan):
    """The planned files other than the two engine hook files."""
    return {name: data for name, data in plan.items() if name not in HOOK_FILES}


class ProjectEntrypointTest(unittest.TestCase):
    def test_generator_and_custom_instructions_survive_the_update(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "scripts").mkdir()
            generator = project / "scripts/gen-agents-md.sh"
            generator.write_bytes(subprocess.check_output([
                "git", "show", "5bd6cf936e4f69bc8dd18fc443d7074ee3f7dd41:claude/templates/gen-agents-md.sh"
            ], cwd=ROOT))
            (project / ".codex").mkdir()
            (project / ".codex/config.toml").write_text("")
            (project / "CLAUDE.md").write_text("@product-brief.md\n@PDH-AGENTS.md\nUse our disposable test database.\n")
            (project / "product-brief.md").write_text("Project intent\n")
            (project / "PDH-AGENTS.md").write_text("Detailed legacy stage rules\n")
            subprocess.run(["bash", str(generator)], check=True)

            plan = entrypoints(plan_migration(project, USAGE))
            self.assertEqual(set(plan), {"AGENTS.md", "CLAUDE.md"})
            self.assertNotIn("Detailed legacy stage rules", plan["AGENTS.md"].decode())
            self.assertLessEqual(len(plan["CLAUDE.md"].decode()), len((project / "CLAUDE.md").read_text()))
            (project / ENTRY).write_bytes(USAGE)
            for name, data in plan.items():
                (project / name).write_bytes(data)
                self.assertIn(IMPORT_ROUTE if name == "CLAUDE.md" else MARKER, data.decode())
                self.assertIn("Use our disposable test database.", data.decode())
            subprocess.run(["bash", str(generator), "--check"], check=True)
            self.assertEqual(entrypoints(plan_migration(project, USAGE)), {})

    def test_upgrade_refreshes_the_installed_inline_instructions(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            former = MARKER + "\nPrior release instructions.\n<!-- /pdh-workflow -->"
            (project / ENTRY).write_text(former + "\n")
            (project / "AGENTS.md").write_text(former + "\n\nOur project instructions.\n")
            (project / "CLAUDE.md").symlink_to("AGENTS.md")
            updated = plan_migration(project, USAGE)["AGENTS.md"].decode()
            self.assertEqual(updated, USAGE.decode() + "\nOur project instructions.\n")
            (project / "AGENTS.md").write_text(updated.replace("製品の変更", "User customization"))
            with self.assertRaisesRegex(ValueError, "workflow block was edited"):
                plan_migration(project, USAGE)

    def test_existing_entrypoint_symlink_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            (project / "AGENTS.md").write_text("Use our test server.\n")
            (project / "CLAUDE.md").symlink_to("AGENTS.md")
            plan = entrypoints(plan_migration(project, USAGE))
            self.assertEqual(set(plan), {"AGENTS.md"})
            self.assertIn("Use our test server.", plan["AGENTS.md"].decode())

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
                expected_text[name] = json.dumps(moved, indent=4) + "\n"
            plan = plan_migration(project, USAGE)
            for name, expected in expected_text.items():
                self.assertEqual(plan[name].decode(), expected)
                (project / name).write_text(expected)
            self.assertFalse(set(templates) & plan_migration(project, USAGE).keys())

    def test_stop_hook_is_added_once_beside_the_projects_own_settings(self):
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
            plan = plan_migration(project, USAGE)
            self.assertLessEqual(set(HOOK_FILES), set(plan))
            # A missing file is created with the hook alone.
            self.assertEqual(json.loads(plan[".codex/hooks.json"]), {"hooks": {"Stop": [STOP_GROUP]}})
            settings["hooks"]["Stop"].append(STOP_GROUP)
            self.assertEqual(plan[".claude/settings.json"].decode(),
                             json.dumps(settings, indent="\t", ensure_ascii=False) + "\n")
            for name in HOOK_FILES:
                (project / name).parent.mkdir(exist_ok=True)
                (project / name).write_bytes(plan[name])
            self.assertFalse(set(HOOK_FILES) & plan_migration(project, USAGE).keys())
            # A project that rewrote the command, for example to switch the hook off, keeps its version.
            off = (project / ".codex/hooks.json").read_text().replace("sh -c ", ": sh -c ")
            (project / ".codex/hooks.json").write_text(off)
            self.assertFalse(set(HOOK_FILES) & plan_migration(project, USAGE).keys())
            # Removing the entry is not remembered: the next update adds it again.
            (project / ".codex/hooks.json").write_text('{"hooks": {}}\n')
            self.assertEqual(json.loads(plan_migration(project, USAGE)[".codex/hooks.json"]),
                             {"hooks": {"Stop": [STOP_GROUP]}})

    def test_hook_file_that_cannot_take_the_stop_hook_stops_the_plan(self):
        for text in ("// comment\n{}\n", "[]\n", '{"hooks": {"Stop": {}}}\n', ""):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                (project / ".codex").mkdir()
                (project / ".codex/hooks.json").write_text(text)
                with self.assertRaisesRegex(ValueError, r"\.codex/hooks\.json: cannot add the PDH Stop hook"):
                    plan_migration(project, USAGE)
