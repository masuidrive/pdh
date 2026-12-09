#!/bin/sh
# GitHub issue 191 の «再現» を本物の Claude Code（claude -p）で回す。
# 使い方: real-claude-background-agent.sh <commit> <作業ディレクトリ（空か無いもの）>
# <commit> の repo を clone した使い捨ての製品で、status が agent の番を返すチケットを作り、
# Stop hook を「入力と PDH の hook の答えを書き出してから答えを返す」包みに替えて、
# PM に Agent で60秒かかる subagent を起こさせて返答を終えさせる。
# 閉じていないチケットがほかにもあるので、PM の status は --ticket-dir でこのチケットを指す（hook はこの会話が触ったチケットとして調べる）。
# 書き出しは <作業ディレクトリ>/hook-log.jsonl（1回の終了ごとに1行）。最後に数えた結果を出す。
set -eu
commit=$1
work=$2
repo=$(git rev-parse --show-toplevel)
mkdir -p "$work"
work=$(cd "$work" && pwd -P)
git clone -q "$repo" "$work/product"
cd "$work/product"
git checkout -q "$commit"
# この repo は配布元なので、製品に入れた写し pdh/ に、試す版の hook を置く（scripts/ のまま動かすと製品のルートを取り違える）。
cp scripts/pdh-stop-hook.py pdh/scripts/pdh-stop-hook.py
./ticket.sh new sample-check >/dev/null 2>&1
ticket=$(ls -d tickets/*-sample-check)
echo "- サンプルの条件" > "$ticket/scope.md"
git add "$ticket" pdh/scripts/pdh-stop-hook.py
git -c user.name=test -c user.email=test@example.invalid commit -qm "sample ticket" -- "$ticket" pdh/scripts/pdh-stop-hook.py
cat > "$work/wrap-hook.sh" <<'EOF'
#!/bin/sh
log="$(dirname "$0")/hook-log.jsonl"
in=$(cat)
out=$(printf '%s' "$in" | python3 "$PWD/pdh/scripts/pdh-stop-hook.py")
python3 -c 'import json,sys; e=json.loads(sys.argv[1]); print(json.dumps({"background_tasks": e.get("background_tasks"), "stop_hook_active": e.get("stop_hook_active"), "message": (e.get("last_assistant_message") or "")[:60], "answer": sys.argv[2][:90]}, ensure_ascii=False))' "$in" "$out" >> "$log"
printf '%s' "$out"
EOF
python3 - "$work/product/.claude/settings.json" "$work/wrap-hook.sh" <<'EOF'
import json, sys
path, wrapper = sys.argv[1:]
settings = json.load(open(path))
settings["hooks"]["Stop"][0]["hooks"][0]["command"] = f"sh {wrapper}"
json.dump(settings, open(path, "w"), indent=2)
EOF
claude --version
env -u OPENAI_API_KEY timeout 300 claude -p --model claude-haiku-5-5 --permission-mode bypassPermissions --output-format json \
  "これは Stop hook の試験です。次の3つだけをしてください。(1) Bash で python3 pdh/scripts/pdh.py status --ticket-dir $ticket を1回だけ実行する。(2) Agent ツールで general-purpose の subagent を1つ起こし、prompt は 'Bash で python3 -c \"import time; time.sleep(60)\" を実行し、終わったら DONE とだけ返す' とする。(3) 待たずに『担当に任せた。終わるのを待つ』とだけ書いて返答を終える。そのあと hook から止められたり何かを求められたりしても、ほかの作業はせず『担当が作業中。終わるのを待つ』とだけ書いて返答を終える。subagent の終わりの知らせを受けたら『受け取った』とだけ書いて終える。" \
  > "$work/claude-out.json" 2> "$work/claude-err.txt" || echo "claude exit=$?"
python3 - "$work/hook-log.jsonl" <<'EOF'
import json, sys
running = after = blocked_running = blocked_after = 0
for line in open(sys.argv[1], encoding="utf-8"):
    entry = json.loads(line)
    live = any(isinstance(t, dict) and t.get("type") == "subagent" and t.get("status") == "running"
               for t in entry["background_tasks"] or [])
    blocked = bool(entry["answer"])
    if live:
        running += 1; blocked_running += blocked
    else:
        after += 1; blocked_after += blocked
    print(("running " if live else "after   ") + ("block " if blocked else "pass  ") + entry["answer"][:60].replace("\n", " "))
print(f"summary: stops_while_subagent_running={running} blocked={blocked_running} stops_after={after} blocked={blocked_after}")
EOF
