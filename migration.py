"""Take PDH's former entry out of a project's instructions, register its hooks, and rewrite former record labels."""
from pathlib import Path
import hashlib
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
sys.dont_write_bytecode = True
import pdh_relabel  # noqa: E402  the one table of the former labels, shipped as pdh/scripts/pdh_relabel.py

# Earlier releases placed pdh-flow.md in the project root, imported it from CLAUDE.md and
# embedded its text in AGENTS.md between two markers. The installer takes all three out again.
# sha256 of every text released between the markers (shared/ and integration/pdh-flow.md).
RELEASED_BLOCKS = {
    "17b534368a1d78f46460d61fea1a0fe7779d4cf81966c811842070a02a6994bc",
    "194d51e40b914531c283fd7182ff706f3d0e5fad1e3d7b13ef3cc60427935ac9",
    "aadcc561f7e21697beca7518822a30c2971d2d4da1c8878bdbf2d970bcc3127c",
    "44e107265b6d01682be98b0fd5c91d14605f3df3077453c25ea1bd2ae3f4cfbb",
}
PDH_TRACE = re.compile(rb"pdh-workflow|pdh-flow\.md|PDH-AGENTS\.md")
IMPORT = re.compile(r"^@(\S+)")
GENERATED = "<!-- この file は scripts/gen-agents-md.sh が CLAUDE.md から作る。"
COMMAND = re.compile(r'("command"\s*:\s*)("(?:[^"\\]|\\.)*")')
SESSION_HELPER = r"scripts/pdh-session-(?:hook|context)\.sh(?=$|[\s\"';|&)])"
HOOK_FILES = (".claude/settings.json", ".codex/hooks.json")
STOP_HOOK = "pdh/scripts/pdh-stop-hook.py"
# Checkouts and worktrees without pdh/ (or without python3) must not fail the hook.
STOP_COMMAND = (
    """sh -c 'f="$(git rev-parse --show-toplevel 2>/dev/null)/""" + STOP_HOOK + """"; """
    """[ -f "$f" ] && command -v python3 >/dev/null 2>&1 && exec python3 "$f"; exit 0'"""
)


def invoked_session_helper(command, target):
    project_root = (
        r"(?:\$CLAUDE_PROJECT_DIR|\$\{CLAUDE_PROJECT_DIR\}|\$PWD|\$\{PWD\}|"
        r"\$\(git rev-parse --show-toplevel\)|" + re.escape(str(target)) + ")"
    )
    rooted = re.sub(rf"({project_root}/){SESSION_HELPER}",
                    r"\1pdh/scripts/pdh-session-context.sh", command)
    return re.sub(rf"(^|[\s\"';|&])((?:\./)?){SESSION_HELPER}",
                  r"\1\2pdh/scripts/pdh-session-context.sh", rooted)


def hook_commands(value, path=()):
    if isinstance(value, dict):
        for name, child in value.items():
            if name == "command" and isinstance(child, str):
                yield path[:2] == ("hooks", "SessionStart"), child
            yield from hook_commands(child, (*path, name))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from hook_commands(child, (*path, index))


def migrate_session_hooks(text, target):
    if "pdh-session-hook.sh" not in text and "pdh-session-context.sh" not in text:
        return text
    parsed = list(hook_commands(json.loads(text)))
    commands = [invoked_session_helper(command, target) if session else command
                for session, command in parsed]
    if commands == [command for _, command in parsed]:
        return text
    # Replace just the selected JSON values. Other hook commands and project
    # settings keep their original spelling, escaping and formatting.
    matches = list(COMMAND.finditer(text))
    if [json.loads(match[2]) for match in matches] != [command for _, command in parsed]:
        raise ValueError("cannot identify the SessionStart hook commands")
    for match, (_, old), new in reversed(list(zip(matches, parsed, commands))):
        if old != new:
            text = text[:match.start(2)] + json.dumps(new, ensure_ascii=False) + text[match.end(2):]
    return text


def register_stop_hook(text, name):
    """Add the Stop hook to an engine's hook file and keep everything the project has there."""
    try:
        settings = json.loads(text) if text is not None else {}
        hooks = settings.setdefault("hooks", {})
        groups = hooks.setdefault("Stop", [])
        if any(STOP_HOOK in handler.get("command", "")
               for group in groups for handler in group.get("hooks", [])):
            # Also a command the project rewrote, for example to switch the hook off.
            return text
        groups.append({"hooks": [{"type": "command", "command": STOP_COMMAND, "timeout": 60}]})
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError(f"{name}: cannot add the PDH Stop hook to this JSON ({error})") from error
    indent = re.search(r"^([ \t]+)\S", text or "", re.M)
    return json.dumps(settings, indent=indent[1] if indent else 2, ensure_ascii=False) + "\n"


