"""反例の読み手が選んだ場面を試す: pdh のスキルを呼んだあと、長いスキルを N 個呼んでから /compact を打つ。

使い方（repo のルートで）: python3 <このファイル> skills/pdh/SKILL.md <長いスキルの数>
compact_check.py と同じ作りの使い捨ての project と起動で、`/pdh-copy`、`/big1`…`/bigN`、`/compact`、短い問いを1つの process に送り、
要約のあとの `invoked_skills` に付け直されたスキルの名前と長さ、`skillsToReload` に回った名前を出す。判定はしない（観察だけ）。
本物の claude を動かすので、通常の試験では回さない。出力には手元のパスを出さない。
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compact_check import MARK, body, big_skill, units  # noqa: E402


def main(path, count):
    count = int(count)
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=True).stdout.split()[0]
    skill = Path(path).read_text(encoding="utf-8")
    project = Path(tempfile.mkdtemp(prefix="pdh-compact-budget-")).resolve()
    skills = {"pdh-copy": skill}
    for index in range(1, count + 1):
        skills[f"big{index}"] = big_skill().replace("name: big-skill", f"name: big{index}")
    for name, text in skills.items():
        (project / ".claude/skills" / name).mkdir(parents=True)
        (project / ".claude/skills" / name / "SKILL.md").write_text(text, encoding="utf-8")
    messages = ["/pdh-copy 何もせず OK とだけ答えてください", *(f"/big{index}" for index in range(1, count + 1)),
                "/compact", "OK とだけ答えてください"]
    sent = "".join(json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n"
                   for text in messages)
    done = subprocess.run(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                           "--setting-sources", "project", "--tools", "", "--strict-mcp-config"],
                          input=sent, capture_output=True, text=True, cwd=project, timeout=3000)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    session = next(event["session_id"] for event in events if event.get("type") == "system" and event.get("subtype") == "init")
    transcript = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(project)) / f"{session}.jsonl"
    records = [json.loads(line) for line in transcript.read_text(encoding="utf-8").splitlines() if line.strip()]
    boundary = next(index for index, record in enumerate(records)
                    if record.get("type") == "system" and record.get("subtype") == "compact_boundary")
    after = [record["attachment"] for record in records[boundary:] if record.get("attachment")]
    invoked = [entry for attachment in after if attachment.get("type") == "invoked_skills" for entry in attachment["skills"]]
    reload = [{"type": attachment.get("type"), "skillsToReload": found(attachment)} for attachment in after
              if found(attachment) is not None]
    copy = next((entry["content"] for entry in invoked if entry["name"] == "pdh-copy"), "")
    print(json.dumps({
        "claude_version": version, "claude_exit": done.returncode, "big_skills": count,
        "attachment_types_after_compact": sorted({attachment.get("type") for attachment in after}),
        "invoked": [{"name": entry["name"], "units": units(entry["content"]), "cut": MARK in entry["content"]} for entry in invoked],
        "copy_has_whole_body": bool(copy) and body(skill) in copy,
        "skills_to_reload": reload,
    }, ensure_ascii=False))
    return 0


def found(value):
    """The first `skillsToReload` anywhere inside a record."""
    if isinstance(value, dict):
        if "skillsToReload" in value:
            return value["skillsToReload"]
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            result = found(item)
            if result is not None:
                return result
    return None


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
