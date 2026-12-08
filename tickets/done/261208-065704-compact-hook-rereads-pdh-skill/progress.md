# 経緯

## 合意の前の確かめ

AC の読み手 ac-read-1 の指摘で AC を書き直したので、`ac-check` の行も書き直した AC の原文に合わせた（書き直す前の行は fa140dc にある）。

- ac-check | インストーラー（`install.py`）は、PDH を入れる製品と更新する製品の `.claude/settings.json` の `hooks.SessionStart` に、`command` が `pdh/scripts/pdh-compact-hook.sh` を含む項目が無ければ、`matcher` が `compact` でそのファイルを呼ぶ項目を1つ足す。含む項目があれば足さない。製品がそのファイルに入れていた設定とほかの hook は残る。導入を commit したあとの `install.py --check` は `PDH already up to date` を出す。`.codex/hooks.json` には `SessionStart` の項目を足さない。 | main の `migration.py` の `register_stop_hook`（77〜91 行。JSON を読み、`hooks.Stop` の項目の `command` が `pdh/scripts/pdh-stop-hook.py` を含めば足さず、足すときは元の字下げで書き直す）と、`plan_migration` の 265〜271 行（`HOOK_FILES` の2つのファイルに同じ関数を当てる）。`install.py` 801 行目（`PDH already up to date`）。`INSTALL.md` 39 行目（導入先の表）と 84〜128 行目（Stop hook の節。Codex は信頼した hook だけを実行し、信頼は `~/.codex/config.toml` に記録され、項目が変わると信頼し直すまで飛ばす）。`tests/test_install_minimal.py` 291〜299 行（導入後の2回目が `PDH already up to date`）と 910〜929 行（製品の設定とほかの hook が残る） | Stop hook と同じ作りで、`.claude/settings.json` だけに `hooks.SessionStart` の項目を足せる。`.codex/hooks.json` に足すと、Codex がその項目を信頼し直すまで飛ばし、信頼するには `~/.codex/config.toml` に書く必要がある（監督の指示で選ばない）。満たせる
- ac-check | 1つ目の AC で足した項目の `command` を、製品の checkout の中のディレクトリか、チケットの worktree の中のディレクトリで動かすと、環境変数 `PDH_STOP_HOOK` の値によらず、次の2つを書いた文を標準出力に出して終了コード 0 で終わる: 会話の要約のあとに PDH のスキルが付け直されないことがあること、この会話で PDH のチケットを進めていて PDH のスキルの本文が会話に無ければ `pdh/skills/pdh/SKILL.md` を読み直して `python3 pdh/scripts/pdh.py status` を実行すること。環境変数 `PDH_WORKER` があるときと、その checkout に `pdh/scripts/pdh-compact-hook.sh` が無いときは、何も出さずに終了コード 0 で終わる。 | `migration.py` の `STOP_COMMAND`（30〜33 行。`git rev-parse --show-toplevel` の下の `pdh/scripts/` のファイルが無ければ 0 で終わる）。作業中のチケットの worktree（`pdh.worktrees/` の下）の `tickets/` の中で `git rev-parse --show-toplevel` が worktree のルートを返し、その下に `pdh/scripts/` があること。`scripts/pdh_worker.py` 39・460 行（worker の環境に `PDH_WORKER` を入れる）と 177〜180 行（`claude -p` を `--setting-sources` なしで起こすので、worker でも製品の hook が動く）。`github-bot/.github/coding-bot/run-action.sh` 1015〜1018 行（bot は engine に `PDH_STOP_HOOK=off` を渡す）と `engines/_claude.sh` 112〜115 行（`claude -p` を `--setting-sources` なしで起こす）。Claude Code 2.1.334 の本体で、project の SessionStart の hook（`matcher` が `compact`）の入力と出力を見た（下の「再現」） | worktree でも製品のルートの `pdh/` を見つけられる。worker の会話で要約が入ると hook が動くので、`PDH_WORKER` を見て何も出さない形にする。bot の run でも hook は動き、`PDH_STOP_HOOK` を見なければ同じ文が出る。SessionStart の hook の標準出力は要約のあとの会話に入る。満たせる
- ac-check | Claude Code 2.1.334 で、1つ目の AC のとおりに PDH を入れた使い捨ての製品の1つの会話の中で、PDH のスキル（`/pdh`）を呼び、そのあとに 20,000 文字を超えるスキルを5つ呼んでから `/compact` を打つと、要約のあとの transcript の `invoked_skills` に `pdh` が無く、`hookName` が `SessionStart:compact` の hook の出力として2つ目の AC の文が入っている。`/compact` を打たずに、環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` で要約の閾値を下げて自動の要約を起こしたときも、要約のあとの transcript に同じ hook の出力が入っている。 | claude 2.1.334（`claude --version`）。下の「再現」の2回（`/compact` を打つ回と、`CLAUDE_CODE_AUTO_COMPACT_WINDOW=60000` で自動の要約を起こす回）。`CLAUDE_CODE_AUTO_COMPACT_WINDOW` は 2.1.334 の本体の文字列にある環境変数 | `/compact` の回: 要約のあとの `invoked_skills` は `big5`〜`big1`（どれも 20,000 単位に切られた）だけで、`pdh-copy` は無かった。hook の出力は `type` が `hook_success`、`hookName` が `SessionStart:compact` の attachment の `content` に入り、最後の問いに model は hook の文をそのまま答えた。自動の回: `compact_boundary` の `trigger` が `auto` の要約が3回入り、3回とも、そのあとに同じ hook の出力が入った。1回目の `invoked_skills` は `big4`〜`big1` と `pdh-copy`、2・3回目は `big5`〜`big1` だけで `pdh-copy` は無かった。製品に入れた形（`pdh/scripts/` のファイルを呼ぶ項目）は実装のあとに確かめる。満たせる見込み
- ac-check | `docs/known-limits.md` の「受け入れた制約」の、Claude Code が要約のあとにスキルを付け直す行に、次の5つが書いてある: 付け直すスキルの見積もりの合計の上限（25,000。新しく呼んだ順に足し、上限を超えたスキルは付け直さない）、それを確かめた Claude Code の版（2.1.334）と場面（PDH のスキルのあとに 20,000 文字を超えるスキルを5つ呼ぶと、PDH のスキルが付け直されない）、回避として1つ目の AC の hook が要約のあとに2つ目の AC の文を出すこと、Codex CLI にはこの hook を入れないので要約のあとの案内は出ないこと、見張りの欄に1つ目と2つ目の AC を確かめる試験の名前。 | main の `docs/known-limits.md` 57 行目（「受け入れた制約」の、1つのスキルを先頭から 20,000 文字に切る行。合計の上限は書いていない。見張りは「試験なし」）と 71 行目（「確かめていないこと」の Codex CLI の要約の行）。GitHub issue 118 のチケットの `evidence.md` の `## counterexample`（5つで pdh が付け直されず、4つなら丸ごと付け直された）。下の「再現」 | 57 行目に合計の上限は無い。上限と場面は、issue 118 のチケットの記録と今回の再現の両方で確かめた。行を書き換えれば満たせる
- ac-check | `INSTALL.md` の導入先の表と、`## Stop hook` の節と並べて新しく足す要約のあとの hook の節に、インストーラーが `.claude/settings.json` に1つ目の AC の項目を足すこと、2つ目の AC の動き、外し方（項目を消しても次の更新でまた足されること、止めたままにするには項目を残して `command` の先頭に `: ` を足すこと）が書いてある。 | main の `INSTALL.md` 39 行目（「インストーラーは Stop hook の項目を1つ足す」）と 84〜128 行目（Stop hook の節。外し方は 128 行目で、消しても次の更新でまた足すこと、`: ` を足して止めたままにすることを書いている） | 今の文は Stop hook の項目だけを挙げるので、1つ目の AC のあとは事実と食い違う。表を直し、節を足せば満たせる
- ac-check | 初回合意の版から候補版までの差分に、`github-bot/` の下のファイルが無い。 | 依頼者の決まり（coding bot は触らなくていい）。`github-bot/.github/coding-bot/engines/_claude.sh` 112〜115 行と `run-action.sh` 1015〜1018 行（bot は製品の `.claude/settings.json` の hook を読み、Stop hook だけを `PDH_STOP_HOOK=off` で止める） | bot も製品の `.claude/settings.json` を読むので、1〜3つ目の AC を満たすのに `github-bot/` を変える所は無い。満たせる
- ac-read | PDH を入れた製品を Claude Code で作らせる人は、長い会話で要約が入り、ほかの大きなスキルに押されて PDH のスキルが付け直されなかったときも、要約の直後に hook が agent に `pdh/skills/pdh/SKILL.md` を読み直させて `pdh.py status` を実行させるので、人が手順を思い出させなくても agent は同じ手順で続けられる。製品の人は、付け直されない条件と確かめた版を known-limits で、hook が入ることと外し方を `INSTALL.md` で知る。Codex CLI の利用者が得るのは、この hook を足さないという記録だけ（ac-read-1） | (1) 1つ目の AC で、製品が別の `matcher` でこの command を入れていると項目は足されず、前半の「`matcher` が `compact` の項目が1つある」と食い違う。(2) 5つ目の AC の外し方「項目を消す」は、次の更新でまた足されることを書かせていない。(3) 5つ目の AC の「hook の節」がどの節か決まらない。(4) 3つ目の AC は手で打つ `/compact` だけで、自動の要約を扱っていない。`invoked_skills` に `pdh` が無いことは変更の結果ではなく前提。(5) 4つ目の AC の Codex の項目は手段だけで、影響と見張りの欄を求めていない。(6) 6つ目の AC は手段の制約で、bot の run でも hook が動き文が出ることを AC が述べていない。(7) AC が扱っていない場面: PDH と関係ない会話での要約でも文が出て SKILL.md を読ませ `status` を実行させる（Stop hook には PDH のコマンドを実行していない会話では何もしない条件がある）。Codex CLI で作らせる人。GitHub の bot に任せる人。自動の要約。配布元の repo で PDH を使う場面（`install.py` は配布元への導入を断るので hook が入らない）。`.claude/settings.json` が JSON として読めないとき | (1) 直した。1つ目の AC を「含む項目が無ければ足す、あれば足さない」の形にした。(2) 直した。5つ目の AC の外し方に、消しても次の更新でまた足されることを入れた（今の `INSTALL.md` の Stop hook の外し方と同じ）。(3) 直した。`## Stop hook` の節と並べて新しく足す節と書いた。(4) 自動の要約は3つ目の AC に足した。issue の起きることは長い会話で入る自動の要約でも起き、直すのに要る（PM が `CLAUDE_CODE_AUTO_COMPACT_WINDOW=60000` で再現し、自動の要約のたびに hook が動き、2回目からは PDH のスキルが付け直されないことを見た）。`invoked_skills` に `pdh` が無いことは、issue の場面で hook が働くことを確かめる条件として残す。(5) 直した。Codex CLI には hook を入れないので案内が出ないことを影響として書く形にし、見張りの欄に試験の名前を求めた。(6) 2つ目の AC に `PDH_STOP_HOOK` の値によらず文を出すと書き、bot の run でも同じ文が出ることを AC にした。6つ目の AC は依頼者の決まりなので残す。(7) PDH と関係ない会話: 2つ目の AC の文を「この会話で PDH のチケットを進めていて、本文が会話に無ければ」の条件付きにした（hook が会話を読んで見分ける形は、スキルを呼んだだけで PDH のコマンドをまだ実行していない会話を外すので選ばない）。Codex CLI: AC に入れず、4つ目の AC の行と、今ある「確かめていないこと」の行（known-limits）で扱う（issue は Claude Code の付け直しを扱う。Codex に hook を足すと `~/.codex/config.toml` に信頼を書く必要があり、監督の指示で選ばない）。bot: (6) で扱った。自動の要約: (4) で扱った。配布元の repo: AC に入れず起票の候補にした（issue の起きることは製品の agent の話で、配布元の `.claude/settings.json` はインストーラーの外）。JSON として読めないとき: 直さない。今の版でも同じファイルに Stop hook を足すときに導入を止めてパスを表示する（直す前の版でも同じ動き）。扱いは ticket.md の「依頼者が決めたこと」の、AC の読み手が挙げた場面の決まりと、読み手の指摘を照らす順で PM が選んだ

