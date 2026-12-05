# PDH 自身の制約

PDH のスクリプトと手順に残っている制約と、まだ確かめていないことの一覧です。PDH を直す前に読み、直したら該当する行を消します。行の形は、製品の known-limits と同じです。

`- 何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り: 試験名か「試験なし」`

## 受け入れた制約

- Stop hook は、止めた回数を一時ディレクトリに置く / sandbox の中などでそこに書けないと、hook は回数を数えられない。engine が `stop_hook_active` を渡すときは1回止めてから通し、渡さないときは止めずに通す / 書ける `TMPDIR` を渡して CLI を起こす / Codex CLI の既定の sandbox で hook が働かない報告が出たら、置き場をチケットの `tmp/` へ移す / `scripts/pdh-stop-hook.py` / 見張り: 試験なし
- Stop hook は、agent の番で3回止めても agent が続けなければ、4回目に通す / agent が人に聞かないまま返答を終えられる / 3回目の理由で `pdh.py request open` を求めている / 3回止めても進まなかった会話が報告されたら、上限と文面を見直す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_agent_turn_says_when_a_reply_may_end_and_how_to_end_it_otherwise`
- Stop hook が会話の触ったチケットとして数えるのは、PDH のコマンドが指定したもの、シェルのリダイレクトと `tee` の書き先、Claude Code の Write・Edit と Codex の apply_patch で書いたもの、`./ticket.sh close` で閉じたものだけ。`./ticket.sh new` での起票（名前の日時がコマンドに無い）や、スクリプトが書いたファイル（`python3 - "$T"` など）は数えない / ほかのチケットを触った会話は、こうしてだけ触ったチケットが `tickets/` を探して見つかるものなら、そのチケットが agent の番でも止められずに終わる。触ったチケットが1つも無い会話は、今までどおり止める / `pdh.py status --ticket-dir` でチケットを指定する / 止めるべき会話を hook が通した報告が出たら、数える書き方を足す / `scripts/pdh-stop-hook.py` / 見張り: `tests/test_stop_hook.py` の `test_ticket_whose_files_the_session_wrote_is_one_it_works_on`
- `pdh.py request open` で中身の薄い依頼を開けば、agent は人の番にして返答を終えられる / 人の判断が要らない所で作業が止まる / 無し。依頼の中身は検査していない / 中身の薄い依頼で止まった会話が報告されたら、依頼に要る項目を検査する / `scripts/pdh_request.py`、`scripts/pdh_status.py` / 見張り: 試験なし
- 初回合意の回答の欄と、`requests.md` の返事を書くのは agent / 記録は、人が実際に答えたことの証明にならない / `status` と `next` が `note:` でそう知らせる / 人が答えていないのに記録された例が報告されたら、返事を人の側から残す手段を検討する / `scripts/pdh.py`、`scripts/pdh_request.py` / 見張り: 試験なし
- 記録の行（`ac-check`、`ac-read` など）の欄の中に ` | ` を書く手段が無い / 欄の中にコマンドの例などで ` | ` を書くと、欄の数が合わず検査が止まる / 空白を詰めて `a|b` と書くか、言葉で書く。合意の前に `status` が見つけて直し方を返す / 言い換えでは書けない内容が出たら、行の解析に逃がし方を足す / `scripts/pdh.py` の行の解析 / 見張り: `tests/gate/test_pdh_status.py` の `test_record_line_with_the_separator_inside_a_field_is_sent_back_before_the_human_is_asked`
- 合意のあとに `pdh/` を更新すると、gate は `diff-review` の行から順に記録の取り直しを求める / 全体試験だけでなく、差分レビューと証拠も取り直しになる / チケットの途中で PDH を更新しない / 更新のたびに取り直しが重いという報告が出たら、PDH のファイルだけが変わった場合の扱いを決める / `scripts/pdh.py` / 見張り: `tests/gate/test_pdh_status.py` の `test_pdh_updated_under_a_ticket_agreed_before_the_answer_field_sends_it_back_to_the_review`
- チケットの途中で `.pdh-config.json` を変えて commit すると、gate は `diff-review` の行から順に記録の取り直しを求める（ステップの判定と読み手の差分では数えない） / worker の engine を変えただけで、差分レビュー・証拠・全体試験が取り直しになる / `.pdh-config.json` は初回合意の前に commit する。途中で要るときは、差分レビューの前に変える / 途中の変更で取り直しが重いという報告が出たら、gate でも数えない扱いを決める / `scripts/pdh.py` / 見張り: `tests/gate/test_pdh_status.py` の `test_pdh_updated_after_the_agreement_is_not_a_change_of_the_product`
- `approval` の行を調べるのは `status` だけで、close の gate（`ready`）は調べない / agent が承認の記録なしに `./ticket.sh close` を実行しても gate は通る / 無し。`status` と Stop hook が、承認の前は人の番を返す / 承認なしに閉じたチケットが報告されたら、`ready` に検査を足す / `scripts/pdh.py` / 見張り: 試験なし
- 人間以外に宛てた開いている依頼（`--to browser-agent` など）の `<request>` を返答に書けば、agent の番でも Stop hook は通す / 返事を運ぶ相手がいないと、作業が止まったままになる / 無し。人間以外の宛先は、返事を待つあいだ止まってよい相手にだけ使う / この形で止まった会話が報告されたら、worker 待ちと同じ時間の上限を入れる / `scripts/pdh-stop-hook.py` / 見張り: `tests/gate/test_pdh_status.py` の `test_stop_hook_goes_by_the_recorded_request`
- Stop hook は `pdh.py status` を 20 秒で打ち切り、打ち切ったときは何も出さずに通す。終盤のステップでは `status` が gate の検査を回す（完了済みチケット全部を見る `closed-with-acceptance.sh` は `status` からは回さない） / 検査が遅い製品では、hook が止めないことに利用者が気づけない / 無し / 終盤で hook が止めなかった報告が出たら、打ち切ったことを見える形で残す / `scripts/pdh-stop-hook.py`、`scripts/pdh_status.py` / 見張り: `tests/test_stop_hook.py` の `test_slow_status_lets_the_agent_stop`
- 会話の途中で足された依頼を追う仕組みが無い / agent が `checklist.md` に行を足さなければ、依頼が close まで残らない / `SKILL.md` が、足された依頼を `checklist.md` に1依頼1行で書くよう求めている / 足した依頼が漏れた会話が1件報告されたら、依頼を記録するコマンドを足す / `skills/pdh/SKILL.md` / 見張り: 試験なし
- `<report>` の番号と、まだ会話に出ていない報告は、チケットの `tmp/` に置く / 新しい clone や別のマシンの会話には引き継がれず、報告の確認が働かない / 無し / 会話が切れる環境で報告の漏れが問題になったら、置き場を記録へ移す / `scripts/pdh_next.py`、`scripts/pdh-stop-hook.py` / 見張り: 試験なし
- GitHub の coding-bot の run では、Stop hook を働かせない（`PDH_STOP_HOOK=off`） / bot の run では、`<report>` と人への依頼は、文と `next` の出力だけが頼りになる / bot は Issue のコメントで人に聞いて止まる（`github-bot/_pdh.md`） / bot の run で報告や依頼の漏れが報告されたら、bot 向けの確認を足す / `github-bot/.github/coding-bot/run-action.sh` / 見張り: `tools/check-github-bot.sh`
- Codex CLI は、信頼した project の、信頼した hook だけを実行する。インストーラーは project と PDH の Stop hook を Codex の設定で信頼するが、利用者が `untrusted` にした project は書き換えない / `untrusted` にした project、インストーラーが `codex` を見つけられなかった環境、インストーラーを通さずに hook の項目が変わったあとでは、Codex は Stop hook を何も表示せずに飛ばす / インストーラーが、信頼できなかった理由を1行表示する。直してからインストーラーをもう一度実行するか、Codex の `/hooks` で信頼する（`INSTALL.md`） / Codex の側の扱いが変わったら書き直す / `install.py`、`INSTALL.md` の Stop hook の節 / 見張り: `tests/test_install_minimal.py` の `test_installer_keeps_a_project_the_user_marked_untrusted_in_codex`
- Codex CLI を PM にすると、既定の sandbox では worker が動かない。通信を許しても、sandbox の中の worker は worktree で commit できない / 実装の worker が commit せずに終わる / 通信を許し、読み手を Claude に割り当てる（`scripts/README.md`「人のいない環境で動かす」）。commit は PM が行う。`worker wait` が未 commit の変更を知らせる / worker が自分で commit できる設定が分かったら書き直す / `scripts/pdh_worker.py`、`scripts/README.md` / 見張り: `tests/gate/test_pdh_status.py` の `test_implementer_that_left_its_work_uncommitted_is_pointed_out`
- 読み手と実装の worker を待つ時間が、所要の大半を占める。読み手は製品を動かして確かめ、実行するコマンドの時間に上限が無い / 同じ製品・同じ題材（サブコマンド1つの追加）・同じ依頼文で、この手順より前の版は 724 秒、この版（読み手の既定の effort が `xhigh` のとき）は 3,491 秒（各1回。前の版は人の合意を取らずに実装した。差し戻しはどちらも3周）。この版の所要の 73% が worker の終了待ち。実走の記録 45 件の読み手（`xhigh`）は、所要の合計 8,246 秒の 84% がモデルの時間で、1件あたり平均 0.83 ドル、コマンドの実行は平均 10 回。1件は、10 億回の繰り返しを実際に走らせて 1,117 秒かかった / 製品の `.pdh-config.json` で、読み手の effort と model を変える。読み手の既定の effort は `high` に下げてある / `high` に下げたあとも遅いという報告が出たら、読み手を並行で起こす、修正の差分を同じ読み手に続けて読ませる、読み手のコマンドに時間の上限を入れる、を検討する / `scripts/pdh_worker.py` の `ROLES`、`scripts/pdh_next.py` / 見張り: `tests/gate/test_pdh_worker.py` の `test_implementation_runs_on_the_engine_the_pm_does_not_use`
- 差分レビューなど読み手の結果を記録の行に書き写すのは PM / 書き写しの誤りや読み替えをスクリプトは見つけない / 無し / 誤った例が1件報告されたら、読み手の出力からスクリプトが記録する形にする / `scripts/pdh_status.py`、`scripts/pdh_next.py` / 見張り: 試験なし
- 読み手の既定の engine は PM と同じ / 別の会社のモデルが読む確認は既定では無い / `.pdh-config.json` で変える / 別の engine でしか見つからない不具合が報告されたら既定を変える / `scripts/pdh_worker.py` の `ROLES` / 見張り: 試験なし
- 読み手は、対象の commit で作った専用の checkout で動く。読み手のコマンドには専用の `CODEX_HOME` を渡すが、`~/.claude` などへの直接の書き込みは止めない / Git の無視対象（依存物、生成物、`.env` など）はその checkout に無く、それが要る試験を読み手は入れ直さないと回せない。利用者の設定への書き込みは、終わったあとに `wait` が知らせるだけ / 無し / 依存物が無くて確かめられなかった読み手か、設定に書いた読み手が報告されたら、用意の手段か止め方を足す / `scripts/pdh_worker.py` / 見張り: `tests/gate/test_pdh_worker.py` の `test_reader_that_writes_into_its_checkout_or_the_users_settings_is_told`
- `migration.py` に、stage 版から移す処理が残っている / 入口の処理が長いまま / 無し / stage 版の導入先が無くなったら削る / `migration.py` / 見張り: `tests/test_entry_migration.py`
- 4欄の古い形式の `re-agreement` は、行を書いた commit の gate で見分ける（git blame）。`pdh.py relabel` で書き換えた行は、書き換えた commit を指すので古い形式と見なされない / 古い形式の再合意を持つ作業中のチケットは、relabel のあと ready で止まる / 再合意を今の形式で記録し直す / 該当するチケットが報告されたら、見分け方を行の内容に移す / `scripts/pdh.py` の `revised_agreement` / 見張り: `tests/gate/test_pdh.py` の `test_relabelled_legacy_reagreement_is_no_longer_told_from_the_obsolete_format`
- bot の gate（`github-bot/pdh-hooks.sh`）は、run を始めたときの版の `progress.md` を `- first-agreement | ` で探す / run の途中で PDH を更新すると、始めたときの古い印 `初回合意` を見落とす。始めたときに `scope.md` に完了条件が無かった場合だけ、合意をこの run で記録したと誤って止める / run の途中で PDH を更新しない / 誤って止まった例が報告されたら、始めたときの版も relabel の表で読む / `github-bot/pdh-hooks.sh` の `gate_check` / 見張り: 試験なし
- `pdh-update` は、製品の `ticket.sh` を配布元の写し（`integration/ticket.sh`）で置き換える。製品が `ticket.sh selfupdate` で入れた新しい版も、commit 済みなら写しの版に戻る / 上流で直った不具合や足された機能は、配布元が写しを取り替えるまで製品に届かない / 新しい版が要る製品は、`PDH_TICKET_SH` にその `ticket.sh` を渡してインストーラーを実行する。配布元は `tools/update-ticket-sh.sh` で写しを取り替え、全体試験を通す / 写しの版に戻って困った製品が報告されたら、置き換える前に知らせる形を検討する / `install.py` の `shipped_ticket` / 見張り: `tests/test_install_minimal.py` の `test_ticket_script_is_the_copy_the_release_ships`

## 確かめていないこと

- 実際の CLI にチケットを通したのは macOS だけ。Linux では `tools/test-all.sh` が通ることだけを確かめた。
- GitHub の coding-bot の run で、`status`・`next`・`request` を使う流れを通していない。
- Codex CLI で、sandbox の外へ出る許可が自動で通らない環境。その環境では PM が commit できない見込み。
- Codex の subagent の中で Stop hook が走るかどうか。
- 読み手の既定の effort を `xhigh` から `high` に下げたあとの、所要と指摘の質。上の数字は、どれも `xhigh` のときのもの。
- Codex が利用者へ文を送る別の道具で出した `<report>` を、hook が数えること。試験では固定したが、実際の会話では起きていない。
- 実際の混雑での worker の再開。偽の CLI でだけ確かめた。
- 作業の最中に別の頼みごとを挟んだときに、漏れないか。人の番に挟んだ1回は漏れなかった。
- `skills/pdh/SKILL.md` の token 数。Claude Code が compaction の後に付け直すのは、1つのスキルにつき先頭の 5,000 token まで。
