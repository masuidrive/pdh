# 経過

## 12/12 起票と AC の下書き（PM）

- 依頼者の 12/12 の答え（会話の Q800=1）で、GitHub issue 199・203・185・187 を並行して進める。issue の本文の「いつ見直すか」の「全体試験の記録を使い回す条件を変えるとき」は、GitHub issue 193 で条件が変わった 12/09 に来ている。
- 今の main（0ec09752）で issue の場面がまだ起きるかを、使い捨ての clone で確かめた。起きる。
  - 手で打つ形: 本体を「`sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` の終了コードがどちらも 0 のときだけ通る」ものにして commit し、SIGINT と SIGQUIT を `SIG_IGN` にした python3 から `./scripts/test-all.sh` を打つと、`int=0 quit=0` で通り、`.git/pdh-suite/` に通った記録が残った。同じ版を既定の扱いの親から `PDH_SUITE_RERUN=1` で打つと `int=130 quit=131` で落ちたが、`PDH_SUITE_RERUN` を付けずに打つと「Suite passed at …」で 0 を返した。
  - next の形: `tests/gate/test_pdh_status.py` の `NextTest` の部品（`build("suite", "approval")` と `configure_shebang_suite(..., helper=True)`）で同じ本体を置き、無視した親から手で打ってから `pdh.py next` を打つと、`did=ran-test` で「commit … の全体試験の記録を使用した」を出し、`suite-pass` に HEAD を書き、全体試験の worker を起こさなかった（`.git/pdh-workers/workers.json` が無い）。
- 原因: 手で打った全体試験の本体は、ヘルパー（`scripts/pdh.py` の `suite_entry`）の `subprocess.call` から起こされ、親の SIGINT・SIGQUIT の無視をそのまま受け継ぐ。next の worker は `scripts/spawn-worker.sh` が2つを既定の扱いに戻してから起こす（GitHub issue 181、a002de1）。記録のキー（`suite_result`）は tree と `scripts/test-env.sh` の値と platform だけで、シグナルの扱いを数えないので、扱いの違う2つの回が同じ記録を使う。通った記録を書くのは `suite_entry` の1か所だけ（`atomic_text(path, …)`）。
- この agent の shell tool（Claude Code の Bash）は SIGQUIT を無視している（`signal.getsignal(signal.SIGQUIT)` が 0。SIGINT は無視していない）。PM が手で打つ全体試験は、いつも「片方を無視した親」から打つ形になる。
- 直し方の案を2つ比べた。
  - 案1（AC の下書き）: ヘルパーが本体を起こすとき、SIGINT と SIGQUIT を既定の扱いに戻す。手で打った回も next の worker と同じ扱いで回るので、通った記録はそのまま使い回せる。試し: 使い捨ての clone で `suite_entry` の `subprocess.call` に、子で2つを `SIG_DFL` に戻す `preexec_fn` を足すと（2行）、無視した親から打っても `int=130 quit=131` になった。0 のときだけ通る本体は落ちて記録を残さず、130・131 のときに通る本体は通って記録を残し、次に打つと記録を使い回した。
  - 案2: 親が SIGINT か SIGQUIT を無視しているときは、通っても記録を残さない。手で打った回の扱いは今のまま。ただし上のとおり Claude Code の Bash は SIGQUIT を無視しているので、PM が手で打って通った回は使い回されず、next が約5分の全体試験をもう1回回す（Brief の許せない失敗「AC に要る以上の時間をかけられる」に触れる）。
  - 案1 を AC にし、案2 を合意の問いの2つ目の選択肢として依頼者に見せる。どちらも Brief・原則・依頼者の決まりで1つに決まらない（案1 は手で打った回の本体の扱いを変え、案2 は使い回しを減らす）。