## 再現（PM。repo の外の使い捨ての project）

- 12/08、claude 2.1.334。使い捨ての project に、main の `skills/pdh/SKILL.md` の写し（`pdh-copy`）と 24,000 文字を超えるスキル5つ（`big1`〜`big5`）を置き、project の `.claude/settings.json` の `hooks.SessionStart` に `matcher` が `compact` の項目（入力と transcript を控えて印の1行を出す probe）を置いた。`claude -p --input-format stream-json --output-format stream-json --verbose --setting-sources project --tools "" --strict-mcp-config` の1つの process に送った。GitHub issue 118 のチケットの `tests/compact_budget_trial.py` と同じ作り。送ったのは公開している SKILL.md の文と、試験用の長いスキルと短い問いだけ。
  - `/compact` の回: `/pdh-copy`・`/big1`〜`/big5`・`/compact`・「hook が伝えた文をそのまま答えて」。要約のあとの `invoked_skills` は `big5`〜`big1` だけ。hook は入力に `"source": "compact"` を受けて動き、出力は `hook_success`（`hookName` が `SessionStart:compact`）の `content` に入り、model はその文を答えた。hook が動いた時点の transcript には、要約の境目（`compact_boundary`）も `invoked_skills` もまだ無かった。
  - 自動の回: `/compact` を外し、`CLAUDE_CODE_AUTO_COMPACT_WINDOW=60000` を渡した。`trigger` が `auto` の要約が3回入り、3回とも同じ hook の出力が入った。`pdh-copy` は1回目には付け直され、2・3回目には付け直されなかった。

