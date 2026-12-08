## Q1 open | human | 2026-12-08T07:07:19Z#human-agreement | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: 完了条件（AC）に合意してください。
    PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: 完了条件（AC）に合意してください。
    
    **件名**　PDH（配布元）のチケット 261208-065704-compact-hook-rereads-pdh-skill。Claude Code で会話の要約が入ったあと、PDH のスキルが付け直されなくても agent が手順を読み直せるようにします。その AC に合意してください。
    
    **背景と理由**
    
    - Claude Code 2.1.334 は、会話を要約（compaction）したあとにスキルを付け直すとき、付け直すスキルの合計にも上限（見積もりで 25,000）を持ちます。新しく呼んだ順に足し、上限を超えた古いスキルは付け直しません。PDH のスキルのあとに長いスキル（20,000 文字を超えるもの）を5つ呼ぶと、PDH のスキルは付け直されず、そのことを知らせる案内も出ません。agent は PDH の手順を読まないまま作業を続けます。
    - 実物で確かめたこと（使い捨ての project、claude 2.1.334）:
      - `/compact` を打った回も、`/compact` を打たずに自動の要約が入った回も、長いスキルを5つ呼んだあとの要約では PDH のスキルが付け直されませんでした（issue の場面を再現）。
      - project の `.claude/settings.json` に置いた SessionStart の hook（要約のときだけ動く `matcher: compact`）は、手で打った要約でも自動の要約でも毎回動き、その出力は要約のあとの会話に入りました。model に聞くと、その文をそのまま答えました。
      - hook が動く時点では、PDH のスキルが付け直されたかはまだ記録に無く、hook の中では見分けられません。そのため、要約のたびに同じ案内を出す形にします。
    - 今の PDH が製品に入れる hook は、Stop hook（agent が返答を終えるときに働く）だけです。要約のあとに働くものはありません。
    - Codex CLI は、信頼した hook だけを実行し、その信頼は利用者の `~/.codex/config.toml` に記録されます。Codex 用の設定（`.codex/hooks.json`）に hook を足すと、信頼し直すまで Codex はその hook を飛ばします。
    
    **終わると、誰が何をできるようになるか**
    
    PDH を入れた製品を Claude Code で作らせる人は、長い会話で要約が入り、PDH のスキルが付け直されなかったときも、agent が要約の直後に案内を受けて `pdh/skills/pdh/SKILL.md` を読み直し、`pdh.py status` で今の番を確かめてから続けるので、人が手順を思い出させなくても同じ手順で進みます（agent が案内どおりに読むかは LLM 次第で、保証できるのは案内が会話に入るところまで）。GitHub の bot の run でも同じ案内が出ます。Codex CLI では案内は出ません。
    
    **AC の全文**
    
    1. インストーラー（`install.py`）は、PDH を入れる製品と更新する製品の `.claude/settings.json` の `hooks.SessionStart` に、`command` が `pdh/scripts/pdh-compact-hook.sh` を含む項目が無ければ、`matcher` が `compact` でそのファイルを呼ぶ項目を1つ足す。含む項目があれば足さない。製品がそのファイルに入れていた設定とほかの hook は残る。導入を commit したあとの `install.py --check` は `PDH already up to date` を出す。`.codex/hooks.json` には `SessionStart` の項目を足さない。
    2. 1つ目の AC で足した項目の `command` を、製品の checkout の中のディレクトリか、チケットの worktree の中のディレクトリで動かすと、環境変数 `PDH_STOP_HOOK` の値によらず、次の2つを書いた文を標準出力に出して終了コード 0 で終わる: 会話の要約のあとに PDH のスキルが付け直されないことがあること、この会話で PDH のチケットを進めていて PDH のスキルの本文が会話に無ければ `pdh/skills/pdh/SKILL.md` を読み直して `python3 pdh/scripts/pdh.py status` を実行すること。環境変数 `PDH_WORKER` があるときと、その checkout に `pdh/scripts/pdh-compact-hook.sh` が無いときは、何も出さずに終了コード 0 で終わる。
    3. Claude Code 2.1.334 で、1つ目の AC のとおりに PDH を入れた使い捨ての製品の1つの会話の中で、PDH のスキル（`/pdh`）を呼び、そのあとに 20,000 文字を超えるスキルを5つ呼んでから `/compact` を打つと、要約のあとの transcript の `invoked_skills` に `pdh` が無く、`hookName` が `SessionStart:compact` の hook の出力として2つ目の AC の文が入っている。`/compact` を打たずに、環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` で要約の閾値を下げて自動の要約を起こしたときも、要約のあとの transcript に同じ hook の出力が入っている。
    4. `docs/known-limits.md` の「受け入れた制約」の、Claude Code が要約のあとにスキルを付け直す行に、次の5つが書いてある: 付け直すスキルの見積もりの合計の上限（25,000。新しく呼んだ順に足し、上限を超えたスキルは付け直さない）、それを確かめた Claude Code の版（2.1.334）と場面（PDH のスキルのあとに 20,000 文字を超えるスキルを5つ呼ぶと、PDH のスキルが付け直されない）、回避として1つ目の AC の hook が要約のあとに2つ目の AC の文を出すこと、Codex CLI にはこの hook を入れないので要約のあとの案内は出ないこと、見張りの欄に1つ目と2つ目の AC を確かめる試験の名前。
    5. `INSTALL.md` の導入先の表と、`## Stop hook` の節と並べて新しく足す要約のあとの hook の節に、インストーラーが `.claude/settings.json` に1つ目の AC の項目を足すこと、2つ目の AC の動き、外し方（項目を消しても次の更新でまた足されること、止めたままにするには項目を残して `command` の先頭に `: ` を足すこと）が書いてある。
    6. 初回合意の版から候補版までの差分に、`github-bot/` の下のファイルが無い。
    
    **今回やらないこと**
    
    - Codex CLI には hook を入れません。Codex で要約のあとに PDH のスキルの本文が残るかは、前から known-limits の「確かめていないこと」にあり、そのまま残します。codex-cli 0.166.0 の本体には要約の前後の hook の名前がありますが、出力が会話に入るかは確かめていません。
    - 配布元の repo（pdh 自身）の `.claude/settings.json` には、この hook は入りません（インストーラーは配布元への導入を断ります。Stop hook は手で入れてあります）。起票の候補として報告に並べます。
    - `github-bot/` は変えません（決まり「coding bot は触らなくていい」）。bot は製品の `.claude/settings.json` を読むので、変えなくても bot の run で案内が出ます。
    
    **確かめられなかった前提**
    
    - Claude Code の対話の画面そのものでは試していません。対話と同じく1つの process で続く会話（`claude -p` の stream-json）で確かめました。
    - 2.1.334 より後の版は確かめていません。AC 4 の行の再判断条件にします。
    - 製品に入れた形（`pdh/scripts/` のファイルを呼ぶ項目）での確かめは、実装のあとに AC 3 で行います。合意の前に試したのは、同じ種類の hook を手で置いた project です。
    
    **PM が決まりで選んだこと**
    
    - Codex の設定には hook を足しません（監督の指示「利用者の手元の `~/.claude` と `~/.codex` の設定を書き換える形は選ばない」）。
    - hook は、PDH のスキルが付け直されたかを見分けずに、要約のたびに同じ案内を出します。hook が動く時点では見分けられず、Claude Code の数え方を真似ると版が変わったときに黙って外れるためです（pdh の決め方「毎回同じに動く所は、保証したいことが仕組みで成り立つ形で決める」）。
    - AC の読み手（ac-read-1）の指摘の扱い: 足す・足さないの条件の食い違い、外し方の書き方、`INSTALL.md` のどの節か、known-limits の行の欄、bot の run での動き、PDH と関係ない会話での案内の文は、AC を直しました。自動の要約は、issue の起きることを直すのに要るので AC 3 に足しました（再現済み）。Codex CLI は AC に入れず known-limits で扱い、配布元の repo は起票の候補にしました。`.claude/settings.json` が JSON として読めないときは、今の版でも導入を止めてパスを表示するので直しません。決まり「AC の読み手が挙げた場面は、issue の起きることを直すのに要るものだけを AC に入れる」によります。
    - 別の進め方を出す役（`next --alternatives`）は回していません。DB のスキーマも、外部が使う API・CLI の契約も変えないためです。
    
    **利用者が判断すること**　この AC で進めてよいか。響く失敗は、要約のあとに agent が PDH の手順を読まずに、合意していない範囲のコードを書いたり、確かめずに完了と言ったりすることです（Brief の許せない失敗）。
    
    **選択肢**
    
    1. **(推奨) AC 1〜6 のとおり進める。** Claude Code の製品に、要約のあとに案内を出す hook を入れる。Codex CLI には入れない。
       - 得るもの: Claude Code では、手で打った要約でも自動の要約でも、要約のたびに PDH の手順の場所と読み直す指示が会話に入ります（実物で確かめた仕組み）。製品の設定に足すのは `.claude/settings.json` の項目1つで、利用者の `~/.claude`・`~/.codex` には書きません。外し方は `INSTALL.md` に書きます。
       - 失うもの: PDH のスキルが付け直された要約のあとにも同じ案内が出ます（agent が「本文が会話にあるか」を見て判断する文にします）。Codex CLI では案内が出ません。agent が案内どおりに読み直すかは保証できません。
       - 推奨する理由: Brief の許せない失敗「合意していない AC で作られる」「確かめていない AC があるのに完了と言われる」が、要約のあとに手順を失うことで起きうる場面を、再現できた Claude Code で塞ぎます。外部制約の「会話でも GitHub の bot でも動く」も、bot が同じ設定を読むので満たします。
    2. **Codex CLI にも同じ案内の hook を入れる（AC を足す）。**
       - 得るもの: Codex CLI でも、要約のあとに案内が出る見込みがあります。
       - 失うもの: インストーラーが、利用者の `~/.codex/config.toml` に、この hook の信頼をもう1件書くことになります（今の Stop hook と同じやり方）。Codex が要約のあとに PDH のスキルを失うのか、要約の hook の出力が会話に入るのかを、まだ確かめていません。確かめる作業が増え、確かめられなければ AC を「測って記録する」形に書き直します。
    3. **hook を入れず、known-limits に合計の上限の行を足すだけにする。**
       - 得るもの: 製品の設定に何も足しません。
       - 失うもの: 要約のあとに PDH のスキルが付け直されなくても、agent は気づけません。issue の起きることは直りません。
    
    **返し方**　`Q1=1` のように番号で答えてください。AC の文を直したいときは、直したい AC の番号と文を書いてください。`Q1=1` なら、このチケットを start して実装に進み、完了の承認を聞く所で止まります。

