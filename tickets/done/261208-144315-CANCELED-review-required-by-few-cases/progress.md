# 経過

## 4つの仕組みが止めた場面と、止めずに済んだはずの場面（issue のやることの1つ目）

調べた範囲: `tickets/done/` の33件（12/05〜12/08 に閉じた pdh 自身のチケット）の `requests.md`・`progress.md`・`workers.json`・`evidence.md` と git の履歴、その PM と worker の Claude Code の会話の記録（監督の会話1本と subagent 282 本、worker と読み手の checkout 112 か所の記録）。ベンチ（12/04 の5本と run102c）と 12/01〜02 に作ったときの実走は、起きうる失敗の例として別に書く（依頼者の決め方: ベンチの1回の結果は決める理由にも先送りの理由にもしない）。調べた main は 6185746。

### 1. Stop hook を全製品に登録すること（今もある）

- 実チケット33件: hook は PM の返答の終わりに1回も走っていない。33件の PM はどれも監督の会話の subagent（pm-125b など）で、hook は subagent の中では何もしない作り（`scripts/pdh-stop-hook.py` の 322〜328 行、INSTALL.md の「次のどれかなら何もしない」）。監督の会話の作業場所は ticket.sh の repo なので、pdh の `.claude/settings.json` も読み込まれない。監督の会話と subagent の記録の `stop_hook_summary` に `pdh-stop-hook.py` は0回。worker と読み手の checkout の記録では hook は走ったが、`PDH_WORKER` があるので何も出していない（出力ありは0回）。→ 止めた場面 0、止めずに済んだはずの場面 0。
- hook が止めようとする失敗（agent の番か worker の終了待ちのまま、黙って返答を終える）は、33件で少なくとも4回起きた。どれも subagent の PM で hook は走らず、監督の見張りか依頼者が気づいて再開させた（監督の作業記録の 122・153・181・218 番）。
  - 261206-161232-suite-runs-once-per-tree（pm-113）: 全体試験が通り suite-pass を書いたあと約7時間止まっていた。依頼者の「つづきは？なんでとまってる？」で気づいた。
  - 261206-030741-release-skips-repo-product-files（pm-126）: AC の読み手 ac-read-1 の終わりを待ったまま止まっていた。
  - 261207-055855-target-shape-table（pm-131）: 全体試験を裏で回して止まり、終わってから約14分動かず、監督が知らせて再開した。
  - 261207-231030-ac-range-closed-before-agreement（pm-143）: 全体試験の終わりを待ったまま止まり、index を塞いでいた。
- ベンチ（12/04 の5本。ベンチの道具が残した Stop hook の判定の記録）: 止めた8回のうち6回は `<report>`（今は無い）。残る2回は正しく止めた: c-truncate の worker の終了待ち（止まっていたら会話が終わっていた）と、a-split の基準の全体試験の待ち。run102c（pdh 自身を製品にした実走）では、会話で触っていない別件の止まったチケットを見て2回誤って止め、そこから要らない質問が1回出た（GitHub #112 で 12/04 に直した）。
- 作ったとき: commit 781b57f で `claude -p` を2回動かし、hook が止めて agent が続けた。PR 98 の実走で「いまの状況を教えて」とだけ聞くと、hook のある2回は続きの作業へ進み、hook の無い2回は答えて終わった。Codex では利用者が信頼するまで hook は走らない（GitHub #114 で利用者が /hooks で信頼する形に変える途中）。
- 費用: hook 461 行、`tests/test_stop_hook.py` 667 行、`migration.py` の登録、`install.py` の Codex の信頼（#114 で変わる）、INSTALL.md の「Stop hook」の節、`status` の hook 向けの出力（`asked:`・`candidate:`・`moved-worktree:`）、PDH 自身の known-limits の5行。

### 2. 初回合意に人の明示の答えを求める検査（今もある）

