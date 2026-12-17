"""Update a project's instructions, register PDH's hooks, and rewrite former record labels."""
from pathlib import Path
import hashlib
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
sys.dont_write_bytecode = True
from pdh_branch import BRANCH_RULE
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
READ_BRIEF = "作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。"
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
COMPACT_HOOK = "pdh/scripts/pdh-compact-hook.sh"
COMPACT_COMMAND = (
    """sh -c 'root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0; """
    """while [ -n "$root" ]; do """
    f"""f="$root/{COMPACT_HOOK}"; """
    """[ -f "$f" ] && exec sh "$f"; """
    """root="$(git -C "$root" rev-parse --show-superproject-working-tree 2>/dev/null)" || exit 0; """
    """done; exit 0'"""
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


def register_hook(text, name, event, script, group, label):
    """Add a hook group while keeping the project's settings and any existing command for the script."""
    try:
        settings = json.loads(text) if text is not None else {}
        hooks = settings.setdefault("hooks", {})
        groups = hooks.setdefault(event, [])
        if any(script in handler.get("command", "")
               for existing in groups for handler in existing.get("hooks", [])):
            # Also a command the project rewrote, for example to switch the hook off.
            return text
        groups.append(group)
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError(f"{name}: cannot add the PDH {label} hook to this JSON ({error})") from error
    indent = re.search(r"^([ \t]+)\S", text or "", re.M)
    return json.dumps(settings, indent=indent[1] if indent else 2, ensure_ascii=False) + "\n"


def without_entry(text, name, entry_gone, notes):
    """Take out what earlier releases added to an instruction file. Every other byte stays."""
    def cut(pattern, keep=lambda match: False):
        # Earlier releases put their entry and one empty line above the project's text.
        return re.sub(rf"\A(?:{pattern})[ \t]*\r?\n(?:\r?\n)?|^(?:{pattern})[ \t]*(?:\r?\n|\Z)",
                      lambda match: match[0] if keep(match) else "", text, flags=re.M | re.S)

    def edited(match):
        block = match[0].strip().replace("\r\n", "\n")
        if hashlib.sha256(block.encode("utf-8", "surrogateescape")).hexdigest() in RELEASED_BLOCKS:
            return False
        notes.append(f"{name}: the block between the pdh-workflow markers differs from every "
                     "released text and stays; PDH no longer reads it")
        return True

    # PDH-AGENTS.md always goes with the stage distribution. A pdh-flow.md the project
    # rewrote stays, and so does the line that imports it.
    names = "PDH-AGENTS" + ("|pdh-flow" if entry_gone else "")
    text = cut(rf"@(?:\./)?(?:{names})\.md")
    return cut("<!-- pdh-workflow -->\r?\n.*?<!-- /pdh-workflow -->", edited)


def with_instructions(text):
    lines = text.splitlines()
    missing = [line for line in (READ_BRIEF, BRANCH_RULE) if line not in lines]
    if not missing:
        return text
    newline = "\r\n" if "\r\n" in text else "\n"
    separator = newline if text and not text.endswith("\n") else ""
    return text + separator + newline.join(missing) + newline


def instruction_link_error(entry, destination, reason):
    return ValueError(f"{entry.name} -> {destination}: {reason}. "
                      f"Add this line to the target or point the link inside the project "
                      f"at a regular file: {READ_BRIEF}")


def expanded(target, source, changed, stack=()):
    """Follow the same Markdown imports as the supported project generator."""
    if source.name == "CLAUDE.local.md":
        return ""
    source = source.resolve()
    if source.name == "CLAUDE.local.md":
        return ""
    if not source.is_relative_to(target) or source in stack:
        raise ValueError(f"invalid or circular project Markdown import: {source.name}")
    if not source.is_file():
        raise ValueError(f"expected a regular project Markdown file: {source.name}")
    text = changed[source] if source in changed else source.read_bytes().decode("utf-8")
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


def is_stage_generator(target):
    script = target / "scripts/gen-agents-md.sh"
    # Digest of the generator from the archived stage distribution.
    return (not script.is_symlink() and script.is_file() and hashlib.sha256(script.read_bytes()).hexdigest()
            == "d12a31476a23b4b45d37899b674468de9afe54e55d5685a1bf0f0433ed08832e")


def regenerate_stage_agents(target, claude, old_agents, new_claude, *, removing_entry):
    if removing_entry and not is_stage_generator(target):
        raise ValueError("custom AGENTS generator: update its input and run it before installation")
    header, separator, _ = old_agents.partition("\n\n")
    rules = sorted((target / ".claude/rules").glob("*.md"))

    def render(changes):
        return (header + separator + expanded(target, claude, changes)
                + "".join("\n" + expanded(target, rule, changes) for rule in rules))

    if render({}) == old_agents:
        new_agents = render({claude: new_claude})
        existing = old_agents.splitlines().count(BRANCH_RULE)
        if existing and new_agents.splitlines().count(BRANCH_RULE) > existing:
            # A project rule already supplied the line to AGENTS.md.
            return render({claude: new_claude.rpartition(BRANCH_RULE)[0]})
        return new_agents

    if removing_entry or is_stage_generator(target):
        try:
            instructions = expanded(target, target / "PDH-AGENTS.md", {})
        except (OSError, ValueError, RuntimeError):
            instructions = ""
        if instructions:
            if not instructions.endswith("\n"):
                instructions += "\n"
            block = re.compile(r"^" + re.escape(instructions), re.M)
            match = block.search(old_agents)
            if match and not block.search(old_agents, match.start() + 1):
                return old_agents[:match.start()] + old_agents[match.end():]
        if not removing_entry:
            return old_agents
    raise ValueError("AGENTS.md differs from its inputs. Run bash scripts/gen-agents-md.sh to regenerate it. "
                     "This will remove lines that exist only in AGENTS.md, including manual additions. "
                     "Use git diff AGENTS.md to review the removed lines, then commit the regenerated file. "
                     "After installing PDH, restore the lines you want to keep in AGENTS.md.")


def plan_migration(target: Path, entry_gone: bool, shipped=()):
    """Return the files to write (None deletes one) and notes for the person who updates.

    `shipped` names the files the installer itself writes; their labels come with the release.
    """
    target = target.resolve()
    plan = {}
    notes = []
    changed = {}
    original = {}
    claude = target / "CLAUDE.md"
    agents = target / "AGENTS.md"
    generated = (agents.is_file() and not agents.is_symlink()
                 and agents.read_bytes().startswith(GENERATED.encode()))
    for entry in (claude, agents):
        linked = entry.is_symlink()
        path = entry
        if linked:
            try:
                path = entry.resolve(strict=True)
            except FileNotFoundError:
                path = entry.resolve()
            except (OSError, RuntimeError) as error:
                raise instruction_link_error(entry, entry.readlink(), str(error)) from error
        if path in original:
            continue

        try:
            regular = path.is_file()
            data = path.read_bytes() if regular else b""
        except OSError as error:
            if linked:
                raise instruction_link_error(entry, path, str(error)) from error
            raise
        text = data.decode("utf-8", "surrogateescape")
        outside = not path.is_relative_to(target)
        if outside or (path.exists() and not regular):
            if linked:
                reason = "target is outside the project" if outside else "target is not a regular file"
                if READ_BRIEF not in text.splitlines():
                    raise instruction_link_error(entry, path, reason)
                if BRANCH_RULE not in text.splitlines():
                    notes.append(f"{entry.name} -> {path}: {reason}. Add this line to the target: {BRANCH_RULE}")
            continue
        original[path] = text
        if path in (claude, agents) and not (generated and path == agents) and PDH_TRACE.search(data):
            changed[path] = without_entry(text, path.name, entry_gone, notes)
    if generated and claude in original:
        claude_without_entry = changed.get(claude, original[claude])
        removing_entry = claude_without_entry != original[claude]
        new_claude = with_instructions(claude_without_entry)
        if new_claude != original[claude]:
            try:
                changed[agents] = regenerate_stage_agents(
                    target, claude, original[agents], new_claude, removing_entry=removing_entry)
            except (OSError, ValueError, RuntimeError):
                # Without an old import in CLAUDE.md, appending the instructions can still proceed
                # when the project manages its generated file differently.
                if removing_entry:
                    raise
                notes.append("AGENTS.md: PDH could not reproduce the project's generator output and appended "
                             "the instructions to both CLAUDE.md and AGENTS.md where they were missing. "
                             "Regenerating with bash scripts/gen-agents-md.sh will remove lines that exist "
                             "only in AGENTS.md, including manual additions. Review the removed lines with "
                             "git diff AGENTS.md before committing.")
    for path, text in original.items():
        new = with_instructions(changed.get(path, text))
        if new != text:
            name = path.relative_to(target).as_posix()
            if name in HOOK_FILES:
                raise ValueError(f"{name}: migration overlaps with a shared file")
            plan[name] = new.encode("utf-8", "surrogateescape")

    # Old stage and earlier shared releases used the project's scripts directory.
    for name in HOOK_FILES:
        path = target / name
        old = path.read_text() if path.is_file() else None
        new = register_hook(
            migrate_session_hooks(old, target) if old else old, name, "Stop", STOP_HOOK,
            {"hooks": [{"type": "command", "command": STOP_COMMAND, "timeout": 60}]}, "Stop",
        )
        if name == ".claude/settings.json":
            new = register_hook(
                new, name, "SessionStart", COMPACT_HOOK,
                {"matcher": "compact", "hooks": [{"type": "command", "command": COMPACT_COMMAND}]}, "compact",
            )
        if new != old:
            plan[name] = new.encode()

    # The records and the project's own checks that still carry a former label, rewritten once. A ticket in a worktree
    # is not here: `pdh.py relabel` rewrites it there.
    for name, text in pdh_relabel.planned(target, skip=set(shipped)).items():
        if name in plan:
            raise ValueError(f"Two updates would write {name}")
        plan[name] = text.encode()
    return plan, notes