def without_entry(text, name, entry_gone, notes):
    """Take out what earlier releases added to an instruction file. Every other byte stays."""
    def cut(pattern, keep=lambda match: False):
        # Earlier releases put their entry and one empty line above the project's text.
        return re.sub(rf"\A(?:{pattern})[ \t]*\n\n?|^(?:{pattern})[ \t]*(?:\n|\Z)",
                      lambda match: match[0] if keep(match) else "", text, flags=re.M | re.S)

    def edited(match):
        if hashlib.sha256(match[0].strip().encode()).hexdigest() in RELEASED_BLOCKS:
            return False
        notes.append(f"{name}: the block between the pdh-workflow markers differs from every "
                     "released text and stays; PDH no longer reads it")
        return True

    # PDH-AGENTS.md always goes with the stage distribution. A pdh-flow.md the project
    # rewrote stays, and so does the line that imports it.
    names = "PDH-AGENTS" + ("|pdh-flow" if entry_gone else "")
    text = cut(rf"@(?:\./)?(?:{names})\.md")
    return cut("<!-- pdh-workflow -->\n.*?<!-- /pdh-workflow -->", edited)


def expanded(target, source, changed, stack=()):
    """Follow the same Markdown imports as the supported project generator."""
    source = source.resolve()
    if source.name == "CLAUDE.local.md":
        return ""
    if not source.is_relative_to(target) or source in stack:
        raise ValueError(f"invalid or circular project Markdown import: {source.name}")
    text = changed[source] if source in changed else source.read_text()
    lines = []
    for line in text.splitlines(keepends=True):
        match = IMPORT.match(line)
        if match:
            included = expanded(target, source.parent / match[1], changed, (*stack, source))
            lines.append(included)
            if included and not included.endswith("\n"):
                lines.append("\n")
        else:
            lines.append(line)
    return "".join(lines)


def plan_migration(target: Path, entry_gone: bool, shipped=()):
    """Return the files to write (None deletes one) and notes for the person who updates.

    `shipped` names the files the installer itself writes; their labels come with the release.
    """
    target = target.resolve()
    plan = {}
    notes = []
    changed = {}
    claude = target / "CLAUDE.md"
    agents = target / "AGENTS.md"
    generated = (agents.is_file() and not agents.is_symlink()
                 and agents.read_bytes().startswith(GENERATED.encode()))
    for path in (claude, agents):
        # A project that never had PDH's entry keeps both files unread and unwritten.
        if (path.is_symlink() or not path.is_file() or generated and path == agents
                or not PDH_TRACE.search(path.read_bytes())):
            continue
        text = path.read_text()
        if (new := without_entry(text, path.name, entry_gone, notes)) != text:
            changed[path] = new
    if generated and claude in changed:
        # The stage distribution generated AGENTS.md from CLAUDE.md and its imports.
        script = target / "scripts/gen-agents-md.sh"
        # Digest of the generator from the archived stage distribution.
        if script.is_symlink() or hashlib.sha256(script.read_bytes()).hexdigest() != (
            "d12a31476a23b4b45d37899b674468de9afe54e55d5685a1bf0f0433ed08832e"
        ):
            raise ValueError("custom AGENTS generator: update its input and run it before installation")
        old_agents = agents.read_text()
        header, separator, _ = old_agents.partition("\n\n")
        rules = sorted((target / ".claude/rules").glob("*.md"))

        def render(changes):
            return (header + separator + expanded(target, claude, changes)
                    + "".join("\n" + expanded(target, rule, changes) for rule in rules))

        if render({}) != old_agents:
            raise ValueError("AGENTS.md differs from its inputs; run bash scripts/gen-agents-md.sh first")
        if (new := render(changed)) != old_agents:
            changed[agents] = new
    for path, value in changed.items():
        # A file that held nothing but PDH's entry goes away with it, unless the other one is a link to it:
        # that link would be left pointing at nothing.
        other = agents if path == claude else claude
        linked = other.is_symlink() and other.resolve() == path.resolve()
        plan[path.name] = value.encode() if value or generated or linked else None

    # Old stage and earlier shared releases used the project's scripts directory.
    for name in HOOK_FILES:
        path = target / name
        old = path.read_text() if path.is_file() else None
        new = register_stop_hook(migrate_session_hooks(old, target) if old else old, name)
        if new != old:
            plan[name] = new.encode()

    # The records and the project's own checks that still carry a former label, rewritten once. A ticket in a worktree
    # is not here: `pdh.py relabel` rewrites it there.
    for name, text in pdh_relabel.planned(target, skip=set(shipped)).items():
        plan[name] = text.encode()
    return plan, notes
