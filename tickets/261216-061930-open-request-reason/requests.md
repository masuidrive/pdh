## Q1 open | human | 2026-12-16T06:28:00Z#human-agreement | pdh（GitHub issue 220）: 人宛ての依頼が開いているときの next の1行目の reason の直し方を選び、AC に合意してください（会話の Q1100）
    pdh（GitHub issue 220）: 人宛ての依頼が開いているときの `next` の1行目の reason の直し方を選び、AC に合意してください（会話の Q1100）
    
    ## 件名
    
    PDH の配布元、チケット 261216-061930-open-request-reason（GitHub issue 220）。人宛ての依頼が開いているあいだに落ちた全体試験を受け取ると、`pdh.py next` の1行目が `waiting=human reason=test-failed` になる件の直し方を選び、AC に合意してください。
    
    ## 背景と理由
    
    ### 依頼者がすでに決めた向き（写し）
    
    - 依頼者の言葉（監督が渡したもの）:「バグチケは全部進めて」。
    - issue 220 の本文（監督が書いたもので、依頼者の言葉ではない）:「本来は、人の番である理由（開いている依頼）と、全体試験の失敗がそれぞれ分かる出力になるはずである」。PM がこの行を「全体試験が落ちたので人の判断を待つ」と読んで回し直さずに止まると、依頼者が答えるまで回し直しが遅れる（その製品では全体試験1回 25〜50 分）。
    
    ### 確かめたこと
    
    - 今の main（8a762cc0）でも起きる。使い捨ての repo で、落ちた全体試験を受け取ったあと人宛ての依頼を開いて `next` を呼ぶと、`PDH-check-readiness` の番でも、issue と同じ `PDH-review-counterexample` の番でも、1行目が `did=ran-test waiting=human reason=test-failed next=write-record`（終了コード 10）だった。`--to browser-agent` の依頼だけなら `waiting=agent reason=test-failed`（終了コード 0）。
    - 原因は `scripts/pdh_next.py` の `main` の1か所。人宛ての依頼が開いていると `waiting=` だけを `human` に替え、`reason=` には agent の番の理由をそのまま出す。同じ所を通るので `test-failed` に限らず、ほかの agent の番の理由（既存の試験が見ている `needs-request` など）でも同じ形になる。直前に閉じた issue 225 の変更（ベースが進んでいるときの `test-failed`）も同じ所を通る。
    - この repo の `scripts/`・`checks/` には、1行目の `reason=` を読んで動くコードは無い。製品の側の agent や手順が `reason=test-failed` を読んでいるかは分からない。
    
    ### PM が解釈して足したこと
    
    - 人の番であること（`waiting=human`、終了コード 10）は変えない。issue も、人の番である理由が分かることを求めている。
    - 直すのは、人宛ての依頼が開いているために今 `waiting=` が `agent` から `human` に替わる回だけ。今も `waiting=agent` のままの回（受け取っていない worker の結果がある回、開いた AC などで止まる回）と、もともと人の番の回（`needs-human`・`reread-limit`）、worker を起こした回は今と同じ（AC 3）。
    - 別の進め方を返す役（alternatives-1）に聞いた案: (案1) 下の候補 1、(案2) 続けられる作業がある間は `waiting=agent` を返す（下の候補 3）、(案3) 作らず今の `did:`・`needs:` で運用する（下の候補 4）。
    
    ## 依頼と返し方
    
    ### 候補
    
    1. (推奨) **1行目の reason を `open-request` にし、agent の番の理由は `needs:` の行に添える**（下の AC 1〜6）。例: `waiting=human reason=open-request next=write-record` と、`needs: 開いている依頼: Q5 …（人の返事を待っている）。返事を待つあいだに進められる作業（reason=test-failed）: 上の needs: のとおり`。全体試験が落ちたことは今と同じ `did:`（exit N で止まった）と `needs:`（出力を確認し、next をもう一度実行する）で出る。PM は1行目から「人の番は自分が開いた依頼のため」と分かり、試験の失敗を人に聞かずに回し直せるので、Brief の「答えたあとは見張らずに待てる」と「聞かなくてよいことを聞き」の困り事に当たる。1行目の形（`[reason=<理由>]`）は変わらない。変わるのは、その回の `reason=` の値（`test-failed`・`needs-request` などから `open-request` へ）。記録の移行は無い。
    2. **1行目に欄を1つ足して両方を出す**。例: `waiting=human reason=open-request agent-reason=test-failed next=write-record`。1行目だけで両方の理由が読める。`scripts/README.md` の1行目の形（今は `[reason=<理由>]` だけ）が変わり、1行目を読む側には新しい欄が増える。保守するコードは候補 1 とほぼ同じ。
    3. **続けられる作業がある回は `waiting=agent` を返す**。落ちた全体試験を受け取った回は `waiting=agent reason=test-failed`（終了コード 0）にし、開いている依頼を `needs:` に出す。PM は今の「止まるのは `waiting=human` だけ」のまま回し直す。`status` は同じ場面で `waiting=human` を返すので、`status` と `next` の番が食い違う（`scripts/README.md` の「`next` も、開いている依頼があれば人の番（10）を返し」を変える）。終了コード 10 を人への知らせに使う側も変わる。issue の「人の番である理由が分かる出力」とは向きが違う。
    4. **直さない**。PM は今の `did:`・`needs:` を読んで `next` をもう一度呼ぶ。`docs/known-limits.md` に1行足し、同じ出力で PM が止まった報告が出たら見直す。コードは変わらない。PM が1行目だけで止まる場面は残る。
    
    ### 候補 1 の AC（候補 2・3 を選んだら、それに合わせて AC 1〜4 を書き直して見せ直す）
    
    1. 人宛ての依頼（`pdh.py request open` で開いた `to=human` の依頼のうち、`pdh.py request show` に開いている依頼として出るもの。候補版が変わって取り下げを求められている完了承認の依頼は除く）が開いているために、今は `pdh.py next` の1行目の `waiting=` が `agent` から `human` に替わる場合に、1行目は `waiting=human reason=open-request` を出し、`reason=` に agent の番の理由（今その場合に `reason=` に出ている値。落ちた全体試験を受け取ったときは `test-failed`）を出さない。今その場合に `reason=` が出ない結果（`suite-pass` を書いたときがそれにあたる）でも `reason=open-request` を出す。終了コード（10）と1行目の `did=`・`next=` は今と同じ。落ちた全体試験を受け取る場面は、`PDH-check-readiness` の番と、`PDH-review-counterexample` の番で反例と差分の読み手をもう起こさない回（issue の場面）の両方で確かめる
    2. 同じとき、`needs:` の「開いている依頼: <番号> <件名>（人の返事を待っている）。返事を待つあいだに進められる作業: 上の needs: のとおり」の行は、agent の番の理由があれば、それを「進められる作業」の直後に `（reason=<理由>）` の形で添える（例: `返事を待つあいだに進められる作業（reason=test-failed）: 上の needs: のとおり`）。理由が無ければ今の文面のまま。落ちた全体試験を受け取ったときの `did:` の行（`commit <SHA> の全体試験が exit <N> で止まった。出力は …`）と `needs:` の行（`出力を確認し、python3 pdh/scripts/pdh.py next をもう一度実行する`）は今と同じに出る
    3. 人宛ての依頼が開いていないとき（`to=human` 以外の宛先の依頼か、候補版が変わって取り下げを求められている完了承認の依頼だけが開いているとき。`--to browser-agent` を含む）の `pdh.py next` の出力は今と同じ（落ちた全体試験を受け取ったときは1行目が `waiting=agent reason=test-failed`、終了コード 0）。人宛ての依頼が開いていても、次の回の1行目と終了コードは今と同じ。`next` がもともと人の番を返す回（`reason=needs-human`・`reason=reread-limit`）、worker を起こした回・待つ回（`waiting=worker`）、受け取っていない worker の結果がある回（`waiting=agent reason=result-unreceived`、終了コード 0）、合意の前の開いた AC・入れ替えた PDH の変更・写したファイルで止まる回（`waiting=agent reason=needs-pm`、終了コード 0）。依頼を `request close` か `request cancel` で閉じたあとの `next` は、ほかに開いている人宛ての依頼が無ければ今と同じ。`pdh.py status` の出力は変わらない
    4. `scripts/README.md` の、開いている依頼があるときの `status` と `next` を書いた段落（「`next` も、開いている依頼があれば人の番（10）を返し」の文）に、そのときの `next` の1行目が `reason=open-request` になり、agent の番の理由は `needs:` の「返事を待つあいだに進められる作業」の行に `（reason=<理由>）` で出ることを書く
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_next.py`、`scripts/README.md`、`tests/gate/test_pdh_status.py` の中に収まる。`skills/`・`PRINCIPLES.md`・`AGENTS.md`・`product-brief.md`・`pdh/`（この repo に入れた写し）は変わらない
    6. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ### 今回やらないこと・確かめていないこと
    
    - 既存の試験 `test_open_request_to_the_human_is_the_humans_turn_until_it_is_closed` が見ている `waiting=human reason=needs-request` は、候補 1 では `reason=open-request` に変わる（AC 1 の範囲。試験の期待を書き換える）。
    - `skills/pdh/SKILL.md` は変えない。`reason=` の値は `scripts/README.md` の表が持ち、SKILL.md は `test-failed` だけを挙げている。`open-request` は README にだけ載る。
    - `status` の出力と、`waiting=worker` の回の `reason=`（読み手を起こした回に落ちた全体試験も受け取ると `waiting=worker reason=test-failed` になる。人の番とは混ざらない）は変えない。
    - 製品の側で1行目の `reason=test-failed` を読んで動いている agent や手順があるかは確かめていない（この repo の `scripts/`・`checks/` には無い）。
    - 実際の PM がこの出力で止まるかは確かめていない。
    
    ### 返し方
    
    `Q1=1`〜`Q1=4` のどれかで答えてください。`Q1=1` なら AC 1〜6 で `./ticket.sh start` に進みます。`Q1=2`・`Q1=3` なら AC を書き直して見せ直します。`Q1=4` なら known-limits の1行の文面を見せ、チケットを取り下げる手順に進みます。AC の文面の直しや別の案も、自由に書いて返せます。

## Q1 closed | human | 2026-12-16T06:28:50Z@ad19df9b319a3b811610125ca2932f5a8eafaace | pdh（GitHub issue 220）: 人宛ての依頼が開いているときの next の1行目の reason の直し方を選び、AC に合意してください（会話の Q1100）
    Q1=1（会話の Q1100=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補 1: 1行目を waiting=human reason=open-request にし、agent の理由は needs: の行に添える。AC 1〜6 で進める。理由: issue の求め（人の番である理由が分かる出力）にそのまま当たり、1行目の形（欄の並び）は変えない。2 は README の1行目の形を変え、3 は status と食い違う。値が変わるのは人宛ての依頼が開いている回だけ。製品の側で reason= を読むものは確かめていないので、README の変更点にその回の値が変わることを書く。範囲外の waiting=worker reason=test-failed は起票しない）