## PM が選んだこと

- 別の進め方（`next --alternatives`）は回さない。このチケットは DB のスキーマも、外部が使う API・CLI の契約（`install.py` の引数と出力の形）も変えない（`next` の needs: の条件に当たらない）。
- Codex CLI の `.codex/hooks.json` には hook を足さない。足すと Codex がその項目を信頼し直すまで飛ばし、信頼するには `~/.codex/config.toml` に書く必要がある（`INSTALL.md` 122〜123 行目）。監督の指示「利用者の手元の `~/.claude` と `~/.codex` の設定を書き換える形は選ばない」で決まる。Codex CLI で要約のあとにスキルの本文が残るかは `docs/known-limits.md` の「確かめていないこと」に残す。
- hook は、PDH のスキルが付け直されたかを見分けずに、要約のたびに同じ文を出す。hook が動いた時点の transcript には `invoked_skills` がまだ無く、hook の中では見分けられない（上の再現）。Claude Code の付け直しの数え方を hook の中で真似ると、Claude Code の版が変わったときに黙って外れる。pdh の決め方（毎回同じに動く所は、保証したいことが仕組みで成り立つ形で決める。保証したいのは「要約のあとの会話に、PDH の手順の場所と読み直す指示が入る」こと）で決まる。

## 起票の候補（AC の外。起票はせず、報告に並べる）