- PM が選んだ: `next --alternatives` は回さない。変えるのは、ヘルパーが本体を起こすときに子へ渡すシグナルの扱いだけで、DB のスキーマも、`scripts/test-all.sh` の引数・出力・終了コードの決まりも変えない（`pdh.py status` の needs: の「DB のスキーマか、外部が使う API・CLI の契約を変えるなら」に当たらない）。別の進め方は上の案2 として問いに並べる。
- 利用者（PDH を入れた製品で全体試験を手で打つ PM・利用者）が判断・実行するのは、`suite-pass` を見て完了の承認に進むこと。手で打った回が next の回と違う扱いで通った記録が使い回されると、通っていない試験が通ったと記録される（Brief の許せない失敗「確かめていない AC や、満たしていない AC があるのに完了と言われる」）。

- ac-check | ヘルパーの1行目を持つ `scripts/test-all.sh` を、SIGINT と SIGQUIT の片方か両方を無視した親から打ったとき（打ち方によらず、ヘルパーの1行目から本体が起こされる回のすべて。`./scripts/test-all.sh`、`bash scripts/test-all.sh`、`sh scripts/test-all.sh`、絶対パスはここに入る）、本体の試験の中で起こした `sh -c 'kill -INT $$'` と `sh -c 'kill -QUIT $$'` の終了コードは、`pdh.py next` が起こす全体試験の worker の中と同じく 130 と 131 になる。どちらも無視しない親から打ったときも 130 と 131 になる（今と同じ） | main 0ec09752 の `scripts/pdh.py` の `suite_entry`（`run_body` の `subprocess.call`）、`scripts/spawn-worker.sh` 285〜303 行（worker の子で SIGINT・SIGQUIT・SIGPIPE・SIGXFZ・SIGXFSZ を既定に戻す）、`tests/gate/test_pdh_status.py` の `check_suite_worker_starts_with_default_int_and_quit`（worker の中で 130・131 になることを試す今の試験）。Python の `subprocess` の `restore_signals`（既定で SIGPIPE・SIGXFZ・SIGXFSZ を戻し、SIGINT・SIGQUIT は戻さない）。使い捨ての clone で、無視した python3 から打った回と、`preexec_fn` を足した版で打った回 | 今の main では、無視した親から打つと本体の中は `int=0 quit=0` で、worker の中（130・131）と違う。SIGPIPE・SIGXFZ・SIGXFSZ は手で打った回も Python が戻すので、worker と違うのは SIGINT と SIGQUIT の2つだけ。`preexec_fn` で子の2つを `SIG_DFL` に戻した版では、無視した親から打っても `int=130 quit=131` になった。`bash scripts/test-all.sh` の形も同じ `suite_entry` を通る（ヘルパーの1行目が python3 を exec する）。無視した python3 から `bash scripts/test-all.sh`、`sh scripts/test-all.sh`、絶対パスで打つと、どれも今の main では `int=0 quit=0`、`preexec_fn` を足した版では `int=130 quit=131` だった（ac-read-1 の指摘のあとに `sh` と絶対パスを足して打った）
- ac-check | GitHub issue 185 の場面（上の2つの終了コードがどちらも 0 のときだけ通る本体を、その版に通った記録が無いときに、SIGINT と SIGQUIT を無視した親から `PDH_SUITE_RERUN` を付けずに `./scripts/test-all.sh` で打つ）で、手で打った全体試験は 0 以外で終わり、通った記録を残さない。続けて同じ版で `pdh.py next` を打つと、「全体試験の記録を使用した」を出さず、`suite-pass` を書かず、全体試験の worker を起こす | main 0ec09752 の使い捨ての clone での再現（上の経過）。`scripts/pdh_next.py` の `suite_turn`（`passed_result` が commit を返し `PDH_SUITE_RERUN` が無く作業ツリーが汚れていなければ記録を使い、そうでなければ `launch_suite` で worker を起こす）。`NextTest` の部品で、記録が無いときに next が `did=started-worker` を返すこと（ヘルパーの無い本体で手で打ったあとの next） | 今の main では、手で打った回が通って記録が残り、next が「全体試験の記録を使用した」を出して `suite-pass` を書く（issue の場面が起きる）。`preexec_fn` を足した版では、手で打った回が `int=130 quit=131` で 1 を返し、その tree の記録は残らなかった。記録が無いときの next は全体試験の worker を起こす
- ac-check | 上の2つの終了コードが 130 と 131 のときに通る本体を、SIGINT と SIGQUIT を無視した親から `./scripts/test-all.sh` で打ったときは、本体が通り（今の版では本体の中が 0 と 0 になって落ちる）、手で打って通った回を記録する今の決まりのとおり通った記録を残し、続けて同じ版で打った `pdh.py next` は全体試験を起こさずに、その記録を使って `suite-pass` を書く | 使い捨ての clone の `preexec_fn` を足した版で、130・131 のときに通る本体を無視した python3 から打った回と、続けてもう1回打った回。`suite_turn` の記録を使う条件（上の行）。`tests/gate/test_pdh_status.py` の `test_suite_reuses_a_manual_success_and_writes_the_current_head`（手で打った記録を next が使う今の試験） | `preexec_fn` を足した版では、無視した親から打って通り、記録が残り、もう1回打つと「Suite passed at …」で記録を使った。next が記録を使う条件は記録の有無だけなので、記録が残れば next は全体試験を起こさずに `suite-pass` を書く。next まで通しての確かめは実装のあとに証拠で取る
- ac-read | PDH を入れた製品で agent に作業させている人のための変更。PM や本人が SIGINT・SIGQUIT を無視した親（agent の shell tool、CI、非対話シェルの `&`）から全体試験を手で回しても、残る記録は next の worker と同じシグナルの扱いで回した結果になり、`suite-pass` があれば通常の試験は通っていると信じてよくなる。手で通した記録を使い回して二度回さずに済む点は今と変わらない（ac-read-1、0ced6e6f） | (1) AC1 の範囲が `./` と `bash` の2つの打ち方だけで、絶対パスなど別の打ち方が書かれていない。(2) AC2 に、その版に通った記録がまだ無く `PDH_SUITE_RERUN` も付けない前提が書かれていない。(3) AC3 の「今と同じく通った記録を残し」は、今の版ではこの場面が落ちるので読み違えやすい。(4) issue の本文が無視する親の例に挙げる `nohup` は SIGHUP だけを無視し、SIGINT・SIGQUIT は無視しない。AC が扱っていない場面: 直したあとは、手で回した本体が呼び出し元のプロセスグループに届いた SIGINT で止まる（スクリプトから `./scripts/test-all.sh &` で回して端末で Ctrl-C を押すと、今は回り続ける）。SIGINT・SIGQUIT 以外のシグナル（SIGHUP・SIGTERM の無視、ブロック）。`pdh-update` だけで直るか。Claude Code・Codex CLI・GitHub の bot の各環境での確かめ | (1) AC の文を直した: 打ち方によらず、ヘルパーの1行目から本体が起こされる回のすべてと書き、`sh` と絶対パスも打って確かめた（ac-check の1行目）。直しは本体を起こす `run_body` の1か所で、打ち方を見分けないので、AC の範囲をコードの範囲に合わせた。(2) AC の文を直した: 記録が無いことと `PDH_SUITE_RERUN` を付けないことを場面に書いた。(3) AC の文を直した: 今の版では落ちること、手で打って通った回を記録する今の決まりのとおり記録を残すことを書いた。(4) issue の本文の誤り。AC は `nohup` を挙げていないので直さない（試験で無視した親を作るときは `signal.signal(…, SIG_IGN)` を使う）。AC が扱っていない場面は AC に足さない（PM が選んだ。監督が渡した PM の決まりの「AC の読み手が挙げた場面は、この issue の起きることを直すのに要るものだけを AC に入れる」）: Ctrl-C で止まる場面は、落ちて記録が残らないだけで誤って通ることは無く、next の worker と同じ扱いになる変更そのものなので、合意の問いの案1 の失うものとして依頼者に見せる（起票も known-limits への記入もしない）。SIGINT・SIGQUIT 以外のシグナルは、Python の `subprocess` が SIGPIPE・SIGXFZ・SIGXFSZ を戻し、SIGHUP・SIGTERM の扱いが手と worker で食い違う例はこのチケットで確かめていない。今の版でも同じ動きで、この issue の起きることに入らないので、起票の候補として監督に報告する（PDH の PM は GitHub に書かない決まり）。`pdh-update` は、製品の `scripts/test-all.sh` の1行目が `pdh/scripts` の `suite_entry` を呼ぶので、`pdh/scripts/pdh.py` が入れ替われば直る（製品のファイルは変えない）。各環境は「無視した親」の条件で扱われ、この agent の Claude Code の Bash が SIGQUIT を無視していることは確かめた（経過）。どれも AC には足さない
- request | Q1 | open | human | pdh（GitHub issue 185）: 手で回した全体試験の記録を next が使い回す条件を直すチケットの、完了条件（AC）と直し方を決めてください

