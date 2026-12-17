#!/usr/bin/env python3
"""Stop hook for Claude Code and Codex CLI: keep the agent going while the next move is its own.

Reads the engine's Stop input on stdin, checks the base branch and asks `pdh.py status` whose turn it is.
Printing nothing lets the agent stop; printing {"decision": "block", "reason": ...}
makes the engine continue with the reason as the next instruction. Both engines
accept that same output, and both pass `session_id` and `last_assistant_message`,
so the two need no separate code path here. Only the transcript they point to
differs: `shell_commands` reads both forms.

Every failure of the hook itself lets the agent stop: a broken hook must never
hold a conversation.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
from pdh_branch import BRANCH_RULE, default_branch

LIMIT = 3  # counted blocks in one chain; the next stop is let through
# A stop this soon after a block continues its chain, whatever `stop_hook_active` says: a loop
# of blocks that the engine does not announce turns faster than this.
CHAIN_WINDOW = 10 * 60  # seconds
# Blocks that wait for a worker are not counted, since one `worker wait` is 150 seconds and a
# worker runs for many of them. A worker that never ends must not hold the conversation forever.
WAIT_LIMIT = 2 * 60 * 60  # seconds since the chain began to wait
STATUS_TIMEOUT = 20  # seconds
WORKTREE_TIMEOUT = 5  # seconds
STALE = 24 * 60 * 60  # seconds before a counter left by a killed session is removed
AGENT_TURN, HUMAN_TURN, WORKER_WAIT, SEVERAL_TICKETS = 0, 10, 11, 13  # `pdh.py status` exit codes
WORKER_MARK = "PDH_WORKER"  # set by `pdh.py worker` in the environment of the CLI it starts
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.M | re.S)
SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", re.S)
OPENED = re.compile(r"<request(?=[\s>])([^>]*)>((?:(?!<request[\s>]).)*?)</request\s*>", re.S)
CLOSED = re.compile(r"<request-close(?=[\s>])([^>]*)>")
ID = re.compile(r'\bid="([^"]+)"')
ACTION = re.compile(r'(?:^|\s)action="([^"]*)"')
# What a session runs when it works on a ticket: `pdh.py`, or the start and the close of one.
PDH_COMMAND = re.compile(r"(?<![\w.-])pdh\.py\b|\bticket\.sh[\s\"',\\]+(?:start|close)\b")
TICKET_NAME = r"[0-9]{6}-[0-9]{6}-[a-z0-9]+(?:-[a-z0-9]+)*"
# Where a command names the ticket it works on: the argument of `ticket.sh start`, and the last part of
# `--ticket-dir`. A name anywhere else in the command, such as in the text it writes, is not a choice.
NAMED = re.compile(r"\bticket\.sh[\s\"',\\]+start[\s\"',\\]+(" + TICKET_NAME + r")(?![\w/.-])"
                   r"|--ticket-dir[=\s\"',\\]+(?:[^\s\"',;&|]*/)?(" + TICKET_NAME + r")/?(?![\w/.-])")
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1[^\n]*\n.*?(?:^\t*\2[ \t]*$|\Z)", re.M | re.S)
# Codex exec can pass a JavaScript string with escaped line endings. An unpaired backslash
# before End Patch distinguishes a newline escape from a literal backslash-n in the patch.
ESCAPED_PATCH = re.compile(
    r"\*\*\* Begin Patch\\(?:r\\)?n.*?(?<!\\)(?:\\\\)*\\(?:r\\)?n\*\*\* End Patch(?=[ \t\r\n\"'`]|\\(?:r\\)?n|$)",
    HEREDOC.flags,
)
# Match the outer block first, even if a patch contains shell text or a here-document contains a patch.
SHELL_DOCUMENT = re.compile(
    HEREDOC.pattern + r"|(?P<patch>\*\*\* Begin Patch\r?\n.*?^\*\*\* End Patch(?=[ \t\r\n\"'`]|$)|"
    + ESCAPED_PATCH.pattern + r")", HEREDOC.flags,
)
CHANGED = re.compile(r"(?:^|[;&|(]|\s)cd[ \t]+[\"']?(/[^\s\"';&|)]*)", re.M)  # an absolute directory that a command enters
SHELL_QUOTED = r"\"(?:\\.|[^\"\\])*\"|'[^']*'"
SHELL_PATH = SHELL_QUOTED + r'''|[^\s"';&|()<>]+'''
# Skip quoted text while looking for an absolute cd at the start of a shell command.
SCOPED_CD = re.compile(r"(?:(?<=\n)|(?<=[;&|(])|^)[ \t]*cd[ \t]+"
                       r"(?P<directory>" + SHELL_PATH + r")|" + SHELL_QUOTED)
ASSIGNED = re.compile(r"(?<![\w$])([A-Za-z_]\w*)=([\"']?)([^\s\"';&|]+)\2(?=[\s;&|]|$)")
# Where a command writes into a ticket's directory: the target of a redirection or of `tee`, and a file that a patch adds or
# updates (Codex CLI's apply_patch). Reading a ticket's files, or text that names one, is not writing into it.
WROTE = re.compile(r"(?:>>?|\btee(?:[ \t]+-a)?)[ \t]*(" + SHELL_QUOTED + r'''|[^\s"';&|<>]+)''')
PATCHED = re.compile(r"\*\*\* (?:Add|Update) File: ([^\r\n\\]+)")
TICKET_FILE = re.compile(r"(?:^|/)tickets/(" + TICKET_NAME + r")/")
LEGACY_WROTE = re.compile(r"(?:>|\btee(?:[ \t]+-a)?)[ \t]*[\"']?(?:[^\s\"';&|<>]*/)?tickets/(" + TICKET_NAME + r")/")
LEGACY_PATCHED = re.compile(r"\*\*\* (?:Add|Update) File: (?:[^\s\"'\\]*/)?tickets/(" + TICKET_NAME + r")/")
EDITORS = ("Write", "Edit", "MultiEdit", "NotebookEdit")  # Claude Code's tools that write a file
CLOSING = re.compile(r"\bticket\.sh[\s\"',\\]+close\b")
CLOSE = "./ticket.sh close"  # stands for the ticket that the session closed, whichever it was
CODEX_CALLS = ("function_call", "custom_tool_call", "local_shell_call")
CODEX_SHELL = re.compile(r"shell|exec")  # shell, shell_command, exec_command, exec; not apply_patch or send_message
CANDIDATE = re.compile(r"^candidate: (\S+)(?: worktree=(.+))?$", re.M)


# Lex only enough JavaScript to find literal calls and skip other property values.
# Quoted strings can contain CR or LF only in a backslash continuation.
JS_TOKEN = re.compile(
    r"""(?P<trivia>[\s\ufeff]+|//[^\r\n\u2028\u2029]*|/\*.*?(?:\*/|\Z))"""
    r"""|"(?:\\(?:\r\n|.)|[^"\\\r\n])*"|'(?:\\(?:\r\n|.)|[^'\\\r\n])*'|[\w$]+|\+\+|--|.""", re.S
)
JS_TEMPLATE_PART = re.compile(r"(?:\\(?:\r\n|.)|[^\\$\x60]|\$(?!\{))*(\x60|\$\{)", re.S)
JS_REGEXP = re.compile(r"/(?:\\[^\r\n]|\[(?:\\[^\r\n]|[^\]\\\r\n])*\]|[^/\\[\r\n])+/[\w$]*")
JS_REGEXP_AFTER = set("([{,:;=!?~&|^+-*%<>")
JS_REGEXP_AFTER_KEYWORD = {
    "return", "throw", "case", "yield", "void", "typeof", "delete", "in", "instanceof", "else", "do", "await",
}
JS_CONTROL_HEAD = {"if", "for", "while", "with"}
JS_ESCAPE = re.compile(r"\\(\r\n|x[0-9a-fA-F]{2}|u(?:[0-9a-fA-F]{4}|\{[0-9a-fA-F]+\})|[0-3][0-7]{1,2}|[4-7][0-7]|.)", re.S)
JS_ESCAPES = {"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v"}
JS_CLOSERS = {"(": ")", "[": "]", "{": "}"}