- 実チケット33件: 止めた場面 0。git の履歴で足された `first-agreement` の行 41 行は、どれも3つ目の欄に答えがあった。PM の記録に、実際のチケットで `status` が「初回合意に人の明示回答の欄が無いか空」を返した場面、gate が「人の明示回答が無い」で止めた場面は無い（その文が出てくるのは、試験の中と、コードや scope を読んだ所だけ）。
- 33件のうち25件の欄は「監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）」と書いてあり、検査を通った。依頼者が自分で合意に答えたのは8件（261205-140656-pdh-manifesto、261206-030741-release-skips-repo-product-files、261206-051255-worker-record-keeps-local-values-out、261206-103843-hand-edited-agents-md、261206-134200-check-against-ac-after-agreement、261207-010350-pm-writes-final-report、261207-232814-skill-reattach-unread-records、261207-234337-suite-runs-as-dot-slash）。検査は欄が空でないことだけを見るので、誰が答えたかは見分けない（PR 96 の本文、`status` の note、docs/known-limits.md の14行目）。誰が答えたかが記録に残ったのは、PM が欄に書いたから。→ 止めずに済んだはずの場面 0（止めた場面が無い）。
- 作ったとき: commit 8b35a2d「事例は1件だが、作者の計画に沿って必須の検査にした。報告された場面そのもの（agent が人に聞かずに進む会話）は再現していない」。
- この検査だけが止める場面を、使い捨ての clone（main 82e3e14）で確かめた。AC・ac-check・ac-read の行のあとに答えの欄が空の `first-agreement` の行を commit し、合意を聞く依頼を `pdh.py request open` で開いたチケットで、今の `status` は `step=PDH-agree-scope waiting=human` を返し、実装を案内しない。`pdh.py` の検査から「答えが空」の条件だけを外した写しでは、同じ記録で `step=PDH-implement-change waiting=human` になり、`needs:` に「返事を待つあいだに進められる作業: 実装は worker が行う。…next --request <依頼ファイル> を実行する」と出た。欄に何か書いた行は、検査があっても無くても通る。
- 再合意（`re-agreement`）と完了承認（`approval`）の行にも同じ形の答えの欄があり、空でないことを見ている。issue 101 の一覧には無い。

### 3. `<report>` を出していない返答を hook で止めること（今は無い）

- 12/07 に依頼者が GitHub #115 で決めてやめた（チケット 261207-010350-pm-writes-final-report、commit 09660c8）。#115 の記録では、ベンチと実走の6本で PM を止めた13回のうち8回がこの判定で、止められる直前に PM は自分の言葉で経過を伝えていた。今の main の `scripts/pdh-stop-hook.py`・`scripts/pdh_next.py`・`scripts/pdh_status.py` に `<report>` を扱う所は無い（grep で確かめた）。→ このチケットでは扱わない。

### 4. 人への依頼を `pdh.py request` で記録すること（今もある）

- 記録を必須にしているのは Stop hook の2か所: (a) 返答の `<request>` の番号が記録に開いている依頼として無ければ1回止めて `request open` を求め、そのあとはその `<request>` を数えない（`scripts/pdh-stop-hook.py` の 398〜410 行）、(b) 人の番なのに記録に依頼が無ければ（`status` の `asked: none`）1回止めて聞かせる（412〜421 行）。
- 実チケット33件: hook が走っていないので、2か所が止めた回は0。それでも33件すべてに `requests.md` があり、開いた依頼は 114 件（合意 57、完了承認 39、問い 13、読み直しの上限 5。宛先はすべて人間）。`status` が人の番のたびに `needs:` で `request open` を案内している。ベンチの5本と run102c でも2か所が止めた回は0。
- 記録はほかの仕組みが使う: 開いている人間宛ての依頼で `status` が人の番を返す、読み直しの上限を超えて読み手を起こすのは reason=reread-limit の閉じた依頼があるときだけ（AGENTS.md の「上限に達したときの出口」）、合意と承認の返事を記録に反映する案内。この使い方は AGENTS.md の上限の決まりで残るので、問いに入れない。
- (a) を外したときに開く道を、使い捨ての clone で確かめた。current-ticket のリンクがあり agent の番のチケットで、記録していない手書きの `<request id="Q9">` を書いた返答に、今の hook は1回目に「記録に開いている依頼としてありません」で止め、2回目からは agent の番として止めた（1/3、2/3）。照合を外し、閉じていない `<request>` があれば通す写し（9a99e6d の前の形）では、1回目から通した。
- 作ったとき: 9a99e6d「きっかけ: 作者の決定。…実走1件では、key を断られたあと PM が答え済みの問いを作り直し、gate の外で merge する案まで出した」。hook の2か所が要る場面は再現していない。

