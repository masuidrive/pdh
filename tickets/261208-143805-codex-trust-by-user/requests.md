## Q1 open | human | 2026-12-08T14:48:11Z#human-agreement | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、この AC で進めてよいかを決めてください
    pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、この AC で進めてよいかを決めてください
    
    ## 何が起きていて、何を決めてほしいか
    
    今の `install.py` は、`codex` が PATH にあると、導入と更新のたびに `codex app-server` に問い合わせ、利用者の Codex の設定（`~/.codex/config.toml`）に、その製品の project の信頼と PDH の Stop hook の信頼を Codex 自身に書かせています（`install.py` の trust_codex_stop_hook。PM が main の既存の試験3つを回して、今もそう動くことを確かめました）。GitHub issue 114 は、これをやめ、Codex を PM にする人が Codex の画面で自分で信頼する形にするものです。
    
    このチケット（261208-143805-codex-trust-by-user）の AC を下に示します。この AC で実装を始めてよいかを決めてください。この形にすると、Codex を PM にする人が `/hooks` で信頼するまで、Codex は PDH の Stop hook を飛ばします。この制約を `docs/known-limits.md` に書いて受け入れることも、この合意に含みます（4つ目の AC）。
    
    ## 依頼者が決めた向き（写し）
    
    - GitHub issue 114 の「変えること」:
      - 「install.py の `trust_codex_stop_hook` と、そのための `codex app-server` への問い合わせを消す。試験も合わせる」
      - 「INSTALL.md の Stop hook の節と USAGE.md に、Codex を PM にするときの手順を書く: 最初の起動で project を信頼し、`/hooks` で PDH の Stop hook を信頼する。導入や更新で `.codex/hooks.json` の PDH の項目が変わったときは、`/hooks` で信頼し直す」
      - 「導入の出力: `.codex/hooks.json` の PDH の項目を足したか変えたときは、「Codex を使うなら `/hooks` で信頼する」を1行出す」
      - 「known-limits: Codex の worker が checkout で初めて動くと、Codex 自身が project の信頼の行を利用者の `~/.codex/config.toml` に足す（pdh は止めない）。PM の Codex で先に project を信頼していれば、行は増えない見込み」
    - 前の会話の Q76=1 と Q78=1: この形に進める。12/08 の Q466=1: simple の作業（GitHub issue 101 → 102、issue 114）から始め、直す側も並行して進める。
    
    ## PM が解釈して足したこと
    
    - 出力の1行の文言を AC に書いた。`--check` でも出し、`.codex/hooks.json` の `create`・`update` の行が出るかどうかで決める（理由は下の「PM が決まりで選んだこと」）。
    - `USAGE.md` には Codex や engine を扱う節が無いので、「Codex を PM にするとき」の節を足す。
    - `INSTALL.md` から、インストーラーが信頼を書く記述に加えて、`codex` で始まる出力の行の記述も消す。
    - known-limits の1つ目の行に、ほかの人が書き換えた `.codex/hooks.json` を取り込んだ人も同じく飛ばされることと、回避として Codex が起動時に出す hook の見直しの知らせを入れる。見張りは1つ目の AC の試験にする。
    - known-limits の2つ目の行は、確かめた範囲に合わせて書いた（下の「確かめられなかった前提」）。
    
    ## AC の全文（scope.md、commit f0a1300）
    
    1. PATH に `codex` があり、`CODEX_HOME` に一時のディレクトリを渡した環境で、このチケットの版の `install.py` で製品に PDH を導入し、続けて配布元の版を進めて更新しても（`--check` と適用のどちらも）、`install.py` は `codex` を起こさない。その `CODEX_HOME` の `config.toml` は、無ければ作られず、あれば中身が変わらない。出力に `codex` とタブで始まる行は出ない。
    2. `install.py` の出力（`--check` を含む）に `.codex/hooks.json` の `create` か `update` の行がある実行では、`note`、タブ、`.codex/hooks.json: PDH の hook の項目を足すか書き換える。Codex を使うなら、適用したあと Codex の /hooks で信頼する` の行が1行だけ出る。`.codex/hooks.json` の `create`・`update` の行が無い実行では、その行は出ない。
    3. `INSTALL.md` の Stop hook の節と、`USAGE.md` に足す「Codex を PM にするとき」の節に、Codex を PM にするときの手順として、最初に Codex を起動したときに project を信頼すること、Codex の `/hooks` で PDH の Stop hook を信頼すること、導入・更新の出力に2つ目の AC の `note` の行が出たら `/hooks` で信頼し直すこと、の3つが書かれている。`INSTALL.md` には、インストーラーが Codex の設定に信頼を書くことと、インストーラーが `codex` とタブで始まる行を出すことの記述が残らない。
    4. `docs/known-limits.md` の「受け入れた制約」の、インストーラーが Codex の設定で project と PDH の Stop hook を信頼するとした行が、次の内容に書き直されている: インストーラーは Codex の信頼を書かない。利用者が Codex で project と PDH の Stop hook を信頼するまで（ほかの人が導入・更新した `.codex/hooks.json` を取り込んだときも）、Codex は Stop hook を飛ばし、`codex exec` は何も表示しない。回避は、`INSTALL.md` の手順、導入の出力の `note` の行、Codex が起動時に出す hook の見直しの知らせ。見張りは1つ目の AC を確かめる試験。あわせて「受け入れた制約」に次の内容の行が足されている: PM の Codex で project を信頼していないと、Codex の worker が checkout で初めて動いたときに、Codex 自身が project の信頼の行を利用者の `~/.codex/config.toml` に足すことがあり（確かめていない）、pdh は止めない。信頼済みの project の checkout では、12/08 に codex-cli 0.166.0 で1回動かして行は増えなかった。
    
    通常の全体試験（`scripts/test-all.sh`）が通ることは、どのチケットにも付く AC として扱います。
    
    ## 誰が何をできるようになるか
    
    - 製品に PDH を導入・更新する人は、`codex` が PATH にあっても、自分の Codex の設定を書き換えられずに導入・更新できます。試しに作った製品の信頼の行が設定にたまらなくなります。
    - Codex を PM にする人は、手順と導入の出力の1行を見て、PDH の Stop hook を自分で信頼し、いつ信頼し直すかが分かります。
    - 利用者が判断・実行するのは、Codex の最初の起動での project の信頼と、`/hooks` での信頼です。これをしないと Codex は Stop hook を飛ばし、PM が人に聞かずに返答を終えても止まりません。
    
    ## 今回やらないこと
    
    - 前の版のインストーラーが書いた信頼の行の掃除（依頼に無い。残っていても Codex は今までどおり動く）。
    - `github-bot/` の変更（依頼者の決まり。bot は `PDH_STOP_HOOK=off` で Stop hook を使わない）。
    
    ## 確かめられなかった前提
    
    - Codex の画面（最初の起動での project の信頼の確認と `/hooks`）は実際に操作していません。codex-cli 0.166.0 の本体の文字列（`Use **/hooks** to view and manage lifecycle hooks.`、`hooks need review before they can run.`、最初の起動の信頼の画面の部品の名前）と Codex の文書（「Non-managed hooks must be reviewed and trusted before they run.」）で確かめました。
    - PM の Codex で project を信頼していないときに、Codex の worker の checkout で信頼の行が足されるかは確かめていません。信頼済みのこの repo では、このチケットで起こした Codex の worker が1回動いても、利用者の `~/.codex/config.toml` は変わりませんでした。
    - 書き直した AC は、AC の読み手に読ませていません。`next` は合意の前に AC の読み手を1回だけ起こすので、その形に従いました。
    
    ## PM が決まりで選んだこと
    
    - 出力の1行を `--check` でも出す。`install.py` は note を `--check` でも適用でも同じに出し、`--check` と適用の出力が同じになることを試験が確かめているので、そこに足すのが最小のコード（PRINCIPLES.md 3行目）。
    - 1行を出す条件を `.codex/hooks.json` の `create`・`update` にした。`next --alternatives` で別の進め方を1回受け取り、条件を1か所で決められる案を採った。GitHub issue 101 で Stop hook の登録が変わっても、同じ条件で出る。
    - AC の読み手が挙げた場面のうち、AC に入れなかったもの（issue の起きることを直すのに要るものだけ AC に入れる決まりによる）:
      - ほかの人が書き換えた `.codex/hooks.json` を取り込んだ Codex の PM は、出力の1行を見ない → 制約として known-limits に書く（4つ目の AC の1つ目の行）。前の版も、信頼を書くのはインストーラーを実行した人の設定だけで、同じく飛ばされる。
      - PM は Claude で、worker と読み手だけを Codex にする人は、Codex で project を信頼しない → 制約として known-limits に書く（4つ目の AC の2つ目の行）。
      - 前の版が書いた信頼の行が残る、GitHub の bot、利用者が Stop hook の項目を自分で書き換えたとき → 今の版で正しく動く場面なので、起票も known-limits への記入もしない。
      - `scripts/pdh_worker.py` 191〜192行のコメントは「Codex は checkout で初めて動くたびに信頼の行を足す」と言い切っており、上の1回の観察と合わない。動きは変わらず、前の版も同じなので、このチケットでは直さず、起票の候補として報告に並べる。
    
    ## 返し方
    
    - Q1=1（推奨）: この AC（commit f0a1300 の scope.md）で合意し、実装を始める。理由: インストーラーが Codex の文書に無い使い方で利用者の設定に書くのをやめると、Codex の更新で導入・更新が狂うおそれが無くなります（Brief の外部制約「製品の開発手順と通常の試験を保ったまま、PDH を入れたり、新しいバージョンに入れ替えたりできる」）。Stop hook が飛ばされる場面は、利用者が受け入れて known-limits に書く制約として扱います（Brief の許せる失敗）。
    - Q1=2: AC を直す。直したい AC の番号と文を書いて返してください。PM が書き直し、もう一度合意を聞きます。
    
    返事を受けたら、合意を記録して `./ticket.sh start` し、worktree で実装に進みます。

## Q1 closed | human | 2026-12-08T14:49:57Z@46f7cd3dd293853fd0e1a0a67ccb97fe142477b2 | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、この AC で進めてよいかを決めてください
    Q490=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 向きは依頼者が前の会話の Q76=1・Q78=1 で決めた（導入から Codex の設定を書く処理を消し、前に立つ Codex は /hooks で人が信頼する）。GitHub issue 114 の『変えること』『確かめ方』にも書いてあり、AC 1〜4 はその写しと、PM 共通の決まりで選んだ範囲だけ。Codex で信頼するまで Stop hook が飛ばされる制約は、Q76=1 の形から必ず出るもので、Brief の許せない失敗に当たらない（Stop hook は close の検査ではなく、完了・合意・範囲・承認は close の検査が見る）。そのため、Brief の許せる失敗として known-limits に書く。