def open_requests(message):
    """The ids of the <request> blocks in the reply that still wait for an answer.

    Outside of code, a request with an id, an end tag and a body counts unless the same reply
    closes or cancels it.
    """
    prose = SPAN.sub("\0", FENCE.sub("\0", message))
    closed = {match[1] for attrs in CLOSED.findall(prose) if (match := ID.search(attrs))}
    waiting = set()
    for attrs, body in OPENED.findall(prose):
        if not (number := ID.search(attrs)):
            continue
        action = ACTION.search(attrs)
        if action and action[1] in ("close", "cancel"):
            closed.add(number[1])
        elif body.strip():
            waiting.add(number[1])
    return waiting - closed


RECORDED = re.compile(r"^## (Q[1-9][0-9]*) (open|updated|closed|cancelled) \| ", re.M)


def product_root(event):
    cwd = event.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and os.path.isdir(cwd) else Path.cwd()
    return next((base for base in (start, *start.parents) if (base / "pdh/scripts/pdh.py").is_file()),
                Path(__file__).resolve().parents[2])


def record_root(event, output):
    """The checkout that holds the ticket's records: a status that was run in the worktree of the started ticket says so."""
    moved = MOVED.search(output)
    return Path(moved[1]) if moved else product_root(event)


def recorded_requests(root, output):
    """The requests that the ticket's record holds open, or None when this checkout has no such ticket to record into."""
    ticket = re.match(r"pdh-status: ticket=(\S+)", output)
    directory = root / "tickets" / ticket[1] if ticket else None
    if directory is None or not directory.is_dir():
        return None
    try:
        text = (directory / "requests.md").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return set()
    state = {}
    for number, mark in RECORDED.findall(text):
        state[number] = mark
    return {number for number, mark in state.items() if mark in ("open", "updated")}


