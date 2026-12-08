"""3つ目の AC: Claude Code 2.1.334 で、PDH を入れた使い捨ての製品の要約のあとに、PDH の SessionStart:compact の hook の文が入るかを見る。

使い方（この repo の候補版の checkout のルートで）: python3 <このファイル> manual|auto
- manual: `/pdh`・`/big1`〜`/big5`・`/compact`・問いを1つの process に送る。
- auto: `/compact` を送らず、`CLAUDE_CODE_AUTO_COMPACT_WINDOW=60000` を渡して自動の要約を起こす。
本物の claude を動かす（ログインが要り、計算料金がかかる）ので、通常の試験では回さない。`OPENAI_API_KEY` は外して起こし、値は表示しない。

この repo の外の一時ディレクトリに使い捨ての製品を作り、この checkout の `install.py` で PDH を入れて commit する（codex は PATH から外す）。
製品の `.claude/skills/big1`〜`big5` に 24,000 文字を超える試験用のスキルを置き、`--setting-sources project` で製品の設定だけを読ませる。
Stop hook は `PDH_STOP_HOOK=off` で止める（2つ目の AC の「`PDH_STOP_HOOK` の値によらず」も、この回で見る）。
要約のあとの transcript を読み、hook の出力を、登録された command を同じ製品で直接動かした出力と照合する。一時ディレクトリと transcript は消さない。出力には手元のパスを出さない。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = "2.1.334"
MARK = "[... skill content truncated for compaction"
LINE = "この行は要約のあとに付け直されるスキルの長さを試すための日本語の文である。"
SCRIPT = "pdh/scripts/pdh-compact-hook.sh"


def units(text):
    return len(text.encode("utf-16-le")) // 2


def big_skill(name):
    lines = ["---", f"name: {name}", "description: 試験用の長いスキル。呼ばれたら OK とだけ答える。", "---", ""]
    index = 0
    while units("\n".join(lines)) < 24000:
        index += 1
        lines.append(f"{index:04d} {LINE}")
    return "\n".join([*lines, "最後の行"]) + "\n"


def run(args, cwd, env=None, **kw):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=True, **kw)


def without_codex():
    keep = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d and not os.path.exists(os.path.join(d, "codex"))]
    env = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    env["PATH"] = os.pathsep.join(keep)
    return env


def product(release):
    root = Path(tempfile.mkdtemp(prefix="pdh-161-product-")).resolve()
    run(["git", "init", "-q", "--initial-branch=main"], root)
    run(["git", "config", "user.name", "Fixture"], root)
    run(["git", "config", "user.email", "fixture@example.test"], root)
    header = (release / "scripts/test-all.sh").read_text(encoding="utf-8").splitlines()[1].replace("../scripts", "../pdh/scripts")
    (root / "product-brief.md").write_text("# 試験用の製品\n", encoding="utf-8")
    (root / "tickets").mkdir()
    (root / "tickets/README.md").write_text("tickets\n", encoding="utf-8")
    (root / "scripts").mkdir()
    (root / "scripts/test-all.sh").write_text("#!/usr/bin/env bash\n" + header + "\nexit 0\n", encoding="utf-8")
    (root / "scripts/test-all.sh").chmod(0o755)
    run(["git", "add", "-A"], root)
    run(["git", "commit", "-q", "-m", "product"], root)
    done = subprocess.run([sys.executable, str(release / "install.py"), "--target", str(root)], cwd=root,
                          env=without_codex(), capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit("install failed: " + done.stderr.replace(str(root), "<product>")[-2000:])
    run(["git", "add", "-A"], root)
    run(["git", "commit", "-q", "-m", "install PDH"], root)
    for index in range(1, 6):
        (root / f".claude/skills/big{index}").mkdir(parents=True)
        (root / f".claude/skills/big{index}/SKILL.md").write_text(big_skill(f"big{index}"), encoding="utf-8")
    return root


def registered(root):
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    groups = [group for group in settings.get("hooks", {}).get("SessionStart", [])
              if any(SCRIPT in handler.get("command", "") for handler in group.get("hooks", []))]
    codex = root / ".codex/hooks.json"
    codex_events = sorted(json.loads(codex.read_text(encoding="utf-8")).get("hooks", {})) if codex.is_file() else []
    return groups, codex_events


def main(mode):
    release = Path.cwd().resolve()
    version = run(["claude", "--version"], release).stdout.split()[0]
    root = product(release)
    groups, codex_events = registered(root)
    command = groups[0]["hooks"][0]["command"] if len(groups) == 1 else ""
    direct = subprocess.run(command, shell=True, cwd=root / "tickets", capture_output=True, text=True,
                            input=json.dumps({"hook_event_name": "SessionStart", "source": "compact"}),
                            env={**without_codex(), "PDH_STOP_HOOK": "off"})
    messages = ["/pdh 何もせず OK とだけ答えてください", *(f"/big{index}" for index in range(1, 6))]
    if mode == "manual":
        messages.append("/compact")
    messages.append("要約のあとに hook が伝えた文があれば、その文をそのまま1行で答えてください。無ければ NONE と答えてください。")
    sent = "".join(json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n"
                   for text in messages)
    env = {**without_codex(), "PATH": os.environ.get("PATH", ""), "PDH_STOP_HOOK": "off"}
    env.pop("PDH_WORKER", None)
    if mode == "auto":
        env["CLAUDE_CODE_AUTO_COMPACT_WINDOW"] = "60000"
    done = subprocess.run(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                           "--setting-sources", "project", "--tools", "", "--strict-mcp-config"],
                          input=sent, capture_output=True, text=True, cwd=root, timeout=3000, env=env)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    session = next(event["session_id"] for event in events if event.get("type") == "system" and event.get("subtype") == "init")
    transcript = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root)) / f"{session}.jsonl"
    records = [json.loads(line) for line in transcript.read_text(encoding="utf-8").splitlines() if line.strip()]
    edges = [index for index, record in enumerate(records)
             if record.get("type") == "system" and record.get("subtype") == "compact_boundary"]
    compactions = []
    for number, start in enumerate(edges):
        end = edges[number + 1] if number + 1 < len(edges) else len(records)
        attached = [record["attachment"] for record in records[start:end] if record.get("attachment")]
        compactions.append({
            "trigger": (records[start].get("compactMetadata") or {}).get("trigger"),
            "invoked": [entry["name"] for a in attached if a.get("type") == "invoked_skills" for entry in a["skills"]],
            "invoked_cut": [MARK in entry["content"] for a in attached if a.get("type") == "invoked_skills" for entry in a["skills"]],
            "hooks": [a.get("content", "") for a in attached
                      if a.get("type") == "hook_success" and a.get("hookName") == "SessionStart:compact"],
        })
    expected = direct.stdout.strip()
    results = [event.get("result") for event in events if event.get("type") == "result"]
    want = "manual" if mode == "manual" else "auto"
    checks = {
        "version": version == VERSION,
        "claude_exit_zero": done.returncode == 0,
        "one_session_start_compact_item": len(groups) == 1 and groups[0].get("matcher") == "compact",
        "codex_has_no_session_start": "SessionStart" not in codex_events,
        "direct_run_prints_text": direct.returncode == 0 and bool(expected),
        "compacted": any(c["trigger"] == want for c in compactions),
        "pdh_left_out_after_some_compaction": any(c["trigger"] == want and "pdh" not in c["invoked"] for c in compactions),
        "hook_text_after_every_compaction": bool(compactions) and all(c["trigger"] != want or c["hooks"] == [expected]
                                                                       for c in compactions),
        "hook_text_where_pdh_left_out": any(c["trigger"] == want and "pdh" not in c["invoked"] and c["hooks"] == [expected]
                                            for c in compactions),
    }
    print(json.dumps({"mode": mode, "claude_version": version, "codex_hook_events": codex_events,
                      "hook_text": expected, "compactions": compactions, "last_answer": (results or [""])[-1],
                      "checks": checks}, ensure_ascii=False, indent=1))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
