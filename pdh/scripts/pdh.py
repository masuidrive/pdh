#!/usr/bin/env python3
"""Check recorded evidence against the current source."""

import argparse
from contextlib import contextmanager, suppress
import errno
import fcntl
import hashlib
import json
import os
import platform
from pathlib import Path, PurePosixPath
import re
import select
import shlex
import signal
import subprocess
import sys
import termios
from tempfile import NamedTemporaryFile, TemporaryDirectory
import time


sys.dont_write_bytecode = True
from pdh_branch import branch_fields, default_branch, ticket_config as find_ticket_config


class GateError(Exception):
    pass


class ValidationLockTimeout(GateError):
    pass


class InvalidCommit(GateError):
    pass


class OpenACRange(GateError):
    pass


ROOT = Path(__file__).resolve().parents[2]
SHA = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
# Older approvals retain the record format in use when they were committed.
REAGREEMENT_FORMAT = ("変更を提案する根拠", "維持案の得失", "変更案の得失", "人の明示回答")
FIRST_AGREEMENT_FORMAT = ("完全SHA", "人の明示回答")
AC_CHECK_FORMAT = ("AC の原文", "開いて確かめたもの", "結果")
ALTERNATIVES_FORMAT = ("根本の原因", "同じ原因の issue と known-limits の行", "合意の問いに並べる案")
AC_READING_FORMAT = ("読み手が答えた、誰が何をできるようになるか", "読み手の指摘", "処置")
AC_RANGE_MARKER = "など"
SECTIONS = {"counterexample": "判定 | SHA | 操作 | 観察結果 | 処置", "diff-review": "判定 | SHA | 読んだ範囲 | 指摘 | 処置"}
# The verdicts of those lines: the ones that pass, and the ones that send the work back.
PASSING = ("ok", "accepted")
RETURNING = ("needs-fix", "rescope", "unverified")
# What an `accepted` verdict names, in this order, as `impact: … / workaround: … / revisit: …`.
ALLOWED = ("impact", "workaround", "revisit")
ACCEPTED_FORMAT = " / ".join(f"{name}: …" for name in ALLOWED)
SCRIPTS = "pdh/scripts"
CHECKS = "pdh/checks"
PROSE = f"{SCRIPTS}/pdh-prose.txt"
BRIEF = "product-brief.md"
TICKET_NAME_EXCEPTIONS = "tickets/ignore.md"
# decision.json is the record of a check that PDH no longer runs; the tickets that have one keep it.
RECORDS = ("scope.md", "evidence.md", "checklist.md", "suite-pass", "progress.md", "decision.json", "coverage-results.json",
           "workers.json", "requests.md")


# Status and readiness share immutable Git results within the command's process.
# Coverage subprocesses have their own caches.
OBJECT_READS = {}
ANCESTRY = {}


def object_read(args):
    """Recognize the read-only Git arguments PDH uses with complete object IDs."""
    match args:
        case ("show", spec):
            revision, colon, _ = spec.partition(":")
            return bool(colon and SHA.fullmatch(revision))
        case ("rev-parse", "--verify", spec):
            return spec.endswith("^{commit}") and bool(SHA.fullmatch(spec.removesuffix("^{commit}")))
        case (("ls-tree", revision, "--", _)
              | ("ls-tree", "--name-only", revision, "--", _)
              | ("ls-tree", "-r", "--name-only", "-z", revision, "--", _)
              | ("ls-tree", "-r", "-z", "--full-tree", revision)):
            return bool(SHA.fullmatch(revision))
        case ("diff", "--no-renames", "--name-only", "-z", left, right, "--"):
            return bool(SHA.fullmatch(left) and SHA.fullmatch(right))
        case ("diff", "--no-renames", "--diff-filter=A", "--name-only", "-z", left, right, "--", _):
            return bool(SHA.fullmatch(left) and SHA.fullmatch(right))
        case ("merge-base", left, right):
            return bool(SHA.fullmatch(left) and SHA.fullmatch(right))
        case _:
            return False


def git_result(*args, env=None):
    cacheable = env is None and object_read(args)
    if cacheable and args in OBJECT_READS:
        return OBJECT_READS[args]
    result = subprocess.run(
        ["git", "--literal-pathspecs", *args], cwd=ROOT, capture_output=True, check=False, env=env
    )
    if cacheable and result.returncode == 0:
        OBJECT_READS[args] = result
    return result


def git(*args, env=None):
    result = git_result(*args, env=env)
    if result.returncode:
        raise GateError(result.stderr.decode(errors="replace").strip() or f"git {args[0]} failed")
    return result.stdout


def tracked_at(revision, *paths):
    # Tracked capabilities stay in force regardless of where PDH lived at agreement.
    # If both locations exist, use the current namespace for the source.
    for path in paths:
        if git("ls-tree", "--name-only", revision, "--", path):
            return path
    return None


def ancestor(older, newer):
    if not SHA.fullmatch(older):
        raise GateError(f"expected a full commit SHA, got {older!r}")
    try:
        resolved = git("rev-parse", "--verify", f"{older}^{{commit}}").decode().strip()
    except GateError as error:
        raise InvalidCommit(str(error)) from None
    if resolved != older:
        raise InvalidCommit(f"{older} does not identify a full commit SHA")
    key = older, newer
    is_ancestor = ANCESTRY.get(key)
    if is_ancestor is None:
        cacheable = bool(SHA.fullmatch(newer))
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", older, newer], cwd=ROOT, check=False,
            stderr=subprocess.PIPE if cacheable else None,
        )
        is_ancestor = result.returncode == 0
        # Git can warn about a ref with the same name as a full SHA.
        # Preserve its diagnostics and recheck those calls.
        if result.stderr:
            sys.stderr.buffer.write(result.stderr)
            sys.stderr.buffer.flush()
        elif cacheable and result.returncode in (0, 1):
            ANCESTRY[key] = is_ancestor
    if not is_ancestor:
        raise GateError(f"{older} is not an ancestor of {newer}")


def repo_path(value):
    path = PurePosixPath(value)
    if path.is_absolute() or path.as_posix() != value or value == "." or ".." in path.parts:
        raise GateError(f"expected a canonical repository-relative path, got {value!r}")
    return path


def lines(path, *, headings=False):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if re.match(r"^#{1,6} ", line):
            if headings:
                yield number, line
            continue
        if not line.startswith("- ") or not line[2:].strip():
            raise GateError(f"{path.relative_to(ROOT)}:{number}: expected a nonempty '- ' entry")
        yield number, line


def read_ordered_scope(path):
    criteria = [line[2:].strip() for _, line in lines(path)]
    if not criteria:
        raise GateError(f"{path.relative_to(ROOT)}: expected at least one criterion")
    if len(set(criteria)) != len(criteria) or any(" | " in item for item in criteria):
        raise GateError(f"{path.relative_to(ROOT)}: duplicate criterion or reserved ' | ' separator")
    return criteria


def read_scope(path):
    return set(read_ordered_scope(path))


INSTALL_LOCK = ".pdh-install.lock"
VALIDATION_LOCK_WAIT = 60
VALIDATION_DEADLINE = "_PDH_VALIDATION_DEADLINE"  # private handoff to another worktree
CLOSED_TICKET_CHECK = "closed-with-acceptance.sh"
CLOSED_TICKET_NOTICE = 42  # Keep in sync with closed-with-acceptance.sh.
PRODUCT_WIDE = (CLOSED_TICKET_CHECK,)
CHECKLIST_CHECK = "verify-checklist.sh"
COVERAGE_CHECK = "verify-coverage.sh"