- 配布元の repo（pdh 自身）の `.claude/settings.json` には、インストーラーが配布元への導入を断るので、この hook が入らない。Stop hook は手で入れてある。配布元で PDH を使って開発する会話でも同じ場面は起きうる。
- Codex CLI で、会話を要約したあとに pdh のスキルの本文が残るかは確かめていない（known-limits の「確かめていないこと」に前からある）。codex-cli 0.166.0 の本体には `PreCompact`・`PostCompact`・`SessionStart` の hook の名前があるが、出力が会話に入るかは見ていない。
- request | Q1 | open | human | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: 完了条件（AC）に合意してください。
- request | Q1 | closed | Q1=1（AC 1〜6 のとおり、Claude Code の製品にだけ hook を入れる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 依頼者が 12/08 に会話で GitHub issue 161 を直すと決めた（Q373 への答え）。issue 161 は Claude Code の付け直しの上限の場面で、AC はそれを Claude Code の手で打った要約と自動の要約の両方で直す。2 は利用者の ~/.codex/config.toml に信頼をもう1件書く形で、導入で Codex の信頼を書くのをやめる方向の GitHub issue 114 と食い違い、Codex 側の動きも確かめていないので、Brief の費用の行『AC に要る以上のコード』に当たる。3 は issue が直らない。Codex CLI で要約のあとにスキルが残るかは前から known-limits の『確かめていないこと』にあり、このチケットで新しく生まれる制約ではない。