## Q1 closed | human | 2026-12-08T07:09:00Z@76832ade60d45518d9b383007df893942e1f5c51 | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: 完了条件（AC）に合意してください。
    Q1=1（AC 1〜6 のとおり、Claude Code の製品にだけ hook を入れる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 依頼者が 12/08 に会話で GitHub issue 161 を直すと決めた（Q373 への答え）。issue 161 は Claude Code の付け直しの上限の場面で、AC はそれを Claude Code の手で打った要約と自動の要約の両方で直す。2 は利用者の ~/.codex/config.toml に信頼をもう1件書く形で、導入で Codex の信頼を書くのをやめる方向の GitHub issue 114 と食い違い、Codex 側の動きも確かめていないので、Brief の費用の行『AC に要る以上のコード』に当たる。3 は issue が直らない。Codex CLI で要約のあとにスキルが残るかは前から known-limits の『確かめていないこと』にあり、このチケットで新しく生まれる制約ではない。

## Q2 open | human | 2026-12-08T08:11:09Z#approval | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: チケットを閉じてよいか、完了を承認してください。
    PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: チケットを閉じてよいか、完了を承認してください。
    
    **件名**　PDH（配布元）のチケット 261208-065704-compact-hook-rereads-pdh-skill の完了の承認。候補版は d7577248a6a360dc088d52f3e83588a99ccacf9c です。
    
    **このチケットで達成したこと**
    
    - 対象の利用者と環境: PDH を入れた製品を Claude Code（2.1.334 で確かめた）で作らせる人。会話でも GitHub の coding-bot の run でも、製品の `.claude/settings.json` を読む Claude Code が対象です。Codex CLI は対象外です（合意どおり）。
    - できるようになったこと: 長い会話で要約（手で打つ `/compact` と自動の要約の両方）が入ると、要約の直後に次の文が会話に入ります。PDH のスキルが付け直されなかったときも、agent はこの文を見て `pdh/skills/pdh/SKILL.md` を読み直し、`pdh.py status` で今の番を確かめてから続けられます。
      > PDH: 会話が要約された。Claude Code が要約のあとに付け直すスキルには合計の上限があり、PDH のスキルが付け直されないことがある。この会話で PDH のチケットを進めていて、PDH のスキルの本文が今の会話に無ければ、続ける前に pdh/skills/pdh/SKILL.md を読み直し、python3 pdh/scripts/pdh.py status を実行する。
    - しくみ: インストーラー（`install.py`）が、新規導入と更新で、製品の `.claude/settings.json` の `hooks.SessionStart` に `matcher: compact` の項目を1つ足します。項目の command は、git の作業ツリーのルート（製品の submodule の中なら親の作業ツリーまでたどる）にある `pdh/scripts/pdh-compact-hook.sh` を呼びます。無ければ何もせず終わります。worker と読み手の会話（`PDH_WORKER` が空でない）では何も出しません。`.codex/hooks.json` と、利用者の `~/.claude`・`~/.codex` には書きません。
    - 結果を左右した試験の開始条件:
      - 導入は、使い捨ての製品の repo（`product-brief.md`・`tickets/`・`scripts/test-all.sh` を commit 済み）に、codex を PATH から外し `OPENAI_API_KEY` を渡さずに、この版の `install.py --target <製品>` で入れました。
      - 本物の Claude Code の回は、その製品で、ログイン済みの `claude` 2.1.334 を `claude -p --input-format stream-json --output-format stream-json --verbose --setting-sources project --tools "" --strict-mcp-config` の1つの process で動かしました。`PDH_STOP_HOOK=off` を付け、`OPENAI_API_KEY` は渡していません。対話の画面では動かしていません。
    
    **利用者が確かめる方法**
    
    以下のパスはチケットを閉じる前のものです。閉じたあとは `tickets/done/261208-065704-compact-hook-rereads-pdh-skill/` の下に移ります。
    
    1. 導入と hook の文（AC 1・2）
       - 開始場所: 候補版の checkout のルート。
       - 準備: 無し（`claude` と `codex` は使いません）。
       - 操作: `bash tickets/261208-065704-compact-hook-rereads-pdh-skill/tests/test-ticket-local.sh`
       - 成功の印: 2つの `OK` が出て、終了コードが 0。1つ目の試験は、使い捨ての製品に `install.py` で入れて commit し、`--check` と2回目の導入が `PDH already up to date` を出すことと、製品の `tickets/`・linked worktree の `tickets/`・submodule の `vendor/lib` と `vendor/lib/src` で上の文が出ることを見ます。
       - 手で見るなら: 使い捨ての製品に `python3 <候補版>/install.py --target <製品>` で入れたあと、`.claude/settings.json` の `hooks.SessionStart` に `"matcher": "compact"` の項目が1つあること、その `command` を製品の `tickets/` で `sh -c '<command>'` と動かすと上の1行が出ること。
    2. Claude Code の要約のあと（AC 3）
       - 開始場所: 候補版の checkout のルート。
       - 準備: `claude` 2.1.334 にログインしていること。数回分の計算料金がかかります。
       - 操作: `env -u OPENAI_API_KEY python3 -B tickets/261208-065704-compact-hook-rereads-pdh-skill/tests/compact_hook_trial.py manual`（自動の要約は `auto`）
       - 成功の印: 標準出力の JSON の `checks` がすべて `true`。`compactions` の要約のあとの `invoked_skills` に `pdh` が無く、`hooks` に上の文が1つ入っていること。
    3. 文書（AC 4〜6）
       - `INSTALL.md` の導入先の表と「要約のあとの hook」の節、`docs/known-limits.md` の57行目を読みます。上の 1 の試験に含まれる `test_docs.py` が、要る要素と `github-bot/` の差分が空であることを見ています。
    
    **AC ごとの確かめ**（`evidence.md`。確かめた版は、AC 1〜6 が 1e26a688d21d5d03f159ae44dc8dc679283ff9dd）
    
    1. AC 1: チケットの `tests/test_installed_hook.py`（製品の `model` と2つの hook が残る、`SessionStart` は `matcher: compact` の1項目、`.codex/hooks.json` の鍵は `Stop` だけ、commit 後の `--check` と2回目の導入）と、製品の試験 `test_hooks_are_added_once_beside_the_projects_own_settings`、`test_fresh_check_is_read_only_and_reapply_is_a_no_op`、`test_update_from_the_release_without_instructions`。
    2. AC 2: 同じチケットの試験で、製品の `tickets/`・linked worktree の `tickets/`・submodule の中で同じ1行を出して 0、`PDH_STOP_HOOK=off` でも同じ、`PDH_WORKER=ac-read-1` と PDH を入れていない repo では何も出さず 0。製品の試験 `test_registered_compact_command_notifies_only_in_product_checkouts_outside_workers` は、入れ子の submodule と git でないディレクトリも見ます。
    3. AC 3: チケットの `tests/compact_hook_trial.py` を claude 2.1.334 で manual と auto の2回回しました。どちらも9つの照合がすべて真です。manual は要約のあとに `pdh` が付け直されず、`SessionStart:compact` の出力が登録した command を直接動かした出力と一致しました。auto は要約が3回入り、3回とも hook の出力が入りました（2・3回目は `pdh` が付け直されなかった）。
    4. AC 4〜6: チケットの `tests/test_docs.py`。初回合意の版（76832ad）の文書で回すと、known-limits と INSTALL.md を見る3件が落ちます。`github-bot/` の差分は空です。
    
    **読み手の指摘と扱い**
    
    - 反例の読み手 review-1: 製品の checkout の git submodule の中で command が動くと、案内が出ませんでした。PM が使い捨ての製品で再現し、AC 2 の「製品の checkout の中のディレクトリ」を満たさないので直しました（command が submodule の親の作業ツリーをたどる）。直したあと、同じ手順で `vendor/lib`・`vendor/lib/src` で文が出ることと、PDH を入れていない repo・git でないディレクトリ・`PDH_WORKER` の動きが変わらないことを確かめ、判定を ok にしました。試験にも足しました。
    - review-1 の参考の候補（`PDH_WORKER=` の空の値で文が出る）は直していません。Stop hook と同じく「空でない値」を worker の印と読み、`INSTALL.md` にもそう書いてあります。
    - 差分の読み手 review-2: 指摘はありませんでした。
    
    **全体試験**　候補版の直前の 824b707 で `bash scripts/test-all.sh` が通りました（`suite-pass`）。そのあとの commit はチケットの記録だけです。
    
    **合意のあとに `docs/known-limits.md` で書き換えた行（「受け入れた制約」の57行目の全文）**
    
    - Claude Code は、会話を要約（compaction）したあとにスキルを付け直すとき、1つのスキルの本文の文字数（UTF-16 の単位）を 4 で割った値が 5,000 を超えると、先頭から 20,000 文字（末尾に足す切った印 `[... skill content truncated for compaction; …]` を含む）に切る。実際の tokenizer の token 数では数えない。12/08 に claude 2.1.334 の本体で確かめ、1つの会話の中でスキルを呼んでから `/compact` を打った transcript の `invoked_skills` で、`skills/pdh/SKILL.md` が最後の文まで丸ごと付け直され、24,056 文字の試験用のスキルが 20,000 文字に切られたことを見た。`skills/pdh/SKILL.md` は、GitHub issue 118・119・117 のチケットの前（初回合意の版）が 8,492 文字で実際の tokenizer では 6,454 token、後（そのチケットの版）が 8,556 文字で 6,479 token。どちらも `claude -p --output-format json` を1つの空のディレクトリで2回動かし、usage の、短い問いだけのときとの差で数えた（claude-opus-5-5・claude-sonnet-5-5・claude-haiku-5-5 で同じ値。ディレクトリを分けると、その名前の分だけ 2 ほど揺れる）。Claude Code の見積もりでは後の版が 2,139 で、5,000 を超えない。付け直すスキルの見積もりは新しく呼んだ順に足し、合計の上限 25,000 を超えたスキルは付け直さない。Claude Code 2.1.334 で、PDH のスキルのあとに 20,000 文字を超えるスキルを5つ呼ぶと、手で打った `/compact` と自動の要約のどちらでも PDH のスキルが付け直されなかった / Claude Code の版が数え方を実際の token 数に近いものに変えると、SKILL.md の後ろの節（「質問と引き継ぎ」など）が要約のあとに切られることがある。切られた本文の末尾には、スキルのファイルを読み直す案内が付く。合計の上限にかかると PDH の手順全体が付け直されない。Codex CLI にはこの hook を入れないため、要約のあとの案内は出ない / `pdh/scripts/pdh-compact-hook.sh` が要約のあとに案内を出す。PDH のチケットを進めていてスキルの本文が会話に無ければ、`pdh/skills/pdh/SKILL.md` を読み直して `python3 pdh/scripts/pdh.py status` を実行するよう伝える。agent が読み直すかは保証しない / Claude Code の版を上げたときか、要約のあとに SKILL.md が切られたか、hook の案内が出なかった報告が出たら、数え直し、後ろの節をスキルの外へ移すかを決める / `skills/pdh/SKILL.md`、`migration.py` の `SessionStart` 登録、`scripts/pdh-compact-hook.sh` / 見張り: `tests/test_entry_migration.py` の `test_hooks_are_added_once_beside_the_projects_own_settings` と `test_registered_compact_command_notifies_only_in_product_checkouts_outside_workers`、`tests/test_install_minimal.py` の `test_fresh_check_is_read_only_and_reapply_is_a_no_op` と `test_update_from_the_release_without_instructions`。SKILL.md の長さは `tests/gate/test_pdh_status.py` の `test_skill_describes_evidence_and_counterexample_before_diff_review` が 8,556 文字以下に抑える。通常の試験では本物の Claude Code を動かさない
    
    **確かめていないことと懸念**
    
    - Claude Code の対話の画面そのもの: 対話と同じく1つの process で続く `claude -p` の stream-json で確かめました。対話の画面で hook の文がどう見えるかは見ていません。影響: 画面の見え方が違っても、会話に入ることは同じ仕組みと見ています。回避: 上の「確かめる方法」の 2 で同じ照合を回せます。再調査の条件: 対話で要約のあとに案内が出なかった報告が出たとき。
    - GitHub の coding-bot の run: bot が `--setting-sources` を絞らずに `claude -p` を起こし、`PDH_WORKER` を渡さないことをコードで読んだだけで、bot の run は通していません。影響: bot の run で案内が出ない場合、bot では今までどおり要約のあとに手順を失うことがあります。再調査の条件: bot の run で要約が入ったとき、その会話の記録を見る。
    - 2.1.334 より後の Claude Code: 確かめていません。known-limits の行の再判断条件です。
    - agent が案内どおりに読み直すか: LLM の動きなので保証しません。保証するのは文が会話に入るところまでです（合意どおり）。
    - PDH のスキルが付け直された要約のあとにも同じ文が出ます（合意どおり。文は「本文が会話に無ければ」と条件を付けています）。
    - Codex CLI では案内が出ません（合意どおり。known-limits の行に書きました）。
    
    **起票した issue**　ありません。起票の候補が2つあり、閉じたあとに監督が重複を探して扱います。
    
    - 配布元の repo（pdh 自身）の `.claude/settings.json` に、この hook が入っていません（インストーラーは配布元への導入を断ります）。
    - Codex CLI で要約のあとに PDH のスキルの本文が残るか（known-limits の「確かめていないこと」に前からある行と同じ）。
    
    **DB の変更**　ありません。
    
    **利用者が判断すること**　候補版 d7577248a6a360dc088d52f3e83588a99ccacf9c で、このチケットを閉じてよいか。
    
    **選択肢**
    
    1. **(推奨) 承認して閉じる。** AC 1〜6 を候補版の試験と本物の Claude Code の回で確かめ、読み手の指摘は直すか理由を書いて扱い、全体試験も通っています。
    2. **直したい点を書いて差し戻す。** AC の番号と、直したい動きか文を書いてください。
    
    **返し方**　`Q2=1` のように番号で答えてください。`Q2=1` なら、承認を記録してから `./ticket.sh close` でチケットを閉じます。

## Q2 closed | human | 2026-12-08T08:15:23Z@703176092882d26a83eafe81be29157dcfa3b187 | PDH の GitHub issue 161（要約のあとに PDH のスキルが付け直されない）: チケットを閉じてよいか、完了を承認してください。
    Q2=1（承認して閉じる）。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決まり: 監督が自分で確かめた。main...候補版 d757724 の製品の差分は依頼の文の7ファイル、main とぶつからない、初回合意の版 76832ad から github-bot/ の差分が無い、チケットの試験は候補版で通り初回合意の版で落ちる（docs 3件と導入の1件）、suite-pass の 824b707 と候補版で製品が同じ、known-limits の行は AC の約束を打ち消さず、AC は閉じている（行の中の『など』は main の行から変わらない）。確かめていないこと（対話の画面、bot の run、後の版）は依頼に書いてあり、合意した AC の外。