ASKED = re.compile(r"^asked: (open|none)\b", re.M)  # what `status` says the record holds of the human's turn
MOVED = re.compile(r"^moved-worktree: (.+)$", re.M)  # `status` names the worktree of the started ticket where it ran



def js_tokens(source, substitutions, literal_text, start=0):
    """Yield (text, start, end) for tokens and record string and template text spans."""
    previous = control_head = ""
    parens = []
    regexp_allowed = True
    while start < len(source):
        match = JS_TOKEN.match(source, start)
        end = match.end()
        if match["trivia"]:
            start = end
            continue
        token = match[0]
        if token == "\x60":
            end = js_template_end(source, substitutions, literal_text, end)
        elif len(token) > 1 and token.startswith(('"', "'")):
            literal_text.append((start, end))
        elif token == "/" and regexp_allowed:
            regexp = JS_REGEXP.match(source, start)
            if regexp:
                end = regexp.end()

        # Parentheses in a condition can themselves contain calls and expressions.
        closes_control = False
        if token == "(":
            parens.append(control_head)
        elif token == ")" and parens:
            closes_control = bool(parens.pop())

        # `of` can also be an identifier. Check for a left operand inside a for head.
        for_of = (
            token == "of" and not regexp_allowed and previous not in {"const", "let", "var", "++", "--"}
            and bool(parens) and parens[-1] == "for"
        )
        regexp_allowed = closes_control or token in JS_REGEXP_AFTER or (
            previous != "." and (token in JS_REGEXP_AFTER_KEYWORD or for_of)
        )
        if token != "await" or control_head != "for":
            control_head = token if previous != "." and token in JS_CONTROL_HEAD else ""
        previous = source[start:end]
        yield previous, start, end
        start = end


def js_template_end(source, substitutions, literal_text, start):
    # A substitution can contain nested objects, strings, and templates.
    # Keep its tokens separate so the enclosing template still counts as one value.
    while part := JS_TEMPLATE_PART.match(source, start):
        literal_text.append((start, part.start(1)))
        if part[1] == "\x60":
            return part.end()
        depth = 0
        tokens = []
        for token, offset, end in js_tokens(source, substitutions, literal_text, part.end()):
            if token == "}" and depth == 0:
                substitutions.append(tokens)
                start = end
                break
            tokens.append((token, offset, end))
            depth += (token == "{") - (token == "}")
        else:
            return len(source)
    literal_text.append((start, len(source)))
    return len(source)


def js_string(token):
    """Decode one quoted literal, returning None for an expression or invalid escape."""
    if len(token) < 2 or token[0] not in "\"'\x60" or token[-1] != token[0]:
        return None
    template = token[0] == "\x60"
    if template:
        part = JS_TEMPLATE_PART.fullmatch(token, 1)
        if not part or part[1] != "\x60":
            return None
    body = token[1:-1]
    if template:
        body = body.replace("\r\n", "\n").replace("\r", "\n")

    def unescape(match):
        escape = match[1]
        if escape in ("\r\n", "\n", "\r", "\u2028", "\u2029"):
            return ""
        if escape[0] in "xu":
            return chr(int(escape[1:].strip("{}"), 16))
        if escape[0] in "01234567":
            if template and (escape != "0" or body[match.end():match.end() + 1].isdigit()):
                raise ValueError("octal escape in a template")
            return chr(int(escape, 8))
        return JS_ESCAPES.get(escape, escape)

    try:
        decoded = JS_ESCAPE.sub(unescape, body)
        # JavaScript stores surrogate pairs as two code units.
        return decoded.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "surrogatepass")
    except ValueError:
        return None


def js_command_arguments(tokens, start):
    """Read cmd/workdir from a call's object literal, skipping nested property values."""
    arguments = {}
    closers = []
    field = start
    for index in range(start, len(tokens)):
        token = tokens[index][0]
        if not closers and token in (",", "}"):
            key = tokens[field][0]
            if key in ("'cmd'", "'workdir'"):
                return None
            if key in ("cmd", '"cmd"', "workdir", '"workdir"'):
                if index - field != 3 or tokens[field + 1][0] != ":":
                    return None
                value = js_string(tokens[field + 2][0])
                if value is None:
                    return None
                arguments[key.strip('"')] = value
            field = index + 1
            if token == "}":
                close = index + 1
                if close < len(tokens) and tokens[close][0] == ",":
                    close += 1
                if "cmd" in arguments and close < len(tokens) and tokens[close][0] == ")":
                    return arguments, tokens[close][2]
                return None
        elif token in JS_CLOSERS:
            closers.append(JS_CLOSERS[token])
        elif token in JS_CLOSERS.values():
            if not closers or token != closers.pop():
                return None
    return None