## 合意

- 依頼の番号の対応: 記録の Q1 は、会話の Q440（監督が渡した番号）。
- 依頼の番号の対応: 記録の Q2（完了の承認）は、会話の Q441（監督が渡した番号の範囲 Q440〜Q449 から）。
- first-agreement | 76832ade60d45518d9b383007df893942e1f5c51 | Q1=1（AC 1〜6 のとおり、Claude Code の製品にだけ hook を入れる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 依頼者が 12/08 に会話で GitHub issue 161 を直すと決めた（Q373 への答え）。issue 161 は Claude Code の付け直しの上限の場面で、AC はそれを Claude Code の手で打った要約と自動の要約の両方で直す。2 は利用者の ~/.codex/config.toml に信頼をもう1件書く形で、導入で Codex の信頼を書くのをやめる方向の GitHub issue 114 と食い違い、Codex 側の動きも確かめていないので、Brief の費用の行『AC に要る以上のコード』に当たる。3 は issue が直らない。Codex CLI で要約のあとにスキルが残るかは前から known-limits の『確かめていないこと』にあり、このチケットで新しく生まれる制約ではない。

## 実装者の確認

- `tests/test_entry_migration.py` に置いた登録コマンドの試験は、旧実装で `hooks.SessionStart` が無いため失敗し、実装後は同じ入口で案内の全文、終了コード、案内が出ない条件を確認できた。設定の生成と shell の実行はこの試験で、導入・更新と再確認は既存の `tests/test_install_minimal.py` で確認した。
- 反例 review-1 を受けて同じ試験に submodule と入れ子の submodule を足した。修正前は両方のルートと下のディレクトリの計4か所で出力が空のため失敗し、修正後は4か所すべてで案内の全文と終了コード 0 を確認した。

## 反例と差分の読み手

- 反例の読み手 review-1（1648d60）: 製品の checkout の git submodule の中で要約の hook が動くと、`git rev-parse --show-toplevel` が submodule のルートを返し、案内が出ない。PM が使い捨ての製品で再現した（`tickets/` では出て、`vendor/lib`・`vendor/lib/src` では出ない）。2つ目の AC の「製品の checkout の中のディレクトリ」に当たり、AC を満たしていないので直す（pm-common の、読み手の指摘を照らす順の (2)・(3)）。判定は needs-fix。
- review-1 が「選ばなかった候補」に挙げた `PDH_WORKER=`（空の値）で案内が出ることは直さない。AC の「環境変数 `PDH_WORKER` があるとき」は、Stop hook と同じく空でない値を指す（`INSTALL.md` に「空でない」と書いた）。
- 直し: implement-2（implement-1 の会話を再開）が `COMPACT_COMMAND` を、`git rev-parse --show-toplevel` から `--show-superproject-working-tree` で上の作業ツリーをたどって `pdh/scripts/pdh-compact-hook.sh` を探す形にした（2789c0f）。製品の試験に submodule と入れ子の submodule の場面を足し、直す前の command で落ちることを worker が確かめた。PM は同じ再現手順を直したあとの版に当て、`vendor/lib`・`vendor/lib/src` で案内が出ることと、PDH を入れていない repo・git でないディレクトリ・`PDH_WORKER` の動きが変わらないことを見た。チケットの試験にも submodule の場面を足し、3つ目の AC の Claude Code の回（manual・auto）も直したあとの版で回し直した。判定は ok に書き換えた（前の needs-fix の行は 6a8fc12 にある）。
- 差分の読み手 review-2（1b8dc27）: 指摘なし。PDH_WORKER の空文字と bot の run を確かめていないことに挙げた。前者は Stop hook と同じ読み方で直さない。後者は承認の依頼に、確かめていないこととして書く。

## 結果（完了の承認を聞く時点。候補版 6b56357）

依頼は Q1=1（会話の Q440。監督が依頼者に代わって選んだ）で、AC 1〜6 のとおり Claude Code の製品にだけ hook を入れた（`first-agreement` の行）。

