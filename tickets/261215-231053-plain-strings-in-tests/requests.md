## Q1 open | human | 2026-12-15T23:17:56Z#human-agreement | Q1. PDH（配布元。チケット 261215-231053-plain-strings-in-tests「試験の2か所の文字列をふつうのリテラルに戻す」）: 完了条件（AC）5件に合意してください
    Q1. PDH（配布元。チケット 261215-231053-plain-strings-in-tests「試験の2か所の文字列をふつうのリテラルに戻す」）: 完了条件（AC）5件に合意してください
    
    ## 背景と理由
    
    前のチケット 261215-054537-drop-github-bot（GitHub issue 216）は、閉じる版で `git grep`（`tests` を除いていない）が出す行を限る AC 6・7 を満たすため、試験の2か所で文字列をわざと分けて書きました（`"PDH_STOP_" + "HOOK"`、`"-".join(("pr", "merge"))`）。このままだと、試験を読む人が `git grep PDH_STOP_HOOK` や `git grep pr-merge` でその試験を見つけられません。
    
    確かめたこと:
    - 今の repo の検査（`checks/` 5本、`tools/checks/` 3本、`tools/test-all.sh` が回すもの）に、`tests` の中のこの2語を禁じるものはありません。2語を禁じていたのは閉じたチケットの AC だけです。
    - 直す前の main d939965c で、`scripts/pdh-stop-hook.py` と `scripts/pdh_status.py` だけを issue 216 の前（main 66c5d88e）に戻すと、Stop hook の試験は3つの場面で、承認の試験は「完全な commit SHA であること（今の値: pr-merge）」が出ないことで落ちます。会話を引き継がない AC の読み手も、書き換えを当てた写しで同じ所で落ちることを確かめました。
    
    ## 依頼者の言葉（出典: 監督が依頼者に提案し、依頼者が了承した依頼）
    
    - 2か所を、ふつうの文字列リテラル（`"PDH_STOP_HOOK"`、`"pr-merge"`）で書く。試験の振る舞いは変えない。
    - 今の repo の検査がこの2語を tests で禁じていないことを確かめてから進める。
    - 製品の範囲を広げない。ほかの改善も、ついでの直しも入れない。見つけたバグは報告に書く。
    
    ## AC（全文）
    
    1. 閉じる版の `tests/test_stop_hook.py` の `test_constraint_removed_stop_hook_switch_is_ignored` は、退いた設定を、今と同じ変数に `retired_setting = {"PDH_STOP_HOOK": "off"}`（キーをふつうの文字列リテラル `"PDH_STOP_HOOK"` で書いた辞書）と書いて渡す。ファイルに `"PDH_STOP_" + "HOOK"` の連結が無く、分けて書く理由を書いたその直前のコメント（«Keep the retired setting as an input without matching the source inventory.»）も無い
    2. 閉じる版の `tests/gate/test_pdh_status.py` の `test_approval_line_without_a_revision_does_not_lead_to_close` は、古い承認の値を `obsolete_value = "pr-merge"` で書く。ファイルに `"-".join(("pr", "merge"))` が無い
    3. 2つの試験の振る舞いは変わらない。閉じる版の2つの試験は、閉じる版の `scripts/` で通る（承認の試験は `tools/test-shared-gate.sh` と同じ、`scripts/` を `pdh/scripts/` に置いた配置で回す）。`scripts/pdh-stop-hook.py` と `scripts/pdh_status.py` を main 66c5d88e（GitHub issue 216 の前）のものに差し替えた写しでは、直す前の版（main d939965c）の試験と同じ所で失敗する。Stop hook の試験は3つの場面（`waiting='human'`・`'agent'`・`'worker'`）で失敗し、承認の試験は `完全な commit SHA であること（今の値: pr-merge）` が出力に無いことで失敗する。これをチケットの試験で、`claude` と `codex` を PATH から外し `OPENAI_API_KEY` を外して確かめる
    4. 初回合意の版から閉じる版までの差分で、`tickets/` の下を除いて変わるファイルは `tests/test_stop_hook.py` と `tests/gate/test_pdh_status.py` の2つだけで、変わる行は AC 1・2 に書いた行だけ。`pdh/`（写し）、`scripts/`、`docs/`、`INSTALL.md` は変わらない
    5. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## PM が解釈して足したこと
    
    - AC 3（振る舞いが変わらないことの確かめ方）: 「振る舞いは変えない」を、直す前の scripts を当てると同じ所で落ちる、という観察できる形にしました。
    - AC 1 のコメントを消す: 分けて書く理由のコメントは、分けなくなると事実と食い違うためです。
    - AC の読み手の指摘で、AC 1（変数 `retired_setting` に入れたまま）と AC 3（承認の試験を回す配置）の読み方を1つにしました。範囲は変えていません。
    
    ## 今回やらないこと
    
    - `pdh/`（この repo に入れた写し）の同じ2行は直しません。写しの入れ替えは、前のチケットと同じく別の commit で行います。
    - 閉じたチケットの AC 6・7 の `git grep` は、このチケットのあと試験の行も出します。閉じたチケットの記録は直しません。
    - 起票も known-limits への記入もありません（読み手が挙げた場面は今の版で正しく動き、バグでも制約でもないため）。
    - 確かめられなかった前提はありません。
    
    ## 返し方
    
    - Q1=1（推奨）: この AC 5件で進める。依頼の言葉どおりに2行を戻し、振る舞いが同じことを直す前の scripts で確かめるので、試験が見張る中身を変えずに読みやすさだけを戻せます。
    - Q1=2: AC を直す（直す所を書いてください）。AC を書き直して、もう一度合意をお願いします。
    
    返事を受けたら `./ticket.sh start` で作業を始め、実装・確かめ・読み手・全体試験を通してから、完了の承認をお願いします。

## Q1 closed | human | 2026-12-15T23:18:41Z@12e76400ed309b27403b9c7b81254af872ca08d0 | Q1. PDH（配布元。チケット 261215-231053-plain-strings-in-tests「試験の2か所の文字列をふつうのリテラルに戻す」）: 完了条件（AC）5件に合意してください
    Q1=1（会話の Q970。この AC 5件で進める）。これは監督の Claude が依頼者に代わって選んだもので、依頼者の答えではない。理由: AC は依頼者が了承した中身（2行をふつうのリテラルに戻す、振る舞いは変えない）とそのまま一致し、範囲も広がっていないので、規則から答えが1つに決まる（監督が伝えた）

