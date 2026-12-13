---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "読み手が rescope と判定したときに戻る先を言う status と next の文は、AC の変え方を選んでもらう依頼を pdh.py request open で開くよう案内する（GitHub issue 207）"
created_at: "2026-12-13T15:53:47Z"
started_at: 2026-12-13T15:58:57Z # Do not modify manually
closed_at: 2026-12-13T16:11:06Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# 読み手が rescope と判定したときに戻る先を言う status と next の文は、AC の変え方を選んでもらう依頼を pdh.py request open で開くよう案内する

GitHub issue 207（本文は監督が書いたもので、依頼者の言葉ではない）: 反例の読み手か差分の読み手が `rescope`（AC の文を変える必要がある）と判定すると、`pdh.py status`・`pdh.py next` は agent の番を返し、`rescope` は PDH-agree-scope に戻るとだけ言う。AC の変え方を人に選んでもらう依頼を `pdh.py request open` で開くようには案内しない。USAGE.md の「実装中にACを見直すとき」の順では、AC を変える前に人に聞くので、実際に問いを開くのはこの番になる。案内のとおりに動く PM は問いを会話に直接書くことがあり、そうなると問いと返事が `requests.md` に残らない。GitHub issue 187（再合意を求める番に同じ案内が無い。12/13 に閉じた）と同じ形で、この番は issue 187 の番より前に来る。

依頼者は 12/12 に起票を決め、「GitHub issue 187 のチケットが閉じたときに見直す」とした。issue 187 は 12/13 に閉じ、監督が着手を決めた（監督の決まり「見直しの時期が来た issue は、監督が始めるかを決める」。依頼者の答えではない）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、足す仕組みとコードは AC に要る最小にする。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)

## 結果

反例の読み手か差分の読み手の判定が `rescope` のときの進め方を言う `pdh.py status`・`pdh.py next` の文（直す前は「`rescope` は PDH-agree-scope（に）戻る」とだけ言っていた4か所）は、どれも、元の AC を保つ案と変える案を選んでもらう依頼を `python3 pdh/scripts/pdh.py request open --file <質問のファイル>` で開いて返された `<request>` を会話に出すよう言い、その依頼をすでに開いたか返事を `pdh.py request close` で残してあるなら開かないよう言い、変更を選ぶ返事なら PDH-agree-scope に戻るよう言うようにした。step と waiting は今と同じ。

- 製品の変更: `scripts/pdh_status.py` に共通の文 `RESCOPE_GUIDANCE` と、差分用の `DIFF_REVIEW_GUIDANCE`・反例用の `COUNTEREXAMPLE_GUIDANCE` を置き、4か所（`pdh_status.py` の差分と反例の番、`pdh_next.py` の差分全体と反例の読み手の結果を受け取った番）がそれを使う。判定が `rescope` かを見分けるコードは足していない。同じ文の写しが2組から1組に減った。試験は `tests/gate/test_pdh_status.py` に1つ足し、2つの assert を新しい文に合わせた。
- 確かめたこと: 直したあとの版で3つの試験が通り、初回合意の版の scripts では5か所すべて落ちた。反例の読み手は反例を選ばず、差分の読み手の指摘は無かった。全体試験は 40a56622 で通った。
- 合意: Q890=1（記録の Q1）は、監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。
- 扱わなかったこと: `rescope` の行を commit した番の step を PDH-agree-scope に移すこと、`request open` を使わずに会話へ直接書いたことを数える仕組み、`github-bot/`。反例の読み手がいちばん近いとした場面（直したあとに next が修正の差分の読み手を起こすと、反例の read-used の案内を出力から落とす）は直す前の版でも同じで、起票も known-limits への記入もしない。