def installed_paths(paths, head):
    """Find installed paths using the inventory committed in the revision being checked."""
    if not paths:
        return set()
    lock = git_result("show", f"{head}:{INSTALL_LOCK}")
    listed = {}
    if lock.returncode == 0:
        try:
            listed = json.loads(lock.stdout)["files"]
        except (ValueError, KeyError, TypeError):
            pass
    if not isinstance(listed, dict):
        listed = {}

    def installed(path):
        if path == INSTALL_LOCK:
            return True
        if path == ".pdh-config.json":
            return False
        if path.startswith("pdh/") and path.rpartition("/")[0] != CHECKS:
            return True
        return any(path == name or path.startswith(f"{name}/") for name in listed)

    return {path for path in paths if installed(path)}


def reader_paths(paths, head):
    # Engine configuration is local to the workflow and has no product diff to read.
    return paths - installed_paths(paths, head) - {".pdh-config.json"}


def changed_paths(*range_args, env=None):
    output = git("diff", "--no-renames", "--name-only", "-z", *range_args, "--", env=env)
    return {os.fsdecode(path) for path in output.split(b"\0") if path}


def ticket_config():
    return find_ticket_config(ROOT)


def copy_paths():
    config = ticket_config()
    if config is None:
        return set()
    items = []
    key = ""
    block_indent = None
    for line in config.read_text(encoding="utf-8").splitlines():
        indent = len(line) - len(line.lstrip(" "))
        if block_indent is not None and (not line.strip() or indent > block_indent):
            continue
        block_indent = None
        clean = line.split("#", 1)[0].rstrip(" \t")
        if not clean.strip():
            continue
        # yaml-sh keeps quotes and comments on indented dash items. At column
        # zero it strips comments first, just as it does for inline lists.
        item = line[indent:] if indent else clean
        if item.startswith("- "):
            if key == "worktree_copy_files":
                items.append(item[2:].strip(" \t"))
            continue
        name, colon, value = item.partition(":")
        if not colon:
            continue
        key = name.rstrip(" ")
        value = value.strip(" \t")
        if re.fullmatch(r"[|>][+-]?", value):
            block_indent = indent
        if key == "worktree_copy_files" and value.startswith("[") and value.endswith("]"):
            for part in value[1:-1].split(","):
                part = part.strip(" \t")
                if len(part) >= 2 and part[0] in "\"'" and part[-1] in "\"'":
                    part = part[1:-1]
                items.append(part)
    # ticket.sh prefixes each item with the worktree root, including items that start with "/".
    paths = {os.path.normpath(item.lstrip("/")) for item in items if item and not item.endswith(("/", "/."))}
    return {path for path in paths if path not in (".", "..") and not path.startswith("../")}


def listed_paths(*args):
    return {os.fsdecode(path) for path in git(*args).split(b"\0") if path}


def uncommitted_copies(head, paths):
    if not paths:
        return set(), set()
    names = sorted(paths)
    new = paths - listed_paths("ls-tree", "-r", "--name-only", "-z", head, "--", *names)
    if not new:
        return set(), set()
    names = sorted(new)
    staged = new & listed_paths("ls-files", "--cached", "-z", "--", *names)
    untracked = new & listed_paths("ls-files", "--others", "--exclude-standard", "-z", "--", *names)
    return staged, untracked


def copy_ignore_message(staged, untracked):
    if not staged and not untracked:
        return ""
    names = ", ".join(repr(path) for path in sorted(staged | untracked))
    index = "。index から外す: " + ", ".join(repr(path) for path in sorted(staged)) if staged else ""
    return f"写すファイル {names} は commit しない。.gitignore か .git/info/exclude に足して Git に無視させる{index}"


def copy_history_message(comparison, paths):
    if not paths or not comparison.shared or comparison.shared == comparison.head:
        return ""
    additions = []
    for path in sorted(paths):
        # Combined merge diffs count additions made by the merge itself. An
        # addition already present in one parent is reported at its own commit.
        commits = git("log", "--full-history", "-c", "--no-patch", "--no-renames", "--no-show-signature",
                      "--diff-filter=A", "--format=%H", f"{comparison.shared}..{comparison.head}", "--", path)
        for commit in commits.decode("ascii").splitlines():
            # Literal pathspecs also match children of a directory with that name.
            if path in listed_paths("ls-tree", "-r", "--name-only", "-z", commit, "--", path):
                additions.append(f"{path!r} ({commit})")
    if not additions:
        return ""
    return ("写すファイルを追加した commit がある: " + ", ".join(additions)
            + "。close しない。履歴から除くことと秘密を取り替えることを人に知らせる")


def check_pre_close_command():
    config = ticket_config()
    if config is None:
        return
    key = "pre_close_command:"
    command = "bash pdh/scripts/pdh-ticket-ready.sh"
    expected = f'{key} "{command}"'
    # ticket.sh looks up the first matching key, including indented keys.
    with config.open(encoding="utf-8", newline="\n") as source:
        hooks = [line.rstrip() for line in source if line.lstrip().startswith(key)]
    if len(hooks) != 1 or hooks[0] not in (expected, f"{key} '{command}'", f"{key} {command}"):
        raise GateError(f"{config.name}: このままでは ./ticket.sh close が PDH の検査を通りません。"
                        f'`{expected}` の1行に戻して commit してください。')


def close_base_branch(work):
    config = ticket_config()
    if config is None:
        return None
    ticket = ROOT / work / "ticket.md"
    lines = ticket.read_text(encoding="utf-8").splitlines() if ticket.is_file() else []
    if lines[:1] == ["---"]:
        end = lines.index("---", 1) if "---" in lines[1:] else len(lines)
        fields = branch_fields(lines[1:end], "base_branch", "merge_to")
        for key in ("base_branch", "merge_to"):
            value = fields.get(key, "")
            if value not in ("", "null") and value.lower() != "default":
                return value
    return default_branch(ROOT)


