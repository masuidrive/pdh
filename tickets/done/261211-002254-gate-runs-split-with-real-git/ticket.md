---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "全体試験は macOS で xcrun の中継を通さず git の本体を使い、gate の試験を複数の process に分けて同時に回し、偽の claude と codex を PATH の先頭に置く（GitHub issue 202）"
created_at: "2026-12-11T00:22:54Z"
started_at: 2026-12-11T01:04:30Z # Do not modify manually
closed_at: 2026-12-12T09:53:04Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 全体試験は macOS で xcrun の中継を通さず git の本体を使い、gate の試験を複数の process に分けて同時に回し、偽の claude と codex を PATH の先頭に置く

GitHub issue 202（本文は監督が書いたもので、依頼者の言葉ではない）: macOS で全体試験（`bash scripts/test-all.sh`）を回すと、gate の試験の部分だけで 15〜30 分かかる。時間の大半は試験が呼ぶ `pdh.py` が起こす git で、macOS の `/usr/bin/git` は本体を探して呼ぶ中継（xcrun）なので1回ごとに遅い。gate の試験は1本の process で順に回している。あわせて、gate には偽の `claude`・`codex` を PATH に置かずに `pdh.py next` を呼ぶ関数があり、試験を直して worker を起こすステップまで進むと本物の CLI に届く。

依頼者は 12/11 に会話で Q772=1・Q773=1 と答えて、次を決めた（監督が渡した依頼者の答え）: (1) macOS で xcrun の中継を通さず git の本体を使う直しと、gate の試験を 4〜8 本の process に分けて同時に回す直しを、1枚のチケットで進める。(2) 全体試験を始めるスクリプトが、呼ばれたら名前を出して失敗する偽の claude・codex を PATH の先頭に置く直しも、このチケットに含める。(3) 場面の前半を写す案は GitHub issue 200 が入ったあとに別に決める。status が ready を子の process で起こす件は GitHub issue 203 に起票済みで、このチケットでは扱わない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

- gate の部分（321 件）を `os.cpu_count()` と 8 の小さいほうの数の process に分けて同時に回すようにした（`tools/run-shared-gate.py`。回した名前の集まりを discover の一覧と照らし、fail・error・import の失敗・signal で止まった process を拾う）。`tests/gate/` は変えていない。この macOS で同時に起こして比べると、gate の部分は直す前 1041.8 秒、直したあと 161.1 秒（15.5%）、直したあとの全体試験は 310.4 秒。
- macOS で条件がそろうとき（PATH の git が `/usr/bin/git`、Xcode の本体がある、`/etc/gitconfig` が無い、`init.templateDir` の設定が無い、3つの git の変数が無い）、全体試験の中の git は xcrun の中継を通らずに本体を起こし、結果は `/usr/bin/git` と同じ（`tools/test-all.sh`）。
- 全体試験は偽の `claude`・`codex` を PATH の先頭に置き、呼ばれたら記録して全体試験を失敗にする。今の試験は1回も呼ばなかった。
- 反例の読み手が、利用者の設定の `init.templateDir` が全体試験の中で効かない形を見つけ、依頼者が Q2=1（会話の Q781=1）で AC1 に条件を足すと決め、その形で直した。
- 改訂の前の候補版で、gate の1本が signal 15 で止まった回が1回あり、送り手は分かっていない（改訂のあとの6回では起きていない）。
- 完了の承認: Q3=1（会話の Q782=1）、候補版 0e352b5c。