def command_at(command, workdir):
    return f"cd {shlex.quote(workdir)} && {command}" if isinstance(workdir, str) else command


def js_command_calls(tokens):
    for index, (token, start, _) in enumerate(tokens):
        if token != "tools" or (index and tokens[index - 1][0] == "."):
            continue
        if [token[0] for token in tokens[index + 1:index + 5]] != [".", "exec_command", "(", "{"]:
            continue
        call = js_command_arguments(tokens, index + 5)
        if call is not None:
            arguments, call_end = call
            yield start, call_end, command_at(arguments["cmd"], arguments.get("workdir"))


def mask_js_shifts(source, literal_text):
    """Keep shell here-document detection in string and template text only."""
    parts = []
    end = 0
    for start, literal_end in literal_text:
        parts.append(source[end:start].replace("<<", "  "))
        parts.append(source[start:literal_end])
        end = literal_end
    parts.append(source[end:].replace("<<", "  "))
    return "".join(parts)


def exec_commands(source):
    """Separate literal shell calls from the text that the exec heuristic already reads."""
    if "exec_command" not in source and "<<" not in source:
        yield source
        return
    substitutions = []
    literal_text = []
    try:
        tokens = list(js_tokens(source, substitutions, literal_text))
    except RecursionError:
        yield source
        return
    calls = [call for group in (tokens, *substitutions) for call in js_command_calls(group)]
    if "<<" in source:
        # Keep offsets and line endings for masking the extracted calls below.
        source = mask_js_shifts(source, literal_text)
    rest = []
    end = 0
    for start, call_end, command in sorted(calls):
        yield command
        if start >= end:
            rest.append(source[end:start])
            rest.append(re.sub(r"[^\r\n]", " ", source[start:call_end]))
            end = call_end
    rest.append(source[end:])
    yield "".join(rest)


def shell_commands(entry):
    """The shell commands that one transcript line records the agent as running."""
    if not isinstance(entry, dict):
        return
    if entry.get("type") == "assistant":  # Claude Code
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Bash":
                command = block.get("input")
                yield str(command.get("command", "")) if isinstance(command, dict) else ""
    elif entry.get("type") == "response_item":  # Codex CLI
        item = entry.get("payload")
        if isinstance(item, dict) and item.get("type") in CODEX_CALLS and (
                item["type"] == "local_shell_call" or CODEX_SHELL.search(str(item.get("name")))):
            if item["type"] == "custom_tool_call" and item.get("name") == "exec" and isinstance(item.get("input"), str):
                yield from exec_commands(item["input"])
                return
            try:
                arguments = json.loads(item.get("arguments") or "null")
            except (TypeError, ValueError):
                arguments = None
            # The command of exec_command and shell, decoded, so that a here-document in it keeps its lines.
            command = arguments.get("cmd", arguments.get("command")) if isinstance(arguments, dict) else None
            if isinstance(command, list):
                command = " ".join(map(str, command))
            yield command_at(command, arguments.get("workdir")) if isinstance(command, str) else \
                " ".join(str(item[key]) for key in ("arguments", "input", "action") if key in item)


def edits(entry):
    """What one transcript line records the agent as writing with a tool other than the shell, in the form of a patch."""
    if entry.get("type") == "assistant":  # Claude Code
        message = entry.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else ():
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in EDITORS \
                    and isinstance(block.get("input"), dict):
                yield f"*** Update File: {block['input'].get('file_path') or block['input'].get('notebook_path')}"
    elif entry.get("type") == "response_item" and isinstance(entry.get("payload"), dict) \
            and entry["payload"].get("name") == "apply_patch":  # Codex CLI
        yield str(entry["payload"].get("input") or entry["payload"].get("arguments") or "")


def variable_expansion(head):
    """Expand variables set in the command's shell text."""
    values = {name: value for name, _, value in ASSIGNED.findall(head)}

    def expand(text):
        return re.sub(r"\$\{?([A-Za-z_]\w*)\}?", lambda match: values.get(match[1], match[0]), text)

    return expand


def worktree_entries(listing):
    """Read NUL-delimited records so worktree paths can contain newlines."""
    for record in listing.split(b"\0\0"):
        fields = record.split(b"\0")
        if fields[0].startswith(b"worktree "):
            place = os.path.realpath(os.fsdecode(fields[0][len(b"worktree "):]))
            branch = next((field[len(b"branch "):] for field in fields if field.startswith(b"branch ")), None)
            yield place, branch


