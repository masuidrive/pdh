## 利用場面の試験計画

- [x] 候補版の `tests/test_stop_hook.py` で、偽の status が agent の番・worker の終了待ち・人の番（`asked: none`）・チケットを決められない（終了コード 13）を返し、入力の `background_tasks` に `type` が `subagent`・`status` が `running` の項目があるとき、hook が何も出力しないことを確かめる。返答に記録に無い `<request>` があるときも同じ。照合する別の事実: 止める前の一時ディレクトリの記録（止めた回数を2回まで進めたもの、worker の終了待ちの時刻）の中身と mtime が、通したあとも同じで、続けて subagent の無い入力を渡すと 3/3 回目で止まる。失敗の兆し: block が出る、記録が消えるか書き換わる、続きが 1/3 回目から始まる
  basis: test_running_background_subagent_allows_stop_on_any_turn と test_running_background_subagent_leaves_stop_records_untouched が通った（coverage-results.json）。記録の中身と mtime_ns は通したあとも同じで、続く終了は 3/3 回目。直す前の hook ではこの2つが block で落ちた
- [x] 同じ試験で、`background_tasks` が無い・空の配列・`shell` の項目だけ・`status` が `completed` の subagent だけ・文字列のとき、agent の番なら 1/3 回目で止め、worker の終了待ちと人の番でも直す前と同じ理由で止めることを確かめる。照合する別の事実: 直す前の版（main ac99058 の hook）に同じ入力を渡した結果と同じ。失敗の兆し: どれかで何も出力しない
  basis: test_constraint_background_tasks_without_running_subagent_keep_stop_decisions が7形×3つの番で通った。実装の worker が21通りの入力で止める理由の全文が直す前の hook と一致することを確かめた
- [x] 利用者の入口: 候補版の commit を使い捨ての場所に clone し、`./ticket.sh new` で起票して scope.md に AC を1行書いて commit した製品（status が agent の番を返す）で、Stop hook を入力と答えを書き出す包みに替え、Claude Code の `claude -p` の PM に status を1回実行させ、Agent で60秒かかる subagent を起こさせて返答を終えさせ、止められても『担当が作業中』とだけ返させる。照合する別の事実: 書き出した入力の `background_tasks` に running の subagent があるあいだの終了で hook の答えが空、知らせのあと（`background_tasks` が空）の終了で 1/3・2/3・3/3 回目で止め4回目に通す。直す前の版（main ac99058）で同じ手順を回すと前半も3回止める。失敗の兆し: subagent が動いているあいだに block が出る、後半が止まらない
  basis: tests/real-claude-background-agent.sh を 14dd7f0 と ac99058 で回した。14dd7f0 は subagent が動いているあいだの終了1回を止めず、終わったあと 1/3〜3/3 で止めて4回目に通した。ac99058 は前半も 1/3〜3/3 で止めた（evidence.md の2行目）
- [x] `INSTALL.md` の «Stop hook» の節の「次のどれかなら何もしない」に、動いている subagent の場合と、終わると Claude Code が知らせで agent を続けさせることが書かれ、`docs/known-limits.md` に subagent でない background の作業と Codex CLI の subagent を待つあいだの行が1つ足され、`python3 tools/check-links.py` が通ることを確かめる。失敗の兆し: 文がコードの判断（type・status の値）と食い違う
  basis: INSTALL.md に1項目、docs/known-limits.md に1行が足され、decide の冒頭の判断と同じ。check-links は通った
- [x] 未確認の仮定: Claude Code が Stop の入力に `background_tasks` を `type`・`status` の欄つきで渡す（ac-check で 2.1.340 の `claude -p` で測った）。利用者の入口の試験で使う Claude Code の版と、書き出した入力に同じ形が来ることを、実装の前に1回測る
  basis: Claude Code 2.1.340 の claude -p で、書き出した入力に type=subagent・status=running の項目が来ることを、ac-check と利用者の入口の試験の2回で測った
