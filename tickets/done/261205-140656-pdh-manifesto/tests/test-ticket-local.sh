#!/usr/bin/env bash
set -euo pipefail

ticket_dir=$(cd "$(dirname "$0")/.." && pwd -P)
repo=$(git -C "$ticket_dir" rev-parse --show-toplevel)
python=$(command -v python3)
release=$("$ticket_dir/tests/make-release-copy.sh")
product=$(mktemp -d "$ticket_dir/tmp/product.XXXXXXXX")
trap 'rm -rf "$product" "$release"' EXIT

git -C "$product" init -q
printf '# 試験用の製品\n' > "$product/product-brief.md"
git -C "$product" add product-brief.md
commit_product() {
    git -C "$product" -c user.name='PDH Test' -c user.email='pdh@example.invalid' \
        -c commit.gpgSign=false -c core.hooksPath=/dev/null commit -qm "$1"
}
commit_product 'Product Brief'
# 実機の Codex を起動せず、導入先にできたファイルを調べる。
PATH=/usr/bin:/bin "$python" -B "$release/install.py" --target "$product"
git -C "$product" add -A
commit_product 'Install PDH'

assert_current() {
    local target=$1
    "$python" -B "$release/install.py" --target "$target" --check > "$product/.git/pdh-check"
    printf 'PDH already up to date\n' | cmp - "$product/.git/pdh-check"
}
assert_current "$product"
assert_current "$repo"

"$python" -IB - "$repo" "$product" "$release" "${ticket_dir##*/}" <<'PY'
import json
from pathlib import Path
import re
import subprocess
import sys

repo, product, release = map(Path, sys.argv[1:4])
ticket = sys.argv[4]
read_brief = "作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。"
principles = "PRINCIPLES.md"

def agreed(name):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"1f5d9d40ad49649badfb75204c732315f8174925:tickets/{ticket}/{name}"])

# AC1。合意版の引用を展開し、配布元と導入先の本文をバイト単位で比べる。
section = agreed("ticket.md").split("## 原則の本文（案）\n".encode(), 1)[1].split(b"\n## ", 1)[0]
expected = re.sub(rb"(?m)^> ?", b"", re.search(rb"(?m)^>[^\n]*(?:\n>[^\n]*)*\n", section)[0])
for path in (repo / principles, release / principles, product / "pdh" / principles):
    assert path.read_bytes() == expected, path

# AC2。見出しの直後に目的とリンクがあり、配布元でも導入先でもリンクが開ける。
heading = "# Brief の利用場面を完成させる"
opening = (
    "\n\n全ては、Brief を最小のコストで実現するために作業する。"
    "\n\n[PDH 原則](../../PRINCIPLES.md)\n"
)
for root in (repo, product / "pdh"):
    skill = root / "skills/pdh/SKILL.md"
    assert skill.read_text().split(heading, 1)[1].startswith(opening), skill
    assert (skill.parent / "../../PRINCIPLES.md").resolve(strict=True) == root / principles, skill

# AC3・AC5。新規導入先の各ファイルは案内の1行だけ。PDH 自身では配布物とルートが一致する。
for name in ("CLAUDE.md", "AGENTS.md"):
    assert (product / name).read_bytes() == (read_brief + "\n").encode(), name
    project_document = (repo / name).read_bytes()
    assert project_document.splitlines().count(read_brief.encode()) == 1, name
    assert (repo / "pdh" / name).read_bytes() == project_document, name
for target in (product, repo):
    lock = json.loads((target / ".pdh-install.lock").read_text())
    assert not ({"CLAUDE.md", "AGENTS.md"} & lock["files"].keys()), target
    for directory in ("pdh/pdh", "pdh/tickets"):
        assert not (target / directory).exists(), target / directory
assert "[PDH 原則](PRINCIPLES.md)" in (repo / "README.md").read_text().splitlines()[4]

# AC6。合意した行を節の中で照合する。
criteria = [line for line in agreed("scope.md").decode().splitlines() if line.startswith("- ")]
rule = re.findall(r"「([^」]+)」", criteria[5])[1]
section = (repo / "AGENTS.md").read_text().split("## 配布元で開発するとき\n", 1)[1].split("\n## ", 1)[0]
assert "- " + rule in section.splitlines(), rule
assert "事例が1件だけなら必須にせず、勧める形にする。" not in section
PY
printf '%s\n' 'チケットの試験に合格（AC1・AC2・AC3・AC5・AC6）'