- `scripts/pdh-compact-hook.sh`（新しい）: 要約のあとに「PDH のスキルが付け直されないことがある。PDH のチケットを進めていて本文が会話に無ければ、`pdh/skills/pdh/SKILL.md` を読み直して `python3 pdh/scripts/pdh.py status` を実行する」の1行を出す。`PDH_WORKER` が空でなければ何も出さない。transcript は読まない。
- `migration.py`: インストーラーが `.claude/settings.json` の `hooks.SessionStart` に `matcher: compact` の項目を1つ足す（`command` にこのスクリプトを含む項目がどの `matcher` にもあれば足さない）。command は `git rev-parse --show-toplevel` から submodule の親の作業ツリーをたどってスクリプトを探し、無ければ何もせず 0 で終わる。Stop hook の登録と同じ関数（`register_hook`）にまとめた。`.codex/hooks.json` には足さない。
- `INSTALL.md`: 導入先の表を2行に分け、「要約のあとの hook」の節を足した（項目、文、何も出さない場合、submodule、Codex に足さない理由、bot の run、外し方）。`scripts/README.md` の表に1行。
- `docs/known-limits.md`: 「受け入れた制約」の要約の行に、合計の上限 25,000 と順、2.1.334 での場面、hook による回避、Codex CLI では案内が出ないこと、見張りの試験の名前を足した。
- 試験: `tests/test_entry_migration.py`（登録、足さない条件、登録した command を submodule を含む場所で動かす）、`tests/test_install_minimal.py`（新規導入と前の版からの更新）。
- `github-bot/`、`skills/pdh/SKILL.md`、`pdh/`、この repo 自身の hook の設定は変えていない。

確かめたこと（`evidence.md`、`tests/coverage.tsv`、版 1e26a68）:

- AC1・2: チケットの `tests/test_installed_hook.py`（install.py で入れた製品、linked worktree、submodule）と、製品の試験4件。
- AC3: チケットの `tests/compact_hook_trial.py` を claude 2.1.334 で manual と auto の2回。どちらも9つの照合が真。
- AC4〜6: チケットの `tests/test_docs.py`。初回合意の版の文書では3件が落ちる。
- 反例の読み手 review-1: 製品の git submodule の中では案内が出なかった。2つ目の AC を満たさないので直し（2789c0f）、同じ手順で出ることを確かめて ok にした。
- 差分の読み手 review-2: 指摘なし。
- 全体試験: 824b707 で通った（`suite-pass`）。

確かめていないこと: Claude Code の対話の画面そのもの（1つの process で続く `claude -p` の stream-json で確かめた）、GitHub の coding-bot の run（コードを読んだだけ）、2.1.334 より後の版、agent が案内どおりに読み直すか（LLM の動き）。

起票の候補: 配布元の repo の `.claude/settings.json` にこの hook が入らない（インストーラーは配布元への導入を断る）。Codex CLI で要約のあとにスキルが残るか（known-limits に前からある）。どちらも監督が閉じたあとに扱う。
- request | Q2 | open | human | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: チケットを閉じてよいか、完了を承認してください。
- request | Q2 | closed | Q2=1（承認して閉じる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版 d757724 の製品の差分は依頼の文の7ファイル、main とぶつからない、初回合意の版 76832ad から github-bot/ の差分が無い、チケットの試験は候補版で通り初回合意の版で落ちる（docs 3件と導入の1件）、suite-pass の 824b707 と候補版で製品が同じ、known-limits の行は AC の約束を打ち消さず、AC は閉じている（行の中の『など』は main の行から変わらない）。確かめていないこと（対話の画面、bot の run、後の版）は依頼に書いてあり、合意した AC の外。

## 完了の承認

- approval | d7577248a6a360dc088d52f3e83588a99ccacf9c | Q2=1（承認して閉じる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版 d757724 の製品の差分は依頼の文の7ファイル、main とぶつからない、初回合意の版 76832ad から github-bot/ の差分が無い、チケットの試験は候補版で通り初回合意の版で落ちる（docs 3件と導入の1件）、suite-pass の 824b707 と候補版で製品が同じ、known-limits の行は AC の約束を打ち消さず、AC は閉じている（行の中の『など』は main の行から変わらない）。確かめていないこと（対話の画面、bot の run、後の版）は依頼に書いてあり、合意した AC の外。