- 合意の依頼を `request open` で開いた（記録の Q1、会話の Q830）。会話に出す形は tmp/q830-conversation.md。
- request | Q1 | closed | Q1=1（会話の Q830=1。12/12、依頼者の原文「推奨」。Q810・Q820・Q830・Q840 をまとめて推奨で答えた。この AC で進める。監督が伝えた依頼者の答え）
- first-agreement | 304072f93863dd7cfa9b5d926a0bf08d69f1291b | Q1=1（会話の Q830=1。12/12、依頼者の原文「推奨」。この AC で進める。監督が伝えた依頼者の答え）
- 監督の指示（12/12）: SIGHUP・SIGTERM の起票の候補は、確かめていないので起票しない。

## 12/12 実装・確かめ・レビュー（PM）

- 実装の worker implement-1（codex）が e5e4708f で `scripts/pdh.py` の `suite_entry` の `run_body` に、子の SIGINT・SIGQUIT を `SIG_DFL` に戻す `preexec_fn` を足し、`tests/gate/test_pdh_status.py` に AC ごとの試験を3つ足した（`test_manual_suite_starts_with_default_int_and_quit`、`test_failed_manual_signal_suite_starts_a_worker_on_next`、`test_successful_manual_signal_suite_is_reused_on_next`）。既存の `check_suite_worker_starts_with_default_int_and_quit` は、本体と親のシグナルを替える部品を共通にしただけで、確かめる中身は変えていない。
- 足した試験が直しを見分けることの確かめ: この版の試験を、scripts/ だけ初回合意の版 304072f9 にして回すと3つとも落ちた（AC1 は無視した12通りで 0 が出る、AC2 は手の回が通って記録が使われる、AC3 は手の回が exit 9）。この版の scripts では3つとも通った（coverage の before-fix-macos）。
- Linux: Docker の ubuntu 24.04（sh は dash、root でない利用者）で同じ試験と worker の試験の4件が通った（linux-docker）。
- 証拠を取るための gate-junit.sh と junit.py は、GitHub issue 181 のチケット（261208-210904-worker-signals-default）の tests/ から写した。
- 全体試験 suite-1 が 530f434d で exit 0（`test-all: all checks passed`）。
- 反例の読み手 review-1: AC を破る場面なし（ok）。いちばん近い候補は、Linux で core の上限が unlimited かつ core を作業ツリーに書く環境で、`ulimit -c 0` の無い AC3 の本体が SIGQUIT で core を書き、`suite-tree-changed:` で記録が残らない場面。PM の判断: 本体のあいだに tickets/ の外が変わった回は記録しない今の決まり（GitHub issue 193）で、記録しない向きに倒れるだけ。直す前の版でも無視しない親からは同じで、無視した親からは本体がそもそも落ちる（PM の決まりの「読み手の指摘の扱い」の(1)と(2)）。起票も known-limits への記入もしない。
- 差分の読み手 review-2: 指摘なし（ok）。
- 監督の指示（12/12）のとおり、SIGHUP・SIGTERM の候補は起票しない。このチケットで起票した issue は無い。known-limits に足した行も無い。
- request | Q2 | open | human | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 30daf8f8 で閉じてよいかを決めてください