def allowed_base_path(path):
    return path.startswith(b"tickets/") or path in (b"product-brief.md", b".pdh-config.json")


def unpublished_commits(log):
    """Read commits and their status/path pairs from one NUL-delimited log."""
    # An empty field marks the start of a commit header, outside status/path pairs.
    fields = iter(log.split(b"\0"))
    commits = []
    for field in fields:
        if not field:
            sha = next(fields, b"")
            if not sha:
                break
            files = []
            commits.append((sha, next(fields), files))
        else:
            files.append((field.lstrip(b"\n"), next(fields)))
    for sha, subject, files in commits:
        if any(path == b".pdh-install.lock" or
               (status == b"A" and re.fullmatch(rb"tickets/done/[^/]+/ticket\.md", path))
               for status, path in files):
            continue
        if any(not allowed_base_path(path) for _, path in files):
            yield f"{sha.decode('ascii')} {subject.decode('utf-8', 'replace')}"


def listed(items):
    lines = [f"- {item}" for item in items[:20]]
    if len(items) > 20:
        lines.append(f"ほか {len(items) - 20} 件")
    return "\n".join(lines)


def base_branch_reason(root, worktrees, git):
    ref = os.fsencode(f"refs/heads/{default_branch(root)}")
    sections = []
    for place, branch in worktrees:
        if branch != ref:
            continue
        # Report both paths of a rename as deletion and addition.
        status = git(place, "status", "--porcelain", "-z", "--untracked-files=all", "--no-renames")
        paths = [entry[3:] for entry in status.split(b"\0") if entry]
        if b".pdh-install.lock" in paths:
            continue
        changed = [path.decode("utf-8", "backslashreplace") for path in paths if not allowed_base_path(path)]
        if changed:
            sections.append(f"作業ツリー {place} の変更\n{listed(changed)}")
    if sections:
        sections.append("この会話が変えたものなら、戻すか、チケットを作って合意のうえ "
                        "`./ticket.sh start` で作ったブランチへ移してください。"
                        "この会話が変えたものでなければ戻さずに人に知らせてください。")

    refs = dict(line.split(b"\0", 1) for line in
                git(root, "for-each-ref", "--format=%(refname)%00%(upstream)").splitlines())
    if ref in refs and any(name.startswith(b"refs/remotes/") for name in refs):
        upstream = refs[ref]
        excluded = [os.fsdecode(upstream)] if upstream in refs else ["--remotes"]
        log = git(root, "log", "--root", "--no-merges", "--no-renames", "--no-notes",
                  "--no-show-signature", "--no-color", "--encoding=UTF-8",
                  "--name-status", "-z", "--format=%x00%h%x00%s", os.fsdecode(ref), "--not", *excluded, "--")
        commits = list(unpublished_commits(log))
        if commits:
            sections.append(f"push していない commit\n{listed(commits)}")
            sections.append("commit を消さず push もせずに人に知らせてください。")
    if sections:
        return "\n\n".join(["PDH: ベースのブランチに変更があります。", *sections, BRANCH_RULE])
    return None


def inspect_base_branch(root):
    """Share one deadline across Git calls and reuse the worktree list for transcript checks."""
    deadline = time.monotonic() + WORKTREE_TIMEOUT

    def git(place, *args):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, WORKTREE_TIMEOUT)
        return subprocess.run(
            ["git", *args], cwd=place, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},
            check=True, timeout=remaining,
        ).stdout

    roots = None
    try:
        worktrees = list(worktree_entries(git(root, "worktree", "list", "--porcelain", "-z")))
        roots = (os.path.realpath(root), *(place for place, _ in worktrees))
        reason = base_branch_reason(root, worktrees, git)
        if time.monotonic() < deadline:
            return roots, reason
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return roots, None


def inside(place, roots):
    return any(os.path.commonpath((place, root)) == root for root in roots)


def unquote(path):
    return path[1:-1] if path[:1] in ("'", '"') else path


def written_tickets(paths, roots, local=True):
    """An absolute target takes precedence over the command's current directory."""
    names = set()
    for path in paths:
        if match := TICKET_FILE.search(path):
            in_product = inside(os.path.realpath(path), roots) if os.path.isabs(path) else local
            if in_product:
                names.add(match[1])
    return names


def command_parts(head, expand):
    """Yield the bounds of each section of shell text and the absolute cd that applies to it."""
    start, place = 0, None
    for match in SCOPED_CD.finditer(head):
        if match["directory"] is not None:
            target = unquote(expand(match["directory"]))
            if os.path.isabs(target):
                yield start, match.start(), place
                start, place = match.end(), os.path.realpath(target)
    yield start, len(head), place


