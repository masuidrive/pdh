"""2つ目の AC: Claude Code 2.1.334 で、要約（/compact）のあとに付け直されたスキルの本文が、SKILL.md を最後まで含むかを見る。

使い方（repo のルートで）: python3 <このファイル> skills/pdh/SKILL.md
本物の claude を動かすので、通常の試験では回さない（ログインが要り、計算料金がかかる）。認証の値は表示しない。

この repo の外の一時ディレクトリに使い捨ての project を作り、`.claude/skills/pdh-copy/` に渡した SKILL.md の写しを、
`.claude/skills/big-skill/` に 24,000 文字を超える試験用のスキル（切り方が今も効いているかを見る比べる側）を置く。
1つの process に `/pdh-copy`・`/big-skill`・`/compact`・短い問いを stream-json で送り、要約のあとの transcript の
`invoked_skills` を読む（スキルを覚えているのは1つの process の中だけで、`--resume` で process を分けると付け直されない）。
一時ディレクトリと transcript は消さない。出力には手元のパスを出さない。
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "2.1.334"
MARK = "[... skill content truncated for compaction"
CUT = 20000  # Claude Code 2.1.334 が切ったあとの長さ（印を含む。UTF-16 の単位）
END = "最後の行: 末尾まで残ったかを見る印 ZQX-END"
LINE = "この行は要約のあとに付け直されるスキルの長さを試すための日本語の文である。"
MESSAGES = ("/pdh-copy 何もせず OK とだけ答えてください", "/big-skill", "/compact", "OK とだけ答えてください")


def units(text):
    return len(text.encode("utf-16-le")) // 2


def body(skill):
    """SKILL.md の frontmatter を除いた本文。"""
    return re.sub(r"\A---\n.*?\n---\n", "", skill, count=1, flags=re.S).strip()


def big_skill():
    lines = ["---", "name: big-skill", "description: 試験用の長いスキル。呼ばれたら OK とだけ答える。", "---", ""]
    index = 0
    while units("\n".join(lines)) < 24000:
        index += 1
        lines.append(f"{index:04d} {LINE}")
    return "\n".join([*lines, END]) + "\n"


def main(path):
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    skill = Path(path).read_text(encoding="utf-8")
    project = Path(tempfile.mkdtemp(prefix="pdh-compact-")).resolve()
    for name, text in (("pdh-copy", skill), ("big-skill", big_skill())):
        (project / ".claude/skills" / name).mkdir(parents=True)
        (project / ".claude/skills" / name / "SKILL.md").write_text(text, encoding="utf-8")
    sent = "".join(json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n"
                   for text in MESSAGES)
    done = subprocess.run(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                           "--setting-sources", "project", "--tools", "", "--strict-mcp-config"],
                          input=sent, capture_output=True, text=True, cwd=project, timeout=1800)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    session = next(event["session_id"] for event in events if event.get("type") == "system" and event.get("subtype") == "init")
    transcript = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project)) / f"{session}.jsonl"
    records = [json.loads(line) for line in transcript.read_text(encoding="utf-8").splitlines() if line.strip()]
    boundary = next(index for index, record in enumerate(records)
                    if record.get("type") == "system" and record.get("subtype") == "compact_boundary")
    attached = [record["attachment"] for record in records[boundary:]
                if (record.get("attachment") or {}).get("type") == "invoked_skills"]
    contents = {entry["name"]: entry["content"] for entry in attached[0]["skills"]} if attached else {}
    copy, big = contents.get("pdh-copy", ""), contents.get("big-skill", "")
    last = re.findall(r"[^。\n]+。", body(skill))[-1]
    checks = {
        "version": version == VERSION,
        "claude_exit_zero": done.returncode == 0,
        "invoked_skills_after_compact": bool(attached),
        "copy_has_whole_body": body(skill) in copy,
        "copy_has_last_sentence": last in copy,
        "copy_has_no_mark": MARK not in copy,
        "big_is_cut_to_limit": units(big) == CUT,
        "big_ends_with_mark": big.rstrip().endswith("if you need the full text]") and MARK in big,
        "big_lost_its_end": END not in big,
    }
    print(json.dumps({"claude_version": version, "skill_units": units(skill), "body_units": units(body(skill)),
                      "copy_units": units(copy), "big_source_units": units(big_skill()), "big_units": units(big),
                      "last_sentence": last, "checks": checks}, ensure_ascii=False))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
