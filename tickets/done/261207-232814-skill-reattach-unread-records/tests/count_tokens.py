"""1つ目の AC: ファイルの token 数を、実際の tokenizer で数える（`claude -p` の usage の差）。

使い方（repo のルートで）: python3 <このファイル> <パスか、<commit>:<パス>> [モデル]
本物の claude を動かすので、通常の試験では回さない（ログインが要り、計算料金がかかる）。

1つの空の一時ディレクトリで、設定・道具・MCP を外した claude を2回動かす。1回目は短い問いだけ、2回目はファイルの本文のあとに
同じ問いを置く。usage の input・cache_creation・cache_read の合計の差が、ファイルの token 数（問いとつなぐ改行1つを含む）。
送るのはファイルの本文と問いだけで、出すのは数とモデルの名前だけ（認証の値は出さない）。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

QUESTION = "Reply with the single word OK."


def run(prompt, model, empty):
    command = ["claude", "-p", "--output-format", "json", "--safe-mode", "--tools", "",
               "--strict-mcp-config", "--no-session-persistence",
               "--system-prompt", "You reply with the single word OK."]
    if model:
        command += ["--model", model]
    done = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=empty, timeout=600)
    if done.returncode != 0:
        sys.exit(f"claude failed rc={done.returncode}")
    result = json.loads(done.stdout)
    usage = result["usage"]
    total = sum(usage.get(name, 0) for name in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return total, sorted(result.get("modelUsage", {}))


def read(spec):
    if Path(spec).is_file():
        return Path(spec).read_text(encoding="utf-8")
    return subprocess.run(["git", "show", spec], capture_output=True, text=True, check=True).stdout


def main(spec, model=""):
    text = read(spec)
    # 2回とも同じ空のディレクトリで動かす（claude が送る作業ディレクトリの名前の長さが、差に入らないように）。
    with tempfile.TemporaryDirectory() as empty:
        base, models = run(QUESTION, model, empty)
        full, more = run(text + "\n" + QUESTION, model, empty)
    print(json.dumps({"file": spec, "chars": len(text), "utf16_units": len(text.encode("utf-16-le")) // 2,
                      "claude_code_estimate": round(len(text.encode("utf-16-le")) // 2 / 4),
                      "base_input_tokens": base, "with_file_input_tokens": full, "file_tokens": full - base,
                      "models": sorted(set(models) | set(more))}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