def shell_text(command):
    """Mask here-document and patch bodies without shifting offsets, and save each body at its opener."""
    bodies = []

    def mask_body(opener, body):
        bodies.append((opener, body))
        return re.sub(r"[^\n]", " ", body)

    def mask(match):
        if match["patch"] is not None:
            return mask_body(match.start(), match["patch"])
        header, newline, body = match[0].partition("\n")
        masked_body = mask_body(match.start(), body)
        # A JS here-document opener and a later apply_patch call can share one physical line.
        header = ESCAPED_PATCH.sub(lambda patch: mask_body(match.start() + patch.start(), patch[0]), header)
        return header + newline + masked_body

    return SHELL_DOCUMENT.sub(mask, command), bodies


def command_tickets(command, roots):
    """Return the PDH command's ticket names (None without a PDH command) and the tickets written."""
    if roots is None:
        # Without the Git inventory, keep the previous command-wide treatment of names and cd.
        head = HEREDOC.sub(lambda match: match[0].split("\n", 1)[0] + "\n", command)
        head = variable_expansion(head)(head)
        names = None
        if PDH_COMMAND.search(command):
            names = {first or second for first, second in NAMED.findall(head)}
            names.update(os.path.realpath(place) for place in CHANGED.findall(head))
            if CLOSING.search(head):
                names.add(CLOSE)
        return names, set(LEGACY_WROTE.findall(head)) | set(LEGACY_PATCHED.findall(command))
    head, bodies = shell_text(command)
    expand = variable_expansion(head)
    names = {CLOSE} if CLOSING.search(expand(head)) else None
    wrote = set()
    for start, end, place in command_parts(head, expand):
        local = place is None or inside(place, roots)
        shell = head[start:end]
        part = expand(shell)
        documents = [body for opener, body in bodies if start <= opener < end]
        if local and (PDH_COMMAND.search(part) or any(PDH_COMMAND.search(body) for body in documents)):
            if names is None:
                names = set()
            names.update(first or second for first, second in NAMED.findall(part))
            if place is not None:
                names.add(place)
        wrote |= written_tickets(map(unquote, WROTE.findall(part)), roots, local)
        for text in (shell, *documents):
            wrote |= written_tickets(PATCHED.findall(text), roots, local)
    return names, wrote


def session_tickets(transcript, roots):
    """Tickets that this session touched; None when it ran no PDH command.

    A PDH command touches the ticket it names as the one it works on, and the close of one touches the session's own
    ticket, whichever it was. Any command or editing tool touches the tickets whose files it writes. Only operations
    inside this checkout or one of its Git worktrees count, apart from close. A transcript that
    is absent or cannot be read tells nothing, and the session is taken to have run one: an empty set. Only lines that
    name a command or a ticket are parsed, so a transcript of a gigabyte takes a few seconds.
    """
    names, wrote = None, set()
    if not isinstance(transcript, str) or not transcript:
        return set()
    try:
        with open(transcript, "rb") as lines:
            for line in lines:
                if b"pdh.py" not in line and b"ticket.sh" not in line and b"tickets/" not in line:
                    continue
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue  # cut short while the engine was writing it
                if not isinstance(entry, dict):
                    continue
                for command in shell_commands(entry):
                    named, written = command_tickets(command, roots)
                    if named is not None:
                        names = (names or set()) | named
                    wrote |= written
                for patch in edits(entry):
                    if roots is None:
                        wrote.update(LEGACY_PATCHED.findall(patch))
                    else:
                        wrote |= written_tickets(PATCHED.findall(patch), roots)
    except OSError:
        return set()
    return names if names is None else names | wrote


def touched(names, work=None, place=None):
    """Whether the session touched the ticket `work` (by its name, or by the worktree `place` it entered); without one,
    whether it touched any ticket at all. A directory that it only entered is not a ticket it touched."""
    if work is None:
        return any(not os.path.isabs(name) for name in names)
    return Path(work).name in names or bool(place) and os.path.realpath(place) in names


def linked():
    """Whether the checkout that `status` examines links to its ticket: then `status` reports that ticket and not one it
    found by looking through tickets/."""
    link = Path(__file__).resolve().parents[2] / "current-ticket"
    return link.is_symlink() and link.resolve().is_dir()


def counter_path(session):
    """Per-user file that holds how many times this session's current chain was blocked."""
    if not isinstance(session, str) or not session:
        return None
    directory = Path(tempfile.gettempdir()) / f"pdh-stop-hook-{os.getuid()}"
    try:
        directory.mkdir(mode=0o700, exist_ok=True)
        if directory.is_symlink() or directory.lstat().st_uid != os.getuid():
            return None
        now = time.time()
        for old in directory.iterdir():
            if now - old.lstat().st_mtime > STALE:
                old.unlink(missing_ok=True)
    except OSError:
        return None
    return directory / hashlib.sha256(session.encode()).hexdigest()


