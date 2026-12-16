## 利用場面の試験計画
- [x] チケットの worktree で、候補版の2つの試験ファイルを読み、`retired_setting = {"PDH_STOP_HOOK": "off"}` と `obsolete_value = "pr-merge"` があり、`"PDH_STOP_" + "HOOK"`・`"-".join(("pr", "merge"))`・«Keep the retired setting as an input without matching the source inventory.» が無いことを grep で照合する。どれかが残っていれば失敗（AC 1・2）
  basis: 7816a574 で `git grep` が2行を見つけ、分けた書き方とコメントは `git grep -F` で0件（evidence の AC 1・2）
- [x] チケットの試験 `tests/test-ticket-local.sh` で、候補版を `git archive` した写しと、その写しの `scripts/pdh-stop-hook.py`・`scripts/pdh_status.py` を 66c5d88e のものに差し替えた写しの2つを作り、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外して、`test_constraint_removed_stop_hook_switch_is_ignored`（unittest で直接）と `test_approval_line_without_a_revision_does_not_lead_to_close`（`tools/test-shared-gate.sh` と同じ配置で1件）を回す。差し替えない写しで2件とも OK、差し替えた写しで Stop hook が `waiting='human'`・`'agent'`・`'worker'` の3つの subTest で FAIL、承認が «完全な commit SHA であること（今の値: pr-merge）» not found で FAIL なら合格。同じことを直す前の main d939965c の写しでも回し、FAIL の subTest と理由の行が同じであることを照合する。OK にならない、または FAIL する所が違えば失敗（AC 3）
  basis: 7816a574 で `./pdh/scripts/test-ticket-local.sh` が終了値0の `ok:`。HEAD と d939965c で OK、66c5d88e の scripts で同じ FAIL と AssertionError の行（evidence の AC 3）
- [x] 候補版で `git diff --stat <初回合意の版>..HEAD -- . ':!tickets'` を取り、変わるファイルが2つの試験ファイルだけで、`git diff` の `-`/`+` の行が AC 1・2 の行（と消したコメントの行）だけであることを照合する。`pdh/`・`scripts/`・`docs/`・`INSTALL.md` が出れば失敗（AC 4）
  basis: `git diff 12e76400..7816a574` は tickets/ の外で2ファイル、該当の3行消し2行足しだけ。pdh・scripts・docs・INSTALL.md は0件（evidence の AC 4）
- [x] `next` が起こす全体試験 `bash scripts/test-all.sh` が候補版で終了値0になり、`suite-pass` が候補版を指すことを照合する。0以外なら失敗（AC 5）
  basis: 7816a574 で `bash tools/test-all.sh` が `test-all: all checks passed` で終了値0（195秒）。`suite-pass` は next が全体試験の番で取る（evidence の AC 5）
