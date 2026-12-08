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

## Q2 open | human | 2026-12-08T16:33:31Z#approval | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、候補版 f8a8e54 で閉じてよいかを決めてください
    pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、候補版 f8a8e54 で閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    - 製品に PDH を導入・更新する人は、`codex` が PATH にあっても、自分の Codex の設定（`$CODEX_HOME/config.toml`、既定は `~/.codex/config.toml`）をインストーラーに書き換えられなくなりました。`install.py` は `codex` を起こさず、`config.toml` が無ければ作らず、あれば中身を変えません。出力の `codex` で始まる行も無くなりました。
    - 導入・更新で `.codex/hooks.json` を作るか書き換える実行では（`--check` も同じ）、出力に次の1行が出ます: `note`、タブ、`.codex/hooks.json: PDH の hook の項目を足すか書き換える。Codex を使うなら、適用したあと Codex の /hooks で信頼する`。`.codex/hooks.json` が変わらない実行では出ません。
    - 文字コードが UTF-8 でないロケール（例 `LC_ALL=en_US.ISO8859-1`）の端末でも、この1行が出て、終了コード 0 で終わります（反例の読み手が見つけた退行を直した。下の「レビューの指摘と扱い」）。
    - Codex を PM にする人は、`INSTALL.md` の Stop hook の節と `USAGE.md` の「Codex を PM にするとき」に書いた3つの手順で、PDH の Stop hook を自分で信頼します: 製品のルートで初めて Codex を起動したときに project を信頼する。`/hooks` で PDH の Stop hook を信頼する。導入・更新の出力に上の1行が出たら、適用後に `/hooks` で信頼し直す。
    - `docs/known-limits.md` の Codex の行を書き直し、worker の信頼の行の制約を1行足しました（2行とも、下の「合意のあとに known-limits に足した行」）。
    
    結果を左右した試験の開始条件: 試験では本物の Codex を使わず、起こされたら記録して `$CODEX_HOME/config.toml` に書き足す `codex` の代わりを PATH に置き、`CODEX_HOME` は一時のディレクトリにしました。インストーラーを回すときは、本物の `codex` を PATH から外し、`OPENAI_API_KEY` を外しました。macOS（Python 3.14）で回しました。利用者の `~/.codex/config.toml` は、作業の始めから終わりまで変わっていません（sha256 が 11298e4bbd7a8b3e で始まるまま）。
    
    ## 利用者が確かめる方法
    
    - 試験を回し直す: 候補版の checkout で `env -u OPENAI_API_KEY python3 -B -m unittest tests.test_install_minimal.InstallerTest.test_installer_leaves_codex_config_to_the_user tests.test_install_minimal.InstallerTest.test_installer_notifies_codex_users_when_hooks_json_changes tests.test_install_minimal.InstallerTest.test_installer_writes_the_codex_hook_note_in_utf8`。3件とも `ok` なら成功です（試験は中で本物の `codex` を PATH から外します）。
    - 手で試す: 空の commit を1つ持つ使い捨ての製品を作り、本物の `codex` を PATH から外して `CODEX_HOME=$(mktemp -d) python3 <候補版>/install.py --target <製品> --check` を回します。出力に `create	.codex/hooks.json` と上の `note` の行が1行ずつ出て、その `CODEX_HOME` に `config.toml` が無ければ成功です。適用してから commit し、もう一度 `--check` すると `PDH already up to date` だけになります。
    - UTF-8 でないロケール: 候補版の checkout で `bash tickets/261208-143805-codex-trust-by-user/tests/locale-repro.sh`。3回とも `rc=0` で、1回目と2回目に `note` の行が出れば成功です。
    - 文書: 候補版の `INSTALL.md` の「Stop hook」の節の終わりと、`USAGE.md` の「Codex を PM にするとき」を開きます。
    
    ## AC ごとの証拠
    
    確かめた版は e606346（製品のファイルは候補版 f8a8e54 と同じ。その後に変えたのはチケットの記録だけ）。
    
    1. `codex` を起こさず、`config.toml` を作らず変えない: `evidence.md` の1行目。test_installer_leaves_codex_config_to_the_user が通り（`config.toml` が無い場合と中身がある場合で、導入と更新を `--check` と適用で回した）、`install.py` だけを main の 025a417 にした写しでは6つの subTest で落ちた（代わりが `app-server` で起こされ、`config.toml` を書いた）。
    2. `.codex/hooks.json` の create・update で note が1行、それ以外で0行: `evidence.md` の2行目。test_installer_notifies_codex_users_when_hooks_json_changes（新しい製品、製品の Stop hook だけの製品、stage 版の SessionStart の補助がある製品で1行。変わらない再実行と、ほかのファイルだけの更新で0行）と test_installer_writes_the_codex_hook_note_in_utf8 が通った。025a417 の写しでは6つの実行で落ち、直す前の候補 2440cc4 の写しでは UTF-8 の試験が落ちた。
    3. 文書の3つの手順と、古い記述が無いこと: `evidence.md` の3行目。`INSTALL.md` と `USAGE.md` を開いて読み、grep で古い記述が0件。リンクの検査と fast-checks が通った。
    4. known-limits の2行: `evidence.md` の4行目。2行とも6つの欄で、1行目の見張りの試験が実在し、消した試験の名前は残っていない。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手 review-1: UTF-8 でないロケールでは、日本語の note を出すところで `install.py` が `PDH installation stopped: 'latin-1' codec can't encode …` と終了コード 1 で止まり、note が出なかった（適用ではファイルを書いたあとで止まる）。PM が利用者の入口で再現し、前の版（新しい製品に日本語を出さない）では終了コード 0 だったので、このチケットの変更が起こした退行として直した（27788c4: 標準出力を UTF-8 で書く1行と試験1件）。直した版で同じ手順は3回とも終了コード 0。判定は ok。
    - 差分の読み手 review-2（差分の全体）と review-3（直しの差分）: どちらも指摘なし。
    
    ## 全体試験
    
    - `scripts/test-all.sh` は 2440cc4（suite-1）と 2bdd3af（suite-2）で通った（`test-all: all checks passed`）。`suite-pass` は 2bdd3af。その後に変わったのはチケットの記録だけ。
    
    ## 未確認の条件と懸念
    
    - Codex の画面（最初の起動での project の信頼、`/hooks`、起動時の hook の見直しの知らせ）は実際に操作していません。codex-cli 0.166.0 の本体の文字列と Codex の文書で確かめました。
    - PM の Codex で project を信頼していないときに、Codex の worker の checkout で信頼の行が足されるかは確かめていません（known-limits の2行目）。
    - Linux では回していません。UTF-8 でないロケールでの更新（`update` の行が出る実行）は手で試していませんが、同じ出力の経路を通ります。
    - この repo に入れた PDH の写し（`pdh/`）の `INSTALL.md` と `known-limits.md` には古い記述が残っています。写しは close のあとの入れ替えで新しくなります。
    - main（3ec363a）とはぶつかりません（`git merge-tree --write-tree main HEAD` が終了コード 0）。GitHub issue 168 と 101 の作業が `install.py` を変える見込みで、先にそちらが main に入ると、入れ替えの前に確かめ直しが要ります。
    
    ## 起票の候補
    
    - ありません（`scripts/pdh_worker.py` のコメントは、監督の決め事で起票しない）。
    
    ## 返し方
    
    - Q2=1（推奨）: 候補版 f8a8e54 で閉じてよい。理由: 4つの AC をこの版で確かめ、反例で見つかった退行も直して確かめ、全体試験も通りました。完了の判断に要る記録がそろっています（Brief の完成時の操作と結果）。
    - Q2=2: 差し戻す。直してほしいことを書いて返してください。対応するステップに戻ります。
    
    返事を受けたら、承認を記録して commit し、監督から close の番と手順が来るまで待ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - インストーラーは Codex の信頼を書かない / ほかの人が導入・更新した `.codex/hooks.json` を取り込んだときも、利用者が Codex で project と PDH の Stop hook を信頼するまで、Codex は Stop hook を飛ばす。`codex exec` ではその際に何も表示しない / `INSTALL.md` の Stop hook の節の手順に従う。導入・更新の出力の `.codex/hooks.json` の `note` と、Codex が起動時に出す hook の見直しの知らせを手掛かりにする / Codex の信頼や通知の扱いが変わったら書き直す / `install.py`、`INSTALL.md` の Stop hook の節 / 見張り: `tests/test_install_minimal.py` の `test_installer_leaves_codex_config_to_the_user`
    - PM の Codex で project を信頼していないと、Codex の worker が checkout で初めて動いたときに、Codex 自身が project の信頼の行を利用者の `~/.codex/config.toml` に足すことがある。この挙動は未確認で、PDH は書き込みを止めない。信頼済みの project の checkout では、12/08 に codex-cli 0.166.0 で1回動かして行は増えなかった / worker の起動で利用者の Codex の設定が変わる可能性がある / worker を起こす前に、PM の Codex で project を信頼する / 未信頼の project で書き込みが確認されたら、影響と止め方を見直す / `scripts/pdh_worker.py`、Codex CLI / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `f8a8e54f1342691019ea94ddaa9aa0a5983bb3b8`。初回合意の版 `f0a1300b0da86e6b910c807afcb4dbebd6af1370`。
    - 全体試験を通した版（`suite-pass`）`2bdd3afe4d90165c2c17f48e68b241a47928656d`。その版から候補版までに変わったファイルは `tickets/261208-143805-codex-trust-by-user/evidence.md`、`tickets/261208-143805-codex-trust-by-user/suite-pass`、`tickets/261208-143805-codex-trust-by-user/ticket.md`、`tickets/261208-143805-codex-trust-by-user/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-08T16:35:16Z | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、候補版 f8a8e54 で閉じてよいかを決めてください
    GitHub #168 のチケットと tests/test_install_minimal.py がぶつかるので、#168 が main に入ってから取り込み、確かめ直して聞き直す（監督の指示）

## Q3 open | human | 2026-12-08T18:27:12Z#approval | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、issue 168 を取り込んだ候補版 c27f964 で閉じてよいかを決めてください
    pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、issue 168 を取り込んだ候補版 c27f964 で閉じてよいかを決めてください
    
    ## このチケットで達成したこと
    
    - 製品に PDH を導入・更新する人は、`codex` が PATH にあっても、自分の Codex の設定（`$CODEX_HOME/config.toml`、既定は `~/.codex/config.toml`）をインストーラーに書き換えられなくなりました。`install.py` は `codex` を起こさず、`config.toml` が無ければ作らず、あれば中身を変えません。出力の `codex` で始まる行も無くなりました。
    - 導入・更新で `.codex/hooks.json` を作るか書き換える実行では（`--check` も同じ）、出力に次の1行が出ます: `note`、タブ、`.codex/hooks.json: PDH の hook の項目を足すか書き換える。Codex を使うなら、適用したあと Codex の /hooks で信頼する`。`.codex/hooks.json` が変わらない実行では出ません。
    - 文字コードが UTF-8 でないロケール（例 `LC_ALL=en_US.ISO8859-1`）の端末でも、この1行が出て、終了コード 0 で終わります（反例の読み手が見つけた退行を直した。下の「レビューの指摘と扱い」）。同じ直しで、取り込んだ GitHub issue 168 の日本語の note（`scripts/test-all.sh` の1行目の案内）も、そのロケールで止まらずに出ます。
    - Codex を PM にする人は、`INSTALL.md` の Stop hook の節と `USAGE.md` の「Codex を PM にするとき」に書いた3つの手順で、PDH の Stop hook を自分で信頼します: 製品のルートで初めて Codex を起動したときに project を信頼する。`/hooks` で PDH の Stop hook を信頼する。導入・更新の出力に上の1行が出たら、適用後に `/hooks` で信頼し直す。
    - `docs/known-limits.md` の Codex の行を書き直し、worker の信頼の行の制約を1行足しました（2行とも、下の「合意のあとに known-limits に足した行」）。
    
    前の候補版 f8a8e54 からの違い（前の依頼は監督の指示で取り下げた）:
    
    - main を2回取り込みました。issue 168 の squash 4fb1e19 を取り込み（d3f4e10）、あとで issue 101 の done の記録を直した 514bdfe を取り込みました（0915b69）。`tests/test_install_minimal.py` のぶつかりは、このチケットが消す `FAKE_CODEX` を消し、issue 168 が足した試験の道具 `write_suite` を残して直しました。
    - issue 168 の1行目の note と、このチケットの `.codex/hooks.json` の note を合わせた出力は、チケットの試験 `test_merged_notes.py` で確かめました。確かめたのは、1行目の note がヘルパーの note のすぐ後に1つ出ること（issue 168 の AC）と、`.codex/hooks.json` の note が、create の行がある回でちょうど1行、無い回で0行出ること（このチケットの AC）です。
    - known-limits の Codex の行は、回避の欄を相対リンクから「`INSTALL.md` の Stop hook の節の手順に従う」という文字に直しました（7a01508）。`pdh.py request open` がこの行を `tickets/<名前>/requests.md` に写すと、リンク先が無くなり、全体試験のリンクの検査が落ちていたからです。取り下げた前の依頼の記録にも同じリンクが写っていたので、その1か所も同じ文字に直しました。変えたのはリンクの書き方だけです。
    
    結果を左右した試験の開始条件: 試験では本物の Codex を使っていません。PATH には、起こされると記録を残して `$CODEX_HOME/config.toml` に書き足す、`codex` の代わりを置きました。`CODEX_HOME` は一時のディレクトリにしました。インストーラーを回すときは、本物の `codex` を PATH から外し、`OPENAI_API_KEY` も外しました。macOS（Python 3.14）で回しました。利用者の `~/.codex/config.toml` は、作業の始めから終わりまで変わっていません（sha256 が 11298e4bbd7a8b3e で始まるまま）。
    
    ## 利用者が確かめる方法
    
    - 試験を回し直す: 候補版の checkout で `env -u OPENAI_API_KEY python3 -B -m unittest tests.test_install_minimal.InstallerTest.test_installer_leaves_codex_config_to_the_user tests.test_install_minimal.InstallerTest.test_installer_notifies_codex_users_when_hooks_json_changes tests.test_install_minimal.InstallerTest.test_installer_writes_the_codex_hook_note_in_utf8` を回します。3件とも `ok` なら成功です（試験は中で本物の `codex` を PATH から外します）。
    - issue 168 と合わせた出力: 候補版の checkout で `bash pdh/scripts/test-ticket-local.sh 261208-143805-codex-trust-by-user` を回します。`test_merged_notes.py` が `OK` で、続く UTF-8 でないロケールの3回が `rc=0` なら成功です。
    - 手で試す: 空の commit を1つ持つ使い捨ての製品を作り、本物の `codex` を PATH から外して `CODEX_HOME=$(mktemp -d) python3 <候補版>/install.py --target <製品> --check` を回します。出力に `create	.codex/hooks.json` と上の `note` の行が1行ずつ出て、その `CODEX_HOME` に `config.toml` が無ければ成功です。適用して commit し、もう一度 `--check` すると `PDH already up to date` だけになります。
    - 文書: 候補版の `INSTALL.md` の「Stop hook」の節の終わりと、`USAGE.md` の「Codex を PM にするとき」を開きます。
    
    ## AC ごとの証拠
    
    確かめた版は bb64823 です。製品のファイルは候補版 c27f964 と同じで、そのあとに変えたのはチケットの記録だけです。
    
    1. `codex` を起こさず、`config.toml` を作らず変えない: `evidence.md` の1行目。test_installer_leaves_codex_config_to_the_user が通りました。`config.toml` が無い場合と中身がある場合のそれぞれで、導入と更新を `--check` と適用で回しています。`install.py` だけを main の 025a417 にした写しでは、6つの subTest で落ちました（代わりが `app-server` で起こされ、`config.toml` を書いた）。
    2. `.codex/hooks.json` の create・update で note が1行、それ以外で0行: `evidence.md` の2行目。次の3つの試験が通りました。
       - test_installer_notifies_codex_users_when_hooks_json_changes
       - test_installer_writes_the_codex_hook_note_in_utf8
       - test_merged_notes.py（issue 168 と合わせた出力。UTF-8 と latin-1 の両方）
    
       比べる相手の写しでは落ちました。
       - 025a417: 6つの実行で note が0行。
       - 直す前の候補 2440cc4: UTF-8 の試験が終了コード 1。
       - main 4fb1e19: 合わせた試験が110件落ちた。
       - 取り込む前の候補 f8a8e54: 合わせた試験が132件落ちた。
    3. 文書の3つの手順と、古い記述が無いこと: `evidence.md` の3行目。`INSTALL.md` と `USAGE.md` を開いて読み、grep で古い記述が0件でした。リンクの検査（292ファイル）と fast-checks も通りました。
    4. known-limits の2行: `evidence.md` の4行目。2行とも6つの欄があり、1行目の見張りの試験が実在し、消した試験の名前は残っていません。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手 review-1:
      - 見つけたこと: UTF-8 でないロケールでは、日本語の note を出すところで `install.py` が止まりました（`PDH installation stopped: 'latin-1' codec can't encode …`、終了コード 1）。note は出ず、適用ではファイルを書いたあとで止まりました。
      - 扱い: PM が利用者の入口で再現しました。前の版は新しい製品に日本語を出さないので、終了コード 0 でした。そのため、このチケットの変更が起こした退行として直しました（27788c4: 標準出力を UTF-8 で書く1行と、試験1件）。
      - 確かめ: issue 168 を取り込んだ版でも、同じ手順は3回とも終了コード 0 でした。判定は ok です。
    - 差分の読み手（3人とも指摘なし）:
      - review-2: 差分の全体。
      - review-3: 反例の直しの差分。
      - review-4: issue 168 の取り込みと、そのあとの差分。ぶつかりの解き方、known-limits の行の直し、合わせた出力の試験を読みました。
    
    ## 全体試験
    
    - `scripts/test-all.sh` は、2440cc4（suite-1）、2bdd3af（suite-2）、95385cc（suite-3、issue 168 と main 514bdfe を取り込んだ版）で通りました（`test-all: all checks passed`）。`suite-pass` は 95385cc で、そのあとに変わったのはチケットの記録だけです。
    
    ## 未確認の条件と懸念
    
    - Codex の画面（最初の起動での project の信頼、`/hooks`、起動時の hook の見直しの知らせ）は、実際には操作していません。根拠は codex-cli 0.166.0 の本体の文字列と Codex の文書です。
    - PM の Codex で project を信頼していないときに、Codex の worker の checkout で信頼の行が足されるかは確かめていません（known-limits の2行目）。
    - Linux では回していません。UTF-8 でないロケールでの更新（`update` の行が出る実行）は手で試していませんが、同じ出力の経路を通ります。
    - この repo に入れた PDH の写し（`pdh/`）には、Codex の信頼を書く古い記述が残っています。写しは close のあとの入れ替えで新しくなります。
    - main（232308f）とはぶつかりません（`git merge-tree --write-tree main HEAD` が終了コード 0）。
    
    ## 起票の候補
    
    - `pdh.py request open` は、合意のあとに足した known-limits の行を、相対リンクのまま `requests.md` に写します。リンク先がチケットのディレクトリから解決しないので、リンクのある行を足したチケットでは、この repo の全体試験（`tools/check-links.py`）が落ちます。このチケットでは行の書き方を変えて避けました。
    - `pdh.py next` は、全体試験を起こす前の検査で、製品全体の検査 `closed-with-acceptance.sh` も回します。そのため、ほかの閉じたチケットの記録が欠けていると、関係のないチケットの全体試験が始まりません。今回は main の 514bdfe で記録が直り、進めました。仕組みとしてこれでよいかを決めてください。
    - `scripts/pdh_worker.py` のコメントは、監督の決め事で起票しません。
    
    ## 返し方
    
    - Q3=1（推奨）: 候補版 c27f964 で閉じてよい。理由: 4つの AC をこの版で確かめました。反例で見つかった退行も直して確かめ、issue 168 と合わせた出力も確かめ、全体試験も通りました。完了の判断に要る記録はそろっています（Brief の完成時の操作と結果）。
    - Q3=2: 差し戻す。直してほしいことを書いて返してください。対応するステップに戻ります。
    
    返事を受けたら、承認を記録して commit し、監督から close の番と手順が来るまで待ちます。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - インストーラーは Codex の信頼を書かない / ほかの人が導入・更新した `.codex/hooks.json` を取り込んだときも、利用者が Codex で project と PDH の Stop hook を信頼するまで、Codex は Stop hook を飛ばす。`codex exec` ではその際に何も表示しない / `INSTALL.md` の Stop hook の節の手順に従う。導入・更新の出力の `.codex/hooks.json` の `note` と、Codex が起動時に出す hook の見直しの知らせを手掛かりにする / Codex の信頼や通知の扱いが変わったら書き直す / `install.py`、`INSTALL.md` の Stop hook の節 / 見張り: `tests/test_install_minimal.py` の `test_installer_leaves_codex_config_to_the_user`
    - PM の Codex で project を信頼していないと、Codex の worker が checkout で初めて動いたときに、Codex 自身が project の信頼の行を利用者の `~/.codex/config.toml` に足すことがある。この挙動は未確認で、PDH は書き込みを止めない。信頼済みの project の checkout では、12/08 に codex-cli 0.166.0 で1回動かして行は増えなかった / worker の起動で利用者の Codex の設定が変わる可能性がある / worker を起こす前に、PM の Codex で project を信頼する / 未信頼の project で書き込みが確認されたら、影響と止め方を見直す / `scripts/pdh_worker.py`、Codex CLI / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `c27f964a933fa2cb7ff7d506308222b716b83e14`。初回合意の版 `f0a1300b0da86e6b910c807afcb4dbebd6af1370`。
    - 全体試験を通した版（`suite-pass`）`95385ccf344ae702b655b612014fa53d5566a92e`。その版から候補版までに変わったファイルは `tickets/261208-143805-codex-trust-by-user/suite-pass`、`tickets/261208-143805-codex-trust-by-user/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q3 closed | human | 2026-12-08T18:31:07Z@c26ba9c8ee30cacc474cd2bfcf55be210f1bed30 | pdh（GitHub issue 114）: 導入で Codex の信頼を書くのをやめる作業を、issue 168 を取り込んだ候補版 c27f964 で閉じてよいかを決めてください
    Q492=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 監督が自分で次を確かめた。(1) 候補版 c27f964 の製品の差分は INSTALL.md・USAGE.md・docs/known-limits.md・install.py・tests/test_install_minimal.py の5つで、AC と合う。(2) git merge-tree で main 1a5c208 とぶつからず、並行している #171 の branch ともぶつからない。(3) github-bot/ と pdh/ の差分が無い。(4) AC の auto の試験5件（test_installer_leaves_codex_config_to_the_user、test_installer_notifies_codex_users_when_hooks_json_changes、test_fresh_check_is_read_only_and_reapply_is_a_no_op、test_installer_writes_the_codex_hook_note_in_utf8、チケットの test_merged_notes）は、codex を PATH から外して候補版で5件とも通る。install.py を初回合意の版 f0a1300 のものに替えると、1つ目・2つ目・4つ目の試験が落ちる。(5) suite-pass の版 95385cc と候補版 c27f964 で、tickets の外が同じ。(6) known-limits の書き直した行と足した行は AC4 のとおりで、AC1〜AC3 を打ち消さない。(7) AC の文に「など」が無い。Brief の許せない失敗のどれにも当たらない。依頼の本文の main は 232308f だが、そのあと進んだ 1a5c208 は 232308f の pdh/ の入れ替えだけで、ぶつからないことも確かめた。

