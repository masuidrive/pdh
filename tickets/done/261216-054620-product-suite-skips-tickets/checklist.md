## 利用場面の試験計画
- [x] 製品の持ち主の場面: PDH を入れた製品の人が `pdh/INSTALL.md` の全体試験の段落だけを読み、そこにある例の2つのコマンドを自分の `scripts/test-all.sh`（PDH の1行のあと）の前後の比較にそのまま写す。照合する事実は、段落に AC 1 の (1)〜(3) があり、28 行の「比較を書く必要はありません」の文が残っていること。例のコマンドが写した台本でそのまま動かない（引用符の崩れ、`<始めの HEAD>` の置き換え方が分からない）なら失敗
  basis: INSTALL.md 28〜35 行に AC 1 の (1)〜(3) があり 28 行の文が残る。例の2つのコマンドを ticket test の台本にそのまま写して動いた（引用符は単引用符のまま、`<始めの HEAD>` は台本で `$before_head` に置き換えた）
- [x] 使い捨ての製品の repo で閉じる版の配布元を `install.py --target` で入れ、`./ticket.sh start` した worktree で、`request open` で依頼を1つ開き、偽の `claude` の読み手を `worker start` で起こし、その `rc.txt` ができるまで待ってから、本体の途中で `request close` と `worker wait` を打つ（チケットの試験 `tests/test-ticket-local.sh`）。照合する事実は、`tickets/` を除いて比べる台本の終了値0と、含めて比べる台本の終了値1と挙がったパス（`workers.json`・`requests.md`・`progress.md`）、`git log` で close の commit が本体の途中に入ったこと。close の commit や `workers.json` の変化が本体の後になる（場面が起きていない）なら試験として失敗
  basis: `./pdh/scripts/test-ticket-local.sh` 終了値0。含める台本は終了値1で workers.json・requests.md・progress.md を挙げ、除く台本は終了値0。close の commit は始めの HEAD の子孫、wait の前後で workers.json が変わった
- [x] 仮定: `worker wait` が `workers.json` を書くのは偽の CLI が終わって状態が変わったときだけ（`scripts/pdh_worker.py` の `wait`）。試験では `rc.txt` を待ってから wait を打ち、wait の1行目が `DONE` か `EMPTY` であることを確かめる
  basis: ticket test で `rc.txt` を待ってから wait を打ち、1行目は DONE。wait の前は workers.json が変わらず、wait のあとで変わった（scripts/pdh_worker.py の wait のとおり）
- [x] 閉じる版で `docs/known-limits.md` に合意の依頼に載せた行が1行あり、`git diff main...HEAD --stat` で `tickets/` の外は `INSTALL.md` と `docs/known-limits.md` だけ、`bash scripts/test-all.sh` が終了値0（claude・codex を PATH から外し OPENAI_API_KEY を外す）
  basis: known-limits の行は合意の文面と一致（6欄）、tickets/ の外の差分は INSTALL.md と docs/known-limits.md だけ、suite-2 が 6e9bc3a7 で exit 0（claude・codex は next の全体試験の PATH にあったが通った）