- 完了承認の依頼を `request open` で開いた（記録の Q2、会話の Q831）。会話に出す形は tmp/q831-conversation.md。
- 監督の指示（12/12）: Q831（記録の Q2）は依頼者にまだ出さない。GitHub issue 199 のチケットが先に閉じると main が進み、取り込んで証拠・全体試験・完了の承認を取り直すため。199 が閉じたら main を取り込み、status に従って取り直し、新しい候補版で承認の依頼を出し直す（Q2 は update か出し直しを next に従って選ぶ。閉じた依頼を返事と見なす案内が出ても approval の行は書かない。GitHub issue 204）。
- request | Q2 | cancelled | 完了の承認を出す前に GitHub issue 199 が main に入ったので取り下げる。main を取り込み、取り直した候補版で出し直す（監督の指示、12/13）

## 12/13 main の取り込みと取り直し（PM）

- 完了承認の依頼 Q2（会話の Q831）を取り下げた（依頼者には出していない。aa325751）。
- GitHub issue 199 が入った main（2be78f7e）を worktree の枝に `git merge main` した。merge の commit は 8ad3ddb11593303a9ebd1e340d7947456fbd735b。ぶつかりは無かった。取り込んだ変更は `scripts/pdh.py` の `BaseComparison.check_merge`（`suite_entry` とは別の所）、`tests/gate/test_pdh_ticket.py`、`skills/pdh/SKILL.md`・`scripts/README.md`・`docs/known-limits.md` の各1〜数行と、配布のコピー `pdh/`。`product-brief.md` は変わっていないので、再合意は要らない。
- 取り直し: AC ごとの試験6件を取り込んだ版で collect し直してすべて PASS。直す前の比較は、取り込んだ main の 2be78f7e の scripts で回して新しい3件が同じように落ちた（before-fix-macos）。Docker の ubuntu 24.04 の4件も通った（linux-docker）。evidence.md の AC の3行を e35c203e に書き直した。
- 反例: next の案内（反例を探すのは原則1回）に従い読み手は起こさず、review-1 の選んだ場面（Linux で core を作業ツリーに書く環境）を取り込んだ版の tree で PM が試した。`suite-tree-changed:` で 1 で終わり、記録は0件（記録しない向き）で、前と同じ ok。
- 差分の読み手: next が review-2（530f434d）の ok をそのまま受け取った（取り込んだ変更はこのチケットの差分ではない）。
- 全体試験 suite-2 が 10cb72f8 で exit 0（`test-all: all checks passed`）。
- request | Q3 | open | human | pdh（GitHub issue 185）: 手で回した全体試験も next と同じシグナルの扱いで回すチケットを、候補版 1be36247 で閉じてよいかを決めてください（GitHub issue 199 を取り込んで取り直した版）
- 完了承認の依頼を出し直した（記録の Q3、会話の Q832。候補版 1be36247）。会話に出す形は tmp/q832-conversation.md。
- request | Q3 | closed | Q3=1（会話の Q832=1。12/13、依頼者の原文「1」。候補版 1be36247 で閉じてよい。監督が伝えた依頼者の答え）
- approval | 1be3624753f8738d3dbbec7658b3e2b6fc3acdba | Q3=1（会話の Q832=1。12/13、依頼者の原文「1」。候補版 1be36247 で閉じてよい。監督が伝えた依頼者の答え）
