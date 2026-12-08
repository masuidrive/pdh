#!/usr/bin/env python3
"""check-links.py — verify intra-repo Markdown links resolve.

Two failure modes this catches, both of which break silently:

  1. `[x](path/to/file.md)` where the file was renamed or moved
  2. `[x](FILE.md#heading)` / `[x](#heading)` where the heading was reworded

The second one is why this exists. Renaming a section is a normal edit, and
nothing about it announces that a link somewhere else just stopped working.

Only intra-repo targets are checked. External URLs, mailto:, and links inside
fenced code blocks are skipped. Distributed templates are skipped too: their
links are written for the layout of a *consuming* project, where paths like
`docs/product-delivery-hierarchy.md` resolve but do not exist here.
"""

import errno
import os
import pathlib
import re
import stat
import subprocess
import sys
import unicodedata

REPO = pathlib.Path(__file__).resolve().parent.parent

# Files whose links describe a consuming project's layout, not this repo's.
# github-bot/.github/ is the coding-bot machinery: prompt templates whose
# "links" are placeholders the agent fills in at runtime ([label](path), (url)).
# They are not documentation links, so resolving them here is meaningless.
# PDH's own prose for that layer lives at github-bot/*.md and IS checked.
SKIP_PREFIXES = ("github-bot/.github/",)

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_SPAN = re.compile(r"`[^`]*`")   # inline code is literal text, not a link
DIRECTORY_WARNING = re.compile(r"warning: could not open directory '(.*)': (.*)")


def slugify(heading: str) -> str:
    """Approximate GitHub's heading -> anchor conversion.

    Lowercase, drop punctuation, spaces become hyphens. Non-ASCII letters
    (Japanese here) are kept, matching GitHub's behaviour.
    """
    s = heading.strip().lower()
    s = re.sub(r"[`*_~]", "", s)
    out = []
    for ch in s:
        if ch.isalnum() or ch in "-_":
            out.append(ch)
        elif ch.isspace():
            out.append("-")
        elif unicodedata.category(ch).startswith("L"):
            out.append(ch)
    return re.sub(r"-+", "-", "".join(out)).strip("-")


def headings(text: str) -> set:
    """Anchors defined by a file, including GitHub's -1/-2 duplicate suffixes."""
    anchors, seen = set(), {}
    in_fence = False
    for line in text.split("\n"):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or not line.startswith("#"):
            continue
        base = slugify(line.lstrip("#"))
        if not base:
            continue
        n = seen.get(base, 0)
        anchors.add(base if n == 0 else f"{base}-{n}")
        seen[base] = n + 1
    return anchors


def links(text: str):
    """(line_number, target) for each Markdown link outside fenced code and code spans."""
    in_fence = False
    for lineno, line in enumerate(text.split("\n"), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in LINK.finditer(CODE_SPAN.sub("", line)):
            yield lineno, m.group(1)


def realpath_preserving_loops(path: pathlib.Path) -> pathlib.Path:
    """Resolve an absolute POSIX path with Python 3.13+ non-strict semantics."""
    pending = os.fspath(path).split("/")[::-1]
    resolved = "/"
    # None marks a symlink whose target is still being traversed.
    seen = {}
    while pending:
        part = pending.pop()
        if part is None:
            seen[pending.pop()] = resolved
            continue
        if part in ("", "."):
            continue
        if part == "..":
            resolved = resolved[:resolved.rindex("/")] or "/"
            continue
        candidate = resolved.rstrip("/") + "/" + part
        if candidate in seen:
            resolved = seen[candidate] or candidate
            continue
        try:
            if not stat.S_ISLNK(os.lstat(candidate).st_mode):
                resolved = candidate
                continue
            target = os.readlink(candidate)
        except OSError:
            resolved = candidate
            continue
        if target.startswith("/"):
            resolved = "/"
        seen[candidate] = None
        # Cache the target after all its components have been processed.
        pending.extend((candidate, None))
        pending.extend(reversed(target.split("/")))
    return pathlib.Path(resolved)


def resolve_link_target(path: pathlib.Path) -> pathlib.Path:
    dest = pathlib.Path(os.path.realpath(path))
    if os.name == "posix" and sys.version_info < (3, 13):
        # Match the old Path.resolve() loop check even for paths outside the repo.
        # Keep the old resolution for paths that passed it.
        try:
            dest.stat()
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                return realpath_preserving_loops(path)
    return dest


def main() -> int:
    listing = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard", "*.md"],
        capture_output=True, check=True, env={**os.environ, "LC_ALL": "C"},
    )
    failures = []
    for line in os.fsdecode(listing.stderr).split("\n"):
        match = DIRECTORY_WARNING.fullmatch(line)
        if match:
            directory, reason = match.groups()
            if not directory.startswith(SKIP_PREFIXES):
                failures.append(f"{directory}: cannot read: {reason}")

    files = []
    for rel in os.fsdecode(listing.stdout).split("\0")[:-1]:
        if rel.startswith(SKIP_PREFIXES):
            continue
        try:
            (REPO / rel).lstat()
        except (FileNotFoundError, NotADirectoryError):
            # The index can still list paths removed from the working tree.
            continue
        except OSError:
            # Let read_markdown report the error encountered while reading.
            pass
        files.append(rel)

    unreadable = set()
    anchor_cache = {}

    def read_markdown(rel: str):
        if rel in unreadable:
            return None
        try:
            return (REPO / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            reason = exc.strerror if isinstance(exc, OSError) else str(exc)
            unreadable.add(rel)
            failures.append(f"{rel}: cannot read: {reason}")
            return None

    def anchors_of(rel: str):
        if rel not in anchor_cache:
            text = read_markdown(rel)
            anchor_cache[rel] = headings(text) if text is not None else None
        return anchor_cache[rel]

    for rel in files:
        text = read_markdown(rel)
        if text is None:
            continue
        path = REPO / rel
        for lineno, target in links(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("//"):
                continue  # external scheme
            file_part, _, anchor = target.partition("#")

            if not file_part:                       # same-file anchor
                dest_rel, dest_anchors = rel, anchors_of(rel)
            else:
                dest = resolve_link_target(path.parent / file_part)
                try:
                    dest_rel = str(dest.relative_to(REPO))
                except ValueError:
                    continue                        # outside the repo
                try:
                    dest.stat()
                except (FileNotFoundError, NotADirectoryError):
                    failures.append(f"{rel}:{lineno}: link target does not exist: {target}")
                    continue
                except OSError as exc:
                    failures.append(f"{rel}:{lineno}: cannot check link target: {target}: {exc.strerror}")
                    continue
                if not anchor:
                    continue
                if dest.suffix != ".md":
                    continue
                dest_anchors = anchors_of(dest_rel)

            if anchor and dest_anchors is not None and anchor not in dest_anchors:
                failures.append(
                    f"{rel}:{lineno}: anchor not found: {target}"
                    f"  (見出しが改名された可能性。{dest_rel} の見出しを確認)"
                )

    for f in failures:
        print(f"check-links: {f}", file=sys.stderr)
    if failures:
        return 1
    print(f"check-links: {len(files)} files, all intra-repo links resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