def forget(path):
    if path is not None:
        path.unlink(missing_ok=True)


def chain(path, active):
    """What the chain of blocks that this stop continues has done so far: {} when the stop
    starts a new chain, None when the chain cannot be counted."""
    try:
        recent = time.time() - path.stat().st_mtime <= CHAIN_WINDOW
    except (AttributeError, OSError):
        # No session id, an unwritable directory, or another hook that continued the turn.
        return None if active else {}
    if not active and not recent:
        return {}
    try:
        state = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(state, dict) or not isinstance(state.get("blocked", 0), int) \
            or not isinstance(state.get("waiting", 0), (int, float)):
        return None
    return state


def status(cwd, *arguments, script=None):
    script = script or Path(__file__).resolve().parent / "pdh.py"
    if not script.is_file():
        return None, ""
    try:
        # Its own session, so that a status that takes too long is stopped together with what it started
        # (the gate it runs holds the ticket's lock until it ends).
        process = subprocess.Popen(
            [sys.executable, str(script), "status", *arguments], cwd=cwd, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True,
        )
    except OSError:
        return None, ""
    try:
        output = process.communicate(timeout=STATUS_TIMEOUT)[0]
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            process.kill()
        process.communicate()
        return None, ""
    except (OSError, subprocess.SubprocessError):
        return None, ""
    return process.returncode, output.strip()


def chosen(output, names, cwd):
    """The status of the one candidate that this session touched, when `status` could not choose, and the worktree it
    was asked in (None when it was asked here). No status when the session touched other tickets and none of these."""
    mine = [match for match in CANDIDATE.finditer(output) if touched(names, *match.groups())]
    if not mine and touched(names):
        return None, output, None
    if len(mine) != 1:
        return SEVERAL_TICKETS, output, None
    work, place = mine[0].groups()
    if place:
        # `pdh.py` examines the checkout it lies in, so the worktree's own copy is asked.
        code, output = status(place, script=Path(place) / "pdh/scripts/pdh.py")
        where = f"その worktree {place} で"
    else:
        code, output = status(cwd, "--ticket-dir", work)
        where = "`--ticket-dir` を付けて"
    return code, (f"{output}\nnote: 閉じていないチケットが複数あるので、この会話のコマンドが指定したか書き込んだ {work} を"
                  f"{where}調べた。next: のコマンドも同じ場所・同じ指定で実行する"), (Path(place) if place else None)