## 決めたこと

- PM が選んだ: `<report>` の hook は扱わない。今の main に無く、12/07 に依頼者が GitHub #115 でやめると決めたため（依頼者の決定で1つに決まる）。
- PM が選んだ: 依頼の記録の使い方のうち、`status` が開いている依頼で人の番を返すこと、読み直しの上限を超える読み手を人の返事の記録で起こすことは、問いに入れない。AGENTS.md の「差し戻し・読み直し・やり直しの輪には、回数の上限と、上限に達したときの出口を必ず設ける。出口は、人に聞くか…上限は人が従う文ではなく、`scripts/` が数える形で持つ」で残ることが決まるため。
- PM が選んだ: 再合意と完了承認の行の答えの欄は、このチケットで扱わない。issue 101 の一覧に無く、AC に要る以上の範囲になるため（Brief の費用の行、PRINCIPLES.md の3）。
- 依頼者に聞く: Stop hook の登録（会話の Q480＝記録の Q1）、依頼の記録を Stop hook で求める2か所（Q481＝Q2）、初回合意の答えの欄の検査（Q482＝Q3）。3つとも作者が決めた仕組みか、作者の方針（12/01「プロンプトよりしくみ！」）で入った仕組みで、外すと開く道があり、Brief・PRINCIPLES.md・AGENTS.md・依頼者の決まりで1つに決まらない。会話に出す形はチケットの `tmp/Q480.md`〜`tmp/Q482.md`。
- AC はまだ書かない。PM の推奨は3つとも「残す」で、その場合は製品を変えない。依頼者がどれかで外すか勧める形を選んだら、その変更の AC を書き、`ac-check`・`ac-read` を経て合意を聞き直す。

## 利用者が判断すること

- 依頼者は、3つの仕組みを残すか、勧める形に戻すか、外すかを選ぶ。判断に響く失敗は、残した仕組みが実チケットで一度も止めていないことを見落として費用を払い続けること（Brief の費用の行）と、外した仕組みが止めていた失敗（agent が自分の番で黙って止まる、記録しない質問、人の返事の前に実装へ進む）が起きること（Brief の「答えたあとは見張らずに待てる」と許せない失敗「合意していない AC で作られる」）。
- request | Q1 | open | human | PDH GitHub issue 101（必須にした仕組みの見直し）: Stop hook を、PDH を入れたすべての製品に登録したままにするかを決めてください。
- request | Q2 | open | human | PDH GitHub issue 101（必須にした仕組みの見直し）: 人への依頼を `pdh.py request` で記録することを、Stop hook で求め続けるかを決めてください。
- request | Q3 | open | human | PDH GitHub issue 101（必須にした仕組みの見直し）: 初回合意の行の答えの欄が空なら止める検査を、残すかを決めてください。
- 依頼 Q1・Q2・Q3 は、会話の Q480・Q481・Q482 にあたる。会話に出す形はチケットの `tmp/Q480.md`・`tmp/Q481.md`・`tmp/Q482.md`
- request | Q1 | closed | Q480=1（依頼者が会話で答えた。原文: Q480=1 Q481=1 Q482=1 Q467=1）
- request | Q2 | closed | Q481=1（依頼者が会話で答えた。原文: Q480=1 Q481=1 Q482=1 Q467=1）
- request | Q3 | closed | Q482=1（依頼者が会話で答えた。原文: Q480=1 Q481=1 Q482=1 Q467=1）
- 依頼者が3つとも残すと決めた。製品は変えない
- 監督の Claude が、このチケットを `close --no-merge` で done に入れたのは誤りだった（製品を変えずに終えたので、`-CANCELED-` の付かない done の記録は `pdh/checks/closed-with-acceptance.sh` で suite-pass を求められ、そのあと start したチケットの全体試験と close が止まった。GitHub #178）。`ticket.sh cancel` と同じ形（ディレクトリの名前の `-CANCELED-`、canceled_at、description の [CANCELED]）に直した。依頼者の決定（3つとも残す、製品は変えない）は変わらない