@contextmanager
def temporary_objects():
    objects = ROOT / os.fsdecode(git("rev-parse", "--git-path", "objects").rstrip(b"\n"))
    alternates = json.dumps(str(objects), ensure_ascii=False)
    if existing := os.environ.get("GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        alternates += os.pathsep + existing
    with TemporaryDirectory(prefix="pdh-objects-") as directory:
        yield {**os.environ, "GIT_OBJECT_DIRECTORY": directory, "GIT_ALTERNATE_OBJECT_DIRECTORIES": alternates}


def merge_tree(left, right, *, env=None):
    result = git_result("merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", left, right, env=env)
    tree, *paths = result.stdout.split(b"\0")
    oid = tree.decode("ascii", errors="replace")
    if result.returncode in (0, 1) and SHA.fullmatch(oid):
        return oid, [os.fsdecode(path) for path in paths if path] if result.returncode == 1 else []
    return None, []


class BaseComparison:
    """Compare a ticket revision after bringing in the base history already in HEAD."""

    def __init__(self, work, head):
        self.head = head
        self.branch = close_base_branch(work)
        self.tip = self.shared = None
        self.on_base = False
        if not self.branch:
            return
        ref = f"refs/heads/{self.branch}"
        tip = git_result("show-ref", "--verify", "--hash", ref)
        if tip.returncode:
            return
        self.tip = tip.stdout.decode().strip()
        self.on_base = git_result("symbolic-ref", "-q", "HEAD").stdout.decode().strip() == ref
        if not self.on_base:
            shared = git_result("merge-base", head, self.tip)
            if shared.returncode == 0:
                self.shared = shared.stdout.decode().strip()

    def installation_changes(self, agreed):
        if self.on_base:
            return None
        if self.shared is None:
            ancestor(agreed, self.head)
        base = self.shared or agreed
        paths = changed_paths(base, self.head)
        changed = sorted(installed_paths(paths, self.head) | (paths & {"ticket.sh"}))
        if not changed:
            return None
        reason = "チケットの枝で PDH が入れたパスが変わった: " + ", ".join(repr(path) for path in changed)
        origin = "ベースのブランチと分かれた所" if self.shared else "初回合意の版"
        branch = shlex.quote(self.branch) if self.branch else "<ベースのブランチ>"
        action = (f"上に挙げたパスを{origin}（{base}）の中身に戻して commit する。"
                  f"PDH を更新するならベースのブランチで更新し、チケットの枝で `git merge {branch}` を実行して取り込む")
        return reason, action

    def _commit_base(self, revision):
        if self.shared is None or self.shared == revision:
            return revision
        common = git_result("merge-base", revision, self.shared).stdout.decode().strip()
        if common == revision:
            return self.shared
        if common == self.shared:
            return revision
        return None

    def base(self, revision, *, env=None):
        """With the default Git environment the tree remains available to a worker."""
        commit = self._commit_base(revision)
        if commit is not None:
            return commit
        tree, _ = merge_tree(revision, self.shared, env=env)
        if tree is None:
            return revision
        for commit in (revision, self.shared):
            if git("rev-parse", f"{commit}^{{tree}}").decode().strip() == tree:
                return commit
        return tree

    def changed(self, revision, *, include_conflicts=False):
        commit = self._commit_base(revision)
        if commit is not None:
            return changed_paths(commit, self.head)
        with temporary_objects() as env:
            tree, conflicts = merge_tree(revision, self.shared, env=env)
            paths = changed_paths(tree or revision, self.head, env=env)
            # A conflict resolution can match the synthetic tree (e.g. modify/delete).
            return paths | set(conflicts) if include_conflicts else paths

    def brief(self, revision):
        agreed_brief = git("show", f"{revision}:{BRIEF}")
        commit = self._commit_base(revision)
        if commit == revision:
            return agreed_brief
        if commit is not None:
            return git("show", f"{commit}:{BRIEF}")
        with temporary_objects() as env:
            tree, _ = merge_tree(revision, self.shared, env=env)
            if tree is not None:
                return git("show", f"{tree}:{BRIEF}", env=env)
        return agreed_brief

    def diff_command(self, revision):
        # status must leave no objects behind. Recreate a synthetic tree when the command is used.
        base = self._commit_base(revision)
        if base is None:
            with temporary_objects() as env:
                base = self.base(revision, env=env)
        if base not in (revision, self.shared):
            base = f'"$(git merge-tree --write-tree --no-messages {revision} {self.shared} | sed -n \'1p\')"'
        return f"git diff {base}..{self.head}"

    def check_merge(self, work):
        if self.tip is None or self.tip in (self.head, self.shared):
            return
        with temporary_objects() as env:
            tree, conflicts = merge_tree(self.tip, self.head, env=env)
            if conflicts:
                paths = conflicts
                reason = "ベースのブランチとぶつかるファイル"
                action = "ぶつかりを直して commit する"
            elif tree is not None:
                changed = {path for path in changed_paths(self.head, tree, env=env)
                           if not path.startswith("tickets/")}
                paths = sorted(changed - exclusions(work, self.head)) if changed else []
                reason = "ベースのブランチを合わせた版で HEAD と異なるファイル"
                action = "commit する"
            else:
                return
        if paths:
            files = ", ".join(repr(path) for path in paths)
            raise GateError(f"{reason}は {files}。worktree で "
                            f"`git merge {shlex.quote(self.branch)}` を実行し、{action}。"
                            "`pdh.py status` に従って証拠と全体試験を取り直す")


def product_paths(paths, head):
    return reader_paths({path for path in paths if not path.startswith(("tickets/", "work/"))}, head)


def deliverable_paths(work, paths):
    tests = ticket_tests_prefix(work)
    if not tests:
        return set()
    records = {f"{work}/{name}" for name in (*RECORDS, "ticket.md", "note.md")}
    return {path for path in paths if path.startswith(f"{work}/") and not path.startswith(tests)} - records


def implementation_changes(work, agreed, comparison, allowed):
    """Classify the ticket against the first agreement after accounting for merged base changes."""
    paths = comparison.changed(agreed)
    outside_ticket = product_paths(paths, comparison.head)
    product = outside_ticket - allowed
    if product:
        return product, set(), set()
    return product, deliverable_paths(work, paths), outside_ticket


def review_changes(work, revision, allowed, comparison, *, deliverables_only):
    paths = comparison.changed(revision)
    product = product_paths(paths - allowed, comparison.head)
    return product | deliverable_paths(work, paths) if deliverables_only else product


def exclusions(work, head, *, working_tree=False):
    result = {f"{work}/{name}" for name in RECORDS}
    if not working_tree:
        result.add(f"{work}/ticket.md")
    ticket_tests = ticket_tests_prefix(work)
    if not git("ls-tree", "--name-only", head, "--", PROSE):
        return result
    for raw in git("show", f"{head}:{PROSE}").decode("utf-8").splitlines():
        if not raw.strip() or raw.startswith("#"):
            continue
        path = repo_path(raw)
        if path.suffix == ".md" and raw not in {BRIEF, TICKET_NAME_EXCEPTIONS}:
            if not ticket_tests or not raw.startswith(ticket_tests):
                result.add(raw)
        else:
            raise GateError(f"{PROSE}: cannot exclude {path}")
    return result


def require_no_changes(paths, allowed, context):
    unexpected = sorted(paths - allowed)
    if unexpected:
        raise GateError(f"{context}: {', '.join(repr(path) for path in unexpected)}")


class Revised(str):
    """The commit of a re-agreement, which also knows the first agreement and the files a re-agreement revises.

    A record made before the re-agreement still observed the present product when nothing but those files
    changed since (a re-agreement that needs no change of the product): `check_revision` lets it count.
    """

    def __new__(cls, revision, first, files):
        made = super().__new__(cls, revision)
        made.first, made.files = first, frozenset(files)
        return made


def revised_agreement(work, agreed, head):
    progress = f"{work}/progress.md"
    if not git("ls-tree", "--name-only", head, "--", progress):
        return agreed
    revision = agreed
    for number, line in enumerate(git("show", f"{head}:{progress}").decode("utf-8").splitlines(), 1):
        if not re.match(r"^-\s+re-agreement(?:\s*\||\s*$)", line):
            continue
        fields = [field.strip() for field in line.split(" | ")]
        legacy = False
        if len(fields) == 4:
            recorded = git("blame", "--porcelain", "-L", f"{number},{number}", head, "--", progress)
            approval_commit = recorded.split(maxsplit=1)[0].decode("ascii")
            gate_path = tracked_at(approval_commit, f"{SCRIPTS}/pdh.py", "scripts/pdh.py")
            if gate_path:
                previous_gate = git("show", f"{approval_commit}:{gate_path}")
                legacy = b"\nREAGREEMENT_FORMAT = " not in previous_gate
        if ((len(fields) != 3 + len(REAGREEMENT_FORMAT) and not legacy) or not all(fields) or fields[0] != "- re-agreement"
                or fields[1] != agreed or fields[2] == revision):
            raise GateError(f"{progress}:{number}: expected re-agreement | {agreed} | revised SHA | "
                            + " | ".join(REAGREEMENT_FORMAT))
        ancestor(fields[2], head)
        ancestor(revision, fields[2])
        revision = fields[2]
    return revision if revision == agreed else Revised(revision, agreed, (BRIEF, f"{work}/scope.md"))


def agreed_with(agreed, marker):
    # A rule binds only the agreements made while the gate already had it.
    gate_path = tracked_at(agreed, f"{SCRIPTS}/pdh.py", "scripts/pdh.py")
    return bool(gate_path and f"\n{marker} = ".encode() in git("show", f"{agreed}:{gate_path}"))


def progress_records(work, revision, label, names):
    progress = f"{work}/progress.md"
    if not git("ls-tree", "--name-only", revision, "--", progress):
        return
    text = git("show", f"{revision}:{progress}").decode("utf-8")
    if not tracked_at(revision, f"{SCRIPTS}/pdh_relabel.py", "scripts/pdh_relabel.py"):
        # Agreed under a release that wrote the former labels: that commit cannot be rewritten, so it is read through the table.
        sys.dont_write_bytecode = True
        import pdh_relabel
        text = pdh_relabel.progress(text)
    for number, line in enumerate(text.splitlines(), 1):
        if not re.match(rf"^-\s+{label}(?:\s*\||\s*$)", line):
            continue
        fields = [field.strip() for field in line.split(" | ")]
        if len(fields) != 1 + len(names) or not all(fields) or fields[0] != f"- {label}":
            raise GateError(f"{progress}:{number}: expected {label} | " + " | ".join(names))
        yield fields


def check_ac_confirmations(work, agreed, agreement, *, before_agreement=False):
    # An AC is checked against the real product and read by someone outside the conversation
    # before a human agrees to it, so the records have to be in the agreed revision itself.
    scope = None
    open_range = None
    if agreed_with(agreed, "AC_RANGE_MARKER"):
        scope = scope_at_agreement(work, agreement).decode("utf-8").splitlines()
        # Consume complete pairs from left to right, leaving an unmatched backtick in the text.
        open_lines = [line for line in scope if line.startswith("- ")
                      and any(AC_RANGE_MARKER in part for part in re.split(r"`[^`]*`", line))]
        if open_lines:
            open_range = "`など` で範囲が開いている AC: " + " / ".join(open_lines)
            if not before_agreement:
                raise OpenACRange(open_range)
    try:
        lacking = missing_ac_records(work, agreed, agreement, scope, before_agreement)
    except GateError:
        # A record line of the wrong form: the open range is told first, as when it is the only finding.
        if open_range:
            raise OpenACRange(open_range) from None
        raise
    if open_range:
        # Before the agreement the PM writes both, so the open range and the missing records are told together.
        raise OpenACRange(open_range + (f"。{lacking}" if lacking else ""))
    if lacking:
        raise GateError(lacking)


def missing_ac_records(work, agreed, agreement, scope, before_agreement):
    """What check_ac_confirmations reports of the pre-agreement records, or None. A line of the wrong form raises."""
    progress = f"{work}/progress.md"
    if agreed_with(agreed, "AC_CHECK_FORMAT"):
        confirmed = {fields[1] for fields in progress_records(work, agreement, "ac-check", AC_CHECK_FORMAT)}
        if scope is None:
            scope = scope_at_agreement(work, agreement).decode("utf-8").splitlines()
        missing = [line[2:].strip() for line in scope if line.startswith("- ") and line[2:].strip() not in confirmed]
        if missing:
            if before_agreement:
                return f"{progress} に ac-check の行が無い AC: " + " / ".join(missing)
            return (f"{progress} at the agreement {agreement} has no ac-check line for: "
                    + " / ".join(missing)
                    + "。合意の前に AC の前提を実物で確かめた記録が要る。後から足すには再合意が要る")
    if (before_agreement or agreed_with(agreed, "ALTERNATIVES_FORMAT")) and not list(
            progress_records(work, agreement, "alternatives", ALTERNATIVES_FORMAT)):
        if before_agreement:
            return f"{progress} に alternatives の行が無い"
        return (f"{progress} at the agreement {agreement} has no alternatives line。"
                "合意の前に別の進め方を受け取った記録が要る。後から足すには再合意が要る")
    if agreed_with(agreed, "AC_READING_FORMAT") and not list(
            progress_records(work, agreement, "ac-read", AC_READING_FORMAT)):
        if before_agreement:
            return f"{progress} に ac-read の行が無い"
        return (f"{progress} at the agreement {agreement} has no ac-read line。"
                "合意の前に、会話を引き継がない読み手が AC を読んだ記録が要る。後から足すには再合意が要る")
    return None


def labelled(lines, label):
    return [[field.strip() for field in re.split(r"\s\|(?:\s|$)", line)]
            for line in lines if re.match(rf"^-\s+{label}(?:\s*\||\s*$)", line)]


def latest_approval(lines):
    approvals = [fields[1] for fields in labelled(lines, "approval") if len(fields) >= 3 and all(fields[1:])]
    return approvals[-1] if approvals else None


def first_agreements(lines):
    """Each `first-agreement` line of a progress.md as (the commit it names, the human's answer); a missing field is "".

    The one place that reads the line: the gate, `status`, and the shell callers through `pdh.py agreement`.
    """
    found = []
    for line in lines:
        if re.match(r"^-\s+first-agreement(?:\s*\||\s*$)", line):
            fields = [field.strip() for field in re.split(r"\s\|(?:\s|$)", line, maxsplit=2)]
            found.append(((fields + ["", ""])[1], (fields + ["", ""])[2]))
    return found


def committed_agreements(works):
    """For the shell callers: `<ticket>\t<commit>` for each first-agreement line that names one in the committed progress.md."""
    for work in works:
        try:
            lines = git("show", f"HEAD:{work}/progress.md").decode("utf-8", errors="replace").splitlines()
        except GateError:
            continue
        for revision, _ in first_agreements(lines):
            if revision:
                print(f"{work}\t{revision}")
    return 0


def check_first_agreement(work, agreed, head):
    # The agreement is with the human who asked, so its record carries what that person answered.
    if not agreed_with(agreed, "FIRST_AGREEMENT_FORMAT"):
        return
    progress = f"{work}/progress.md"
    answers = []
    if git("ls-tree", "--name-only", head, "--", progress):
        answers = [answer for revision, answer in
                   first_agreements(git("show", f"{head}:{progress}").decode("utf-8").splitlines()) if revision == agreed]
    if len(answers) != 1 or not answers[0]:
        found = "の行が複数ある" if len(answers) > 1 else "に人の明示回答が無い" if answers else "の行が無い"
        raise GateError(f"{progress}: first-agreement | {agreed} {found}。"
                        "次にすること: 誰が何をできるようになるか・AC の全文・今回やらないこと・確かめられなかった前提・"
                        "PM が決まりで選んだこと（`progress.md` の `ac-read` の行の処置の欄と、選んだことを書いた行にあるもの。"
                        "AC に入れなかった読み手の場面を known-limits に書いたか起票したかと、起票した issue の番号を含む）を"
                        "人間（依頼者）に見せて返事を受け、'- first-agreement | " + " | ".join(FIRST_AGREEMENT_FORMAT)
                        + "' の1行に質問番号と本人が選んだ内容を書いて commit する。"
                        "PM と subagent の一致や agent 自身の判断は合意にあたらない")


def scope_at_agreement(work, revision):
    path = f"{work}/scope.md"
    parts = PurePosixPath(work).parts
    if len(parts) == 2 and parts[0] == "tickets":
        # A ticket moved after agreement keeps the scope pinned to that revision.
        if not git("ls-tree", "--name-only", revision, "--", path):
            path = f"work/{parts[1]}/scope.md"
    return git("show", f"{revision}:{path}")


def ticket_tests_prefix(work):
    parts = PurePosixPath(work).parts
    if len(parts) == 2 and parts[0] == "tickets":
        return f"{work}/tests/"
    return None


def coverage_required(work, agreed, head):
    locations = [f"{work}/tests/coverage.tsv"]
    if work.startswith("tickets/"):
        locations.append(f"work/{Path(work).name}/tests/coverage.tsv")
    agreed_check = tracked_at(agreed, f"{CHECKS}/verify-coverage.sh",
                              "scripts/pdh-checks/verify-coverage.sh")
    return bool(agreed_check or git("log", "-1", "--format=%H", head, "--", *locations))


def run_ticket_checks(work, agreed, head, command, *, quiet_ready=False, checked_head=None):
    environment = {**os.environ, "PDH_PHASE": command}
    output = {"capture_output": command == "test"}
    if quiet_ready:
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        output = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    checks_dir = Path(CHECKS)
    files = git("ls-tree", "-r", "--name-only", "-z", head, "--", str(checks_dir))
    notices = []
    coverage = command != "test" and coverage_required(work, agreed, head)
    if coverage and os.fsencode(checks_dir / COVERAGE_CHECK) not in files.split(b"\0"):
        raise GateError("the agreed coverage check is missing")
    for name in sorted(path for path in files.split(b"\0") if path):
        path = Path(os.fsdecode(name))
        if path.parent != checks_dir or path.suffix != ".sh":
            continue
        if quiet_ready and path.name in PRODUCT_WIDE:
            continue
        if (ROOT / path).is_symlink() or not (ROOT / path).is_file():
            raise GateError(f"{path}: expected a regular check script")
        # Reuse inspect's checks only for the same HEAD after acquiring the lock.
        if quiet_ready and checked_head == head and (
                path.name == CHECKLIST_CHECK or (coverage and path.name == COVERAGE_CHECK)):
            continue
        result = subprocess.run(["bash", str(path), work, agreed], cwd=ROOT, check=False, env=environment,
                                text=True, **output)
        if path.name == CLOSED_TICKET_CHECK and result.returncode == CLOSED_TICKET_NOTICE:
            notices.extend((result.stderr or "").splitlines())
        elif result.returncode != 0:
            diagnosis = " ".join((result.stdout or "").split() + (result.stderr or "").split())
            raise GateError(f"{path}: check failed (exit {result.returncode})" + (f": {diagnosis}" if diagnosis else ""))
    return coverage, notices


def check_tree(work, agreed, *, comparison=None, check_dirty=True):
    if comparison is None:
        head = git("rev-parse", "HEAD").decode().strip()
        comparison = BaseComparison(work, head)
    head = comparison.head
    ancestor(agreed, head)
    agreement = revised_agreement(work, agreed, head)
    if agreement != agreed:
        # A re-agreement still requires the Brief and scope at the first agreement.
        git("show", f"{agreed}:{BRIEF}")
        scope_at_agreement(work, agreed)
    expected_files = comparison.brief(agreement), scope_at_agreement(work, agreement)
    for path, expected in zip((BRIEF, f"{work}/scope.md"), expected_files):
        current = git("show", f"{head}:{path}")
        if agreement == agreed and current != expected:
            raise GateError(
                f"{path} differs from the agreement at {agreed}; "
                f"{work}/progress.md has no committed re-agreement"
            )
        if (current != expected or git("show", f":{path}") != expected
                or (ROOT / path).read_bytes() != expected):
            raise GateError(f"{path} differs from the agreement at {agreement}")
    allowed = exclusions(work, head, working_tree=True)
    if check_dirty:
        problem = copy_ignore_message(*uncommitted_copies(head, copy_paths()))
        if problem:
            raise GateError(problem)
        untracked = git("ls-files", "--others", "--exclude-standard", "-z")
        dirty = changed_paths() | changed_paths("--cached", head)
        if git("ls-files", "--others", "--", TICKET_NAME_EXCEPTIONS):
            dirty.add(TICKET_NAME_EXCEPTIONS)
        dirty.update(os.fsdecode(path) for path in untracked.split(b"\0") if path)
        require_no_changes(dirty, allowed, "uncommitted paths must be committed before validation")
    # Require ticket.md to be committed, then leave it out of revision comparisons.
    return head, allowed | {f"{work}/ticket.md"}, agreement


def check_revision(revision, head, allowed, agreement, *, ticket_tests=None, evidence_work=None,
                   coverage_work=None, comparison=None, include_conflicts=False, deliverables_only=False):
    ancestor(revision, head)
    try:
        ancestor(agreement, revision)
    except GateError:
        if not isinstance(agreement, Revised):
            raise
        # Made before the re-agreement: it counts only if the product is still the one it observed.
        ancestor(agreement.first, revision)
        allowed = allowed | agreement.files
    changed = (comparison.changed(revision, include_conflicts=include_conflicts)
               if comparison else changed_paths(revision, head))
    if evidence_work:
        # Ticket notes are outside the observation. Scope and existing ticket probes still count.
        deliverables = deliverable_paths(evidence_work, changed) if deliverables_only else set()
        changed = {path for path in changed if not path.startswith("tickets/")
                   or path == f"{evidence_work}/scope.md" or path.startswith(f"{evidence_work}/tests/")} | deliverables
        allowed = allowed - deliverables
    if coverage_work:
        allowed = coverage_exclusions(coverage_work, revision, head, allowed)
    if ticket_tests:
        changed = {path for path in changed if not path.startswith(ticket_tests)}
    require_no_changes(changed, allowed, f"validated files differ since {revision}")


def observation_exclusions(work, allowed):
    # Committed naming exceptions affect admission, not product observations.
    return (allowed - {f"{work}/scope.md"}) | {TICKET_NAME_EXCEPTIONS}


def check_approval_revision(work, approved, observed, agreement, comparison):
    head = comparison.head
    check_revision(approved, head, observed, str(agreement), ticket_tests=ticket_tests_prefix(work),
                   comparison=comparison, include_conflicts=True)
    if git("show", f"{approved}:{BRIEF}") != git("show", f"{head}:{BRIEF}"):
        raise GateError(f"{BRIEF} の内容が承認した版と異なる")


def coverage_exclusions(work, revision, head, allowed):
    # Later mapping and additional ticket probes do not change an earlier measurement.
    additions = git("diff", "--no-renames", "--diff-filter=A", "--name-only", "-z",
                    revision, head, "--", f"{work}/tests/")
    return allowed | {f"{work}/tests/coverage.tsv"} | {
        os.fsdecode(path) for path in additions.split(b"\0") if path}


UNWRITTEN = "TODO:"


class UnwrittenReview(GateError):
    pass


def accepted_disposition_values(action):
    details = [field.strip() for field in action.split(" / ")]
    if len(details) != len(ALLOWED):
        return None
    values = []
    for name, detail in zip(ALLOWED, details):
        label, _, value = detail.partition(":")
        value = value.strip()
        if label != name or not value:
            return None
        values.append(value)
    return values


def accepted_placeholder_guidance(values):
    placeholders = [f"`{name}:`" for name, value in zip(ALLOWED, values) if not value.strip("…")]
    if not placeholders:
        return ""
    return (f"{'・'.join(placeholders)} の値が雛形の `…` のまま。"
            "`…` を影響・回避・見直す条件の文に書き換える")


def accepted_disposition_error(action, *, placeholders_only=False):
    values = accepted_disposition_values(action)
    if values is not None:
        return accepted_placeholder_guidance(values)

    preamble, marker, rest = action.partition("impact:")
    if preamble and marker:
        values = accepted_disposition_values(marker + rest)
        if values is not None:
            placeholders = accepted_placeholder_guidance(values)
            if placeholders_only and not placeholders:
                return ""
            guidance = ("`impact:` が処置の欄の先頭に無い。"
                        f"前置きの文を除き、欄の先頭から `{ACCEPTED_FORMAT}` と書く")
            if placeholders:
                return f"{guidance}。{placeholders}"
            return guidance
    if not placeholders_only and not action.startswith(UNWRITTEN):
        return f"accepted requires {ACCEPTED_FORMAT}"
    return ""


def check_counterexample(record, context, head, allowed, agreement, work, shape=SECTIONS["counterexample"],
                         *, coverage=False, comparison=None, deliverables_only=False):
    fields = [field.strip() for field in record.split(" | ")]
    unwritten = [index for index, field in enumerate(fields) if field.startswith(UNWRITTEN)]
    complete = len(fields) == 5 and all(fields)
    if len(fields) == 5 and fields[0] == "accepted" and (not unwritten or unwritten == [4]):
        if not complete:
            guidance = accepted_disposition_error(fields[4], placeholders_only=True)
            if guidance:
                raise GateError(f"{context}: expected {shape}。{guidance}")
        if complete or unwritten:
            guidance = accepted_disposition_error(fields[4])
            if guidance:
                raise GateError(f"{context}: {guidance}")
    if unwritten:
        raise UnwrittenReview(f"{context}: 判定の行の欄が雛形のまま")
    if not complete:
        raise GateError(f"{context}: expected {shape}")
    verdict, revision, _, observation, action = fields
    if verdict in RETURNING:
        raise GateError(f"{context}: {verdict}: {observation} / {action}")
    if verdict not in PASSING:
        raise GateError(f"{context}: unexpected verdict {verdict!r}; expected one of {' / '.join(PASSING + RETURNING)}")
    check_revision(revision, head, allowed, agreement, evidence_work=work, coverage_work=work if coverage else None,
                   comparison=comparison, deliverables_only=deliverables_only)
    return revision


def unread_product(work, allowed, comparison, *, deliverables_only):
    """Why the diff-review line has no reader of the present product behind it, or None.

    Only a ticket whose diff a reader that `pdh.py next` started has read is asked for this: a reader
    started another way leaves no record to compare with, whoever read the AC.
    A record that cannot be read is said to be that; it is not passed over.
    """
    try:
        sys.dont_write_bytecode = True
        import pdh_worker
    except ImportError:
        return None
    try:
        readers = [worker for path in pdh_worker.records(work) for worker in pdh_worker.read_record(path)["workers"]
                   if isinstance(worker, dict) and worker.get("ticket") == work and worker.get("source") == "next"
                   and worker.get("state") == "DONE" and worker.get("kind") in ("diff-full", "diff-fix")]
    except (pdh_worker.WorkerError, OSError, KeyError, TypeError, ValueError) as error:
        return (f"worker の記録を読めない（{' '.join(str(error).split())}）。{work}/workers.json を JSON として読める形に"
                "直して commit する")
    if not readers:
        return None
    for worker in readers:
        # The reader read the product; a change of PDH's own files since then is nothing for it to read again.
        try:
            if not review_changes(work, str(worker.get("commit")), allowed, comparison,
                                  deliverables_only=deliverables_only):
                return None
        except GateError:
            pass
    return ("diff-review の行はあるが、今の製品を読んだ読み手の記録が無い。python3 pdh/scripts/pdh.py next が、"
            "差分の全体か、前に読ませた版からの修正の差分を読み手に読ませる")


DEFERRED = "deferred:"


def check_observation(observation, context, *, allow_deferred=False):
    """Validate an AC observation and return the cost when status can defer it."""
    unwritten = observation.startswith(UNWRITTEN)
    if DEFERRED in observation:
        if not allow_deferred:
            reason = "観察の欄が雛形のまま。 " if unwritten else ""
            raise GateError(f"{context}: {reason}replace {DEFERRED} with current evidence")
        if not observation.startswith(DEFERRED):
            raise GateError(
                f"{context}: 観察の欄の `{DEFERRED}` が欄の先頭に無い。"
                f"後で取る確認なら欄の先頭に囲まずに `{DEFERRED}` を書く。"
                f"今の版の証拠なら欄から `{DEFERRED}` の文字列を除く")
        cost = observation[len(DEFERRED):].strip()
        if not cost:
            raise GateError(f"{context}: {DEFERRED} の後の費用が無い")
        return cost
    if unwritten:
        raise GateError(f"{context}: 観察の欄が雛形のまま")
    return None


def evidence_entries(path):
    """Locate the records in evidence.md. Whether they pass is left to the gate's own checks."""
    criteria, sections, section = {}, {}, None
    if not path.is_file():
        return criteria, sections
    for number, line in lines(path, headings=True):
        context = f"{path.relative_to(ROOT)}:{number}"
        if line.startswith("#"):
            section = next((name for name in SECTIONS if line == f"## {name}"), None)
            if section:
                sections.setdefault(section, [])
        elif section:
            sections[section].append((line[2:].strip(), context))
        else:
            fields = [field.strip() for field in line[2:].split(" | ", 2)]
            criteria.setdefault(fields[0], (fields, context))
    return criteria, sections


def check_ac_observation(criterion, fields):
    if not fields or len(fields) != 3 or not all(fields):
        raise GateError(f"evidence.md に `{criterion}` の行が無い")
    return check_observation(fields[2], f"evidence.md の `{criterion}` の行", allow_deferred=True)


def check_evidence(path, scope, head, allowed, agreement, work, *, coverage=False, review=False, comparison=None,
                   deliverables_only=False):
    seen = set()
    checked = set()
    entries = {}
    section = None
    for number, line in lines(path, headings=True):
        context = f"{path.relative_to(ROOT)}:{number}"
        if line.startswith("#"):
            name = next((name for name in SECTIONS
                         if re.fullmatch(rf"#{{1,6}}\s+{name}(?:\s+#+)?\s*", line)), None)
            if name:
                if line != f"## {name}":
                    raise GateError(f"{context}: expected the heading ## {name}")
                if name in entries:
                    raise GateError(f"{context}: duplicate {name} section")
                entries[name] = None
                section = name
            elif section:
                if line.startswith("###"):
                    raise GateError(f"{context}: unexpected heading in {section} section")
                section = None
            continue
        record = line[2:].strip()
        if section:
            if entries[section] is not None:
                raise GateError(f"{context}: expected exactly one {section} entry")
            entries[section] = (record, context)
            continue
        fields = [field.strip() for field in record.split(" | ", 2)]
        if len(fields) != 3 or not all(fields):
            raise GateError(f"{context}: expected criterion | SHA | evidence")
        criterion, revision, observation = fields
        if criterion not in scope or criterion in seen:
            raise GateError(f"{context}: unexpected or duplicate criterion {criterion!r}")
        check_observation(observation, f"{context}: {criterion}")
        if revision not in checked:
            check_revision(revision, head, allowed, agreement, evidence_work=work,
                           coverage_work=work if coverage else None, deliverables_only=deliverables_only)
            checked.add(revision)
        seen.add(criterion)
    if scope - seen:
        raise GateError(f"{path.relative_to(ROOT)}: missing evidence for {', '.join(sorted(scope - seen))}")
    for name in SECTIONS:
        if name == "diff-review" and not review and name not in entries:
            continue
        if entries.get(name) is None:
            raise GateError(f"{path.relative_to(ROOT)}: expected a ## {name} section with one entry")
        check_counterexample(*entries[name], head, allowed, agreement, work, SECTIONS[name], coverage=coverage,
                             comparison=comparison if name == "diff-review" else None,
                             deliverables_only=deliverables_only)


SUITE = "scripts/test-all.sh"
# The product's own place to fix what the suite reads besides the tree (a pinned tool, a fixture path):
# `NAME=VALUE` lines, given to every run of the suite and counted in which stored result it may reuse.
SUITE_ENV = "scripts/test-env.sh"
SUITE_FORMAT = "pdh-suite-result 1"
SUITE_TREE_CHANGED = "suite-tree-changed:"
SUITE_PROBE = "--pdh-suite-probe="
SUITE_PROBE_TIMEOUT = 10


def suite_runs_itself(script):
    """Whether executing the suite by path lets the OS read its shebang."""
    try:
        with script.open("rb") as source:
            return source.read(2) == b"#!" and os.access(script, os.X_OK)
    except OSError:
        return False


def suite_launch_settings(shell, flags, settings):
    return [os.path.realpath(shell) if shell else "", flags, settings]


def run_suite_probe(command, environment):
    streams = dict(env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    if not os.isatty(2):
        return subprocess.run(command, **streams, stderr=subprocess.DEVNULL,
                              timeout=SUITE_PROBE_TIMEOUT, check=False).returncode

    # Allocation failure leaves suite_probe without a result for comparison.
    master, slave = os.openpty()
    deadline = time.monotonic() + SUITE_PROBE_TIMEOUT
    process = None
    try:
        try:
            # Bash needs a controlling terminal for job control as well as a tty on stderr.
            process = subprocess.Popen(command, **streams, stderr=slave, start_new_session=True,
                                       preexec_fn=lambda: fcntl.ioctl(2, termios.TIOCSCTTY, 0))
        finally:
            os.close(slave)
        while process.poll() is None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(command, SUITE_PROBE_TIMEOUT)
            # Poll the child as well as the tty: a descendant can keep the tty open.
            ready, _, _ = select.select([master], [], [], min(remaining, 0.05))
            if ready:
                try:
                    if not os.read(master, 65536):
                        break
                except OSError as error:
                    if error.errno != errno.EIO:
                        raise
                    break  # Linux reports EIO when the slave closes.
        return process.wait(timeout=max(0, deadline - time.monotonic()))
    finally:
        running = process is not None and process.poll() is None
        try:
            if running:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
        finally:
            # On macOS a killed writer can still be waiting for the tty queue to drain.
            os.close(master)
        if running:
            process.wait()


def suite_probe(arguments):
    path = arguments[0] if "/" in arguments[0] else f"./{arguments[0]}"
    environment = os.environ.copy()
    environment.pop("_PDH_SUITE_BODY", None)
    try:
        with TemporaryDirectory() as directory:
            report = Path(directory) / "probe.json"
            command = [path, SUITE_PROBE + str(report), *arguments[1:]]
            if run_suite_probe(command, environment) == 0:
                return json.loads(report.read_text(encoding="utf-8"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def suite_shebang_options(script):
    """Return the arguments to pass to Bash when starting the suite."""
    try:
        with script.open("rb") as source:
            first_line = source.readline()
    except OSError:
        return []
    if not first_line.startswith(b"#!"):
        return []
    words = [os.fsdecode(word) for word in first_line[2:].split()]
    if not words:
        return []
    interpreter, *options = words
    if os.path.basename(interpreter) == "env":
        if options[:1] == ["-S"]:
            options = options[1:]
        if options:
            interpreter, *options = options
    if os.path.basename(interpreter) in ("bash", "sh"):
        return options
    # Keep the previous Bash fallback for scripts naming a different interpreter.
    if any(word.startswith("-") and not word.startswith("--") and "e" in word for word in words):
        return ["-e"]
    return []


# The options GitHub issues 138 and 139 name. A run without one of them is not recorded; the other
# options do not decide it, as in the previous version.
CHECKED_SETTINGS = ("errexit", "nounset", "pipefail")


def suite_shebang_options_are_active(options, flags, enabled_settings):
    arguments = iter(options)
    for argument in arguments:
        if argument in ("-", "--") or not argument.startswith(("-", "+")):
            break
        if argument.startswith("--"):
            if argument in ("--init-file", "--rcfile"):
                next(arguments, None)
            continue
        enabling = argument.startswith("-")
        for flag in argument[1:]:
            if flag in ("o", "O"):
                option = next(arguments, None)
                if flag == "o" and enabling and option in CHECKED_SETTINGS and option not in enabled_settings:
                    return False
            elif enabling and flag in "eu" and flag not in flags:
                return False
    return True


def suite_environment():
    """Return the suite variables and their description for the cache key."""
    described = [f"platform: {platform.system()} {platform.machine()}"]
    if not (ROOT / SUITE_ENV).is_file():
        return {}, described
    result = subprocess.run(["bash", SUITE_ENV], cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise GateError(f"{SUITE_ENV} failed (exit {result.returncode}): {result.stderr.strip()}")
    variables = {}
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        name, separator, value = line.partition("=")
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise GateError(f"{SUITE_ENV}: expected NAME=VALUE, got {line!r}")
        variables[name] = value
    for name, value in sorted(variables.items()):
        # A variable that names a file (a pinned ticket.sh) counts by what the file holds.
        path = Path(value)
        held = f" (sha256 {hashlib.sha256(path.read_bytes()).hexdigest()})" if path.is_absolute() and path.is_file() else ""
        described.append(f"env: {name}={value}{held}")
    return variables, described


def suite_result(revision, described):
    entries = git("ls-tree", "-r", "-z", "--full-tree", revision).split(b"\0")
    kept = [entry for entry in entries if entry and not entry.split(b"\t", 1)[1].startswith(b"tickets/")]
    tree = hashlib.sha256(b"\0".join(kept)).hexdigest()
    environment = hashlib.sha256("\n".join(described).encode()).hexdigest()
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip()
    return Path(common) / "pdh-suite" / f"{tree}-{environment}.txt"


def passed_result(path):
    """Read the commit of a successful run, if one has been recorded."""
    try:
        version, commit = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    if version == SUITE_FORMAT and SHA.fullmatch(commit):
        return commit
    return None


def atomic_text(path, text):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(text)
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def suite_dirty_paths():
    status = git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames")
    return {os.fsdecode(entry[3:]) for entry in status.split(b"\0") if entry and not entry[3:].startswith(b"tickets/")}


def suite_dirty():
    return bool(suite_dirty_paths())


def suite_entry(arguments, shell="bash", flags="", settings=""):
    """Called by the product script's first line. Run its body with the suite environment."""
    global ROOT
    try:
        # Pass the marker as an argument so even an env -S -i shebang keeps it.
        if len(arguments) > 1 and arguments[1].startswith(SUITE_PROBE):
            report = Path(arguments[1][len(SUITE_PROBE):])
            report.write_text(json.dumps(suite_launch_settings(shell, flags, settings)), encoding="utf-8")
            return 0
        script = Path(arguments[0])
        ROOT = (script.absolute().parent / "..").resolve()
        variables, described = suite_environment()
        environment = {**os.environ, **variables, "_PDH_SUITE_BODY": arguments[0]}

        shell_options = ["-i"] if "i" in flags else []
        # sh can supply flags without settings.
        enabled_settings = {"errexit"} if "e" in flags else set()
        for line in settings.splitlines():
            builtin, state, option = line.split()
            if builtin == "set":
                # Bash may clear errexit in the command substitution used to collect settings.
                if option == "errexit":
                    state = "-o" if "e" in flags else "+o"
                shell_options.extend((state, option))
                if state == "-o":
                    enabled_settings.add(option)
            elif option == "login_shell":
                if state == "-s":
                    shell_options.insert(0, "--login")
            elif option != "restricted_shell":
                shell_options.extend(("-O" if state == "-s" else "+O", option))

        def run_body():
            def restore_interrupt_signals():
                signal.signal(signal.SIGINT, signal.SIG_DFL)
                signal.signal(signal.SIGQUIT, signal.SIG_DFL)

            if shell:
                launcher = [shell, *shell_options, "--"]
            else:
                launcher = ["sh"]
                for flag in "abCefhmnuvx":
                    if flag not in flags:
                        continue
                    option = f"-{flag}"
                    # Some sh implementations reject individual flags, such as -h in dash.
                    probe = subprocess.run(["sh", option, "-c", ":"], env=environment,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
                    if probe.returncode == 0:
                        launcher.append(option)
                launcher.append("--")
            status = subprocess.call(
                [*launcher, *arguments], env=environment, preexec_fn=restore_interrupt_signals,
            )
            return status if status >= 0 else 128 - status

        if suite_dirty():
            return run_body()
        head = git("rev-parse", "HEAD").decode().strip()
        path = suite_result(head, described)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            head = git("rev-parse", "HEAD").decode().strip()
            matches_cache_key = not suite_dirty() and suite_result(head, described) == path
            commit = passed_result(path) if matches_cache_key else None
            if commit and os.environ.get("PDH_SUITE_RERUN") != "1":
                print(f"Suite passed at {commit}. Result kept in {display(path)}.")
                return 0
            can_record = False
            if matches_cache_key and len(arguments) == 1:
                if suite_runs_itself(script):
                    can_record = suite_probe(arguments) == suite_launch_settings(shell, flags, settings)
                else:
                    can_record = suite_shebang_options_are_active(suite_shebang_options(script), flags, enabled_settings)
            status = run_body()
            dirty_paths = suite_dirty_paths()
            committed_paths = changed_paths("--ignore-submodules=none", head, "HEAD")
            paths = dirty_paths | {name for name in committed_paths if not name.startswith("tickets/")}
            if paths:
                names = ", ".join(repr(name) for name in sorted(paths))
                # The body may have written stderr without a trailing newline.
                print(f"\n{SUITE_TREE_CHANGED} 試験のあいだに tickets/ の外が変わった（{names}）", file=sys.stderr)
                return status or 1
            if status == 0 and can_record:
                atomic_text(path, f"{SUITE_FORMAT}\n{head}\n")
            return status
    except (GateError, OSError, ValueError) as error:
        print(f"pdh: {error}", file=sys.stderr)
        return 1


def display(path):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


@contextmanager
def validation_lock(work, deadline=None, *, lock_fd=None, wait=None):
    """Hold the ticket lock and yield its descriptor and whether acquisition had to wait."""
    if wait is None:
        wait = VALIDATION_LOCK_WAIT
    if deadline is None:
        deadline = time.monotonic() + wait
    directory = ROOT / repo_path(work)
    if directory.resolve() != directory or not directory.is_dir():
        raise GateError(f"{work}: expected a repository directory without symlinks")
    # The caller's descriptor already owns the lock.
    lock = lock_fd if lock_fd is not None else os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)

    waited = False
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            waited = True
            timeout = ValidationLockTimeout(
                f"チケットのディレクトリの lock が {wait} 秒以内に空かなかった"
                f"（{work} で test か ready が実行中）")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise timeout from None

            def timed_out(_signal, _frame):
                raise timeout from None

            # These validations run in the CLI's main thread. Only lock acquisition is timed.
            previous_handler = signal.signal(signal.SIGALRM, timed_out)
            try:
                signal.setitimer(signal.ITIMER_REAL, remaining)
                fcntl.flock(lock, fcntl.LOCK_EX)
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, previous_handler)
        yield lock, waited
    finally:
        if lock_fd is None:
            os.close(lock)


@contextmanager
def ticket_validation(command, work, agreed, *, lock_fd=None, deadline=None, quiet_ready=False, checked_head=None):
    with validation_lock(work, deadline, lock_fd=lock_fd):
        directory = ROOT / work
        comparison = None
        if command == "ready":
            check_pre_close_command()
            head = git("rev-parse", "HEAD").decode().strip()
            comparison = BaseComparison(work, head)
            paths = copy_paths()
            problem = "。".join(filter(None, (copy_ignore_message(*uncommitted_copies(head, paths)),
                                             copy_history_message(comparison, paths))))
            if problem:
                raise GateError(problem)
            if changes := comparison.installation_changes(agreed):
                reason, action = changes
                raise GateError(f"{reason}。{action}")
            comparison.check_merge(work)
        for name in RECORDS:
            path = directory / name
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise GateError(f"{work}/{name}: expected a regular file")
        head, allowed, agreement = check_tree(work, agreed, comparison=comparison)
        check_ac_confirmations(work, agreed, agreement)
        check_first_agreement(work, agreed, head)
        coverage, notices = run_ticket_checks(work, agreed, head, command, quiet_ready=quiet_ready,
                                              checked_head=checked_head)
        yield directory, head, allowed, agreement, coverage, notices


def ready(work, agreed, *, lock_fd=None, deadline=None, quiet=False, checked_head=None):
    with ticket_validation("ready", work, agreed, lock_fd=lock_fd, deadline=deadline,
                           quiet_ready=quiet, checked_head=checked_head) as (
            directory, head, allowed, agreement, coverage, _):
        scope = read_scope(directory / "scope.md")
        comparison = BaseComparison(work, head)
        _, deliverables, prose = implementation_changes(work, agreed, comparison, allowed)
        deliverables_only = bool(deliverables)
        observed = observation_exclusions(work, allowed - prose - deliverables)
        check_revision((directory / "suite-pass").read_text(encoding="utf-8").strip(), head, observed, agreement,
                       ticket_tests=ticket_tests_prefix(work))
        check_evidence(directory / "evidence.md", scope, head, observed, agreement, work, coverage=coverage,
                       review=agreed_with(agreed, "AC_READING_FORMAT"), comparison=comparison,
                       deliverables_only=deliverables_only)
        unread = unread_product(work, observed, comparison, deliverables_only=deliverables_only)
        if unread:
            raise GateError(f"{work}/evidence.md: {unread}")
        # The quiet preview used by status checks readiness before asking for approval.
        if prose and not quiet:
            progress = git("show", f"{head}:{work}/progress.md").decode("utf-8").splitlines()
            approved = latest_approval(progress)
            if not approved or not SHA.fullmatch(approved):
                raise GateError(f"{work}/progress.md: 今の版への完了の承認を commit してください")
            try:
                check_approval_revision(work, approved, observed, agreement, comparison)
            except GateError as error:
                raise GateError(f"{work}/progress.md: 今の版への完了の承認が必要です（{error}）") from None
        if check_tree(work, agreed)[0] != head:
            raise GateError("HEAD changed during readiness validation")
        if not quiet:
            print(f"Evidence and full suite recorded for {head} under agreement {agreement}.")


def main():
    deadline = time.monotonic() + VALIDATION_LOCK_WAIT
    if sys.argv[1:2] == ["status"]:
        # status only reads; keep it from leaving bytecode in the product.
        sys.dont_write_bytecode = True
        import pdh_status
        return pdh_status.main(sys.argv[2:], deadline=forwarded_deadline(deadline))
    if sys.argv[1:2] == ["next"]:
        sys.dont_write_bytecode = True
        import pdh_next
        return pdh_next.main(sys.argv[2:], deadline=forwarded_deadline(deadline))
    if sys.argv[1:2] == ["worker"]:
        sys.dont_write_bytecode = True
        import pdh_worker
        return pdh_worker.main(sys.argv[2:])
    if sys.argv[1:2] == ["evidence-lines"]:
        sys.dont_write_bytecode = True
        import pdh_status
        return pdh_status.evidence_lines(sys.argv[2:])
    if sys.argv[1:2] == ["request"]:
        sys.dont_write_bytecode = True
        import pdh_request
        return pdh_request.main(sys.argv[2:])
    if sys.argv[1:2] == ["relabel"]:
        sys.dont_write_bytecode = True
        import pdh_relabel
        return pdh_relabel.main(sys.argv[2:])
    if sys.argv[1:2] == ["agreement"]:
        sys.dont_write_bytecode = True
        return committed_agreements(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("ready",))
    parser.add_argument("work")
    parser.add_argument("agreed")
    args = parser.parse_args()
    try:
        ready(args.work, args.agreed, deadline=deadline)
    except (GateError, OSError, ValueError, RuntimeError) as error:
        stale = relabel_hint(args.work)
        if stale:
            print(f"pdh: {stale}", file=sys.stderr)
        print(f"pdh: {error}", file=sys.stderr)
        return 1
    return 0


def forwarded_deadline(deadline):
    """Use the original command's deadline after forwarding to another worktree."""
    inherited = os.environ.pop(VALIDATION_DEADLINE, None)
    if inherited is not None:
        try:
            return min(deadline, float(inherited))
        except ValueError:
            pass
    return deadline


def relabel_hint(work):
    """One line when the ticket's records still carry labels of an earlier release; they are not counted."""
    try:
        sys.dont_write_bytecode = True
        import pdh_relabel
        names = pdh_relabel.stale(ROOT, work)
    except Exception:  # a hint must never stop the answer
        return None
    return f"2026-12-04（d353fff2）より前の PDH の日本語の印のまま書いた記録がある（{', '.join(names)}）。数えていない。{pdh_relabel.HINT}" if names else None


if __name__ == "__main__":
    sys.exit(main())