def decide(event):
    """Return the reason to keep going, or None to let the agent stop."""
    # 1. Subagents answer to the agent that started them, not to the ticket. So does a worker
    #    that `pdh.py worker` started: it runs the same CLI in the same product, and holding it
    #    would have it wait for its own end.
    if event.get("agent_id") or event.get("hook_event_name") == "SubagentStop" or os.environ.get(WORKER_MARK):
        return None
    # Claude Code resumes the agent when its background subagent finishes. Keep the stop records intact.
    background_tasks = event.get("background_tasks")
    if isinstance(background_tasks, list) and any(
        isinstance(task, dict) and task.get("type") == "subagent" and task.get("status") == "running"
        for task in background_tasks
    ):
        return None
    path = counter_path(event.get("session_id"))
    roots, base_reason = inspect_base_branch(product_root(event))
    # 4. Without a count, only the engine's word ends a chain of blocks. An engine that gives
    #    neither would be held at every stop.
    state = chain(path, event.get("stop_hook_active"))
    if state is None or (path is None and "stop_hook_active" not in event):
        forget(path)
        return None

    def hold(reason):
        # Every hold leaves the state, so that the stop after it is still counted as part of the chain.
        try:
            path.write_text(json.dumps(state))
        except (AttributeError, OSError):
            pass  # The next stop of this chain cannot read the count and is let through.
        return reason

    if base_reason:
        blocked = state.get("blocked", 0)
        if blocked >= LIMIT:
            forget(path)
            return None
        state["blocked"] = blocked + 1
        return hold(base_reason)

    # A conversation about something else is not held for a ticket it never touched.
    names = session_tickets(event.get("transcript_path"), roots)
    if names is None:
        forget(path)
        return None
    message = event.get("last_assistant_message")
    asked = open_requests(message) if isinstance(message, str) else set()

    # 5. Only an answer in the agreed form holds the agent.
    cwd = event.get("cwd")
    cwd = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None
    code, output = status(cwd)
    place = None
    if code == SEVERAL_TICKETS and names:
        code, output, place = chosen(output, names, cwd)
    elif code in (AGENT_TURN, HUMAN_TURN, WORKER_WAIT) and touched(names) and not linked():
        # `status` found its ticket by looking through tickets/: a ticket left before its agreement, say, or the one
        # left open after this session closed its own. It is not this session's unless the session touched it.
        found, moved = re.match(r"pdh-status: ticket=(\S+)", output), MOVED.search(output)
        if not (found and touched(names, found[1], moved and moved[1])):
            forget(path)
            return None
    if code == SEVERAL_TICKETS and output.startswith("pdh-status:"):
        # Neither `status` nor this session's commands choose a ticket: asked once in the session which one it works on,
        # whatever the chain. A ticket named by a command from then on is examined by `chosen` at the next stop.
        picked = path.with_name(path.name + ".picked") if path is not None else None
        try:
            if picked is None or picked.exists():
                if picked is not None:
                    picked.touch()  # kept while the session goes on, apart from the counter of the chain
                forget(path)
                return None
            picked.write_text("")
        except OSError:
            forget(path)
            return None
        return hold("PDH: 閉じていないチケットが複数あり、この会話がどのチケットの作業をしているかを決められません。"
                    f"`pdh.py status` の出力:\n\n{output}\n\n"
                    "チケットの作業をしているなら、上の `next:` のとおりに作業中のチケットを指定して `pdh.py status` を実行し、"
                    "どのチケットかを示してください（worktree= があるチケットは、その worktree で実行します）。"
                    "次に返答を終えるときから、そのチケットを調べます。"
                    "チケットの作業でなければ、このまま返答を終えてかまいません（この会話でこの確認をするのは1回だけです）。")
    if code not in (AGENT_TURN, HUMAN_TURN, WORKER_WAIT) or not output.startswith("pdh-status:"):
        forget(path)
        return None
    # Read requests where status examined the ticket.
    root = place or record_root(event, output)
    told = ASKED.search(output)
    told = told[1] if told else None
    if code == HUMAN_TURN and told == "open":
        # The record says that the human is asked and has not answered: there is nothing more to put before stopping.
        forget(path)
        return None
    if asked:
        # The reply asks somebody. With the request in the ticket's record the next conversation can read it,
        # so a request the record does not hold is sent back once to be recorded.
        recorded = recorded_requests(root, output)
        if recorded is None or asked & recorded:
            forget(path)
            return None
        if not state.get("unrecorded"):
            state["unrecorded"] = True
            return hold("PDH: この返答の `<request>` の番号（" + "、".join(sorted(asked)) + "）は、チケットの記録に開いている依頼としてありません。"
                        "`python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で番号を取り、返された `<request>` を"
                        "会話に出してください。記録に残すと、次の会話でも質問と返事を読めます。")
        # Asked for once and not recorded: the request does not count, and the turn is judged as without it.
    now = time.time()
    if code == HUMAN_TURN:
        # 6. The human's turn, and nobody was asked: said once, then the stop is let through.
        if state.get("asked"):
            forget(path)
            return None
        state["asked"] = True
        title = "止まる前に、人に聞くことを書いてください"
        advice = ("次は人の番ですが、この返答には閉じていない `<request>` がありません。"
                  "上の `next:` が求める人の返事を、`python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で番号を取り、"
                  "返された `<request>` を会話に出して聞いてから止まってください。返事を受けたら `pdh.py request close <番号>` で残します。")
    elif code == WORKER_WAIT:
        # 7. Waiting for a worker is limited by time, not by the count.
        if now - state.setdefault("waiting", now) > WAIT_LIMIT:
            forget(path)
            return None
        title = "まだ止まれません（worker の終了待ち）"
        advice = ("worker の終了を待っています。worker が終わるまで待ち、結果を受け取ってから続けてください。"
                  "待つあいだに人の判断が要ることは `pdh.py request open` で聞いてください。")
    else:
        # 8. The agent's own turn, at most LIMIT times in a row.
        blocked = state.get("blocked", 0)
        if blocked >= LIMIT:
            forget(path)
            return None
        state["blocked"] = blocked + 1
        title = f"まだ止まれません（{blocked + 1}/{LIMIT} 回目）"
        advice = ("次は agent の番です。この製品で返答を終えてよいのは、`status` が人の番を返したときだけです。"
                  "聞かれたことに答えたうえで、上の `next:` の作業を続けてください。続けるべきでない・続けられないなら、黙って終えず、"
                  "`python3 pdh/scripts/pdh.py request open` で人に聞きます（人の番になり、返答を終えられます）。")
        if blocked + 1 == LIMIT:
            advice += "これ以上は止めません。続けないなら、`pdh.py request open` で理由を人に伝えてください。"
    if code != WORKER_WAIT:
        state.pop("waiting", None)  # the next wait starts its own clock
    return hold(f"PDH: {title}。`pdh.py status` の出力:\n\n{output}\n\n{advice}")


def main():
    try:
        event = json.load(sys.stdin)
        reason = decide(event) if isinstance(event, dict) else None
    except Exception:  # noqa: BLE001 - see the module docstring
        reason = None
    if reason:
        json.dump({"decision": "block", "reason": reason}, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
