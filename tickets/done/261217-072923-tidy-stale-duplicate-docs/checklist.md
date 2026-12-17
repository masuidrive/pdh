## 利用場面の試験計画

- [x] チケットの worktree で、候補版の文書・scripts を対象に、チケットの試験 `tests/test-ticket-local.sh`（AC ごとに、消える文・残る文・案の文・リンクを grep と Python で照合し、AC の番号ごとに ok/NG を1行出す）を回す。同じ照合を初回合意の版 0c9e2f84 の木に当てる。照合: 候補版では候補 1〜7 と L1〜L24（L17 を除く）が全部 ok、初回合意の版では消える文が残り案の文が無いので NG。失敗の兆し: 候補版で NG の行がある、または初回合意の版でも ok になる行がある（照合が何も見ていない）
  basis: 候補版 66a9c6dd の木で test-ticket-local.sh が C1〜C33 ok・終了値0、初回合意の版 0c9e2f84 の木で C1〜C31 NG・終了値1（coverage の ticket-test）
- [x] 同じ試験で、案の文が書く日付と commit を `git log -S` で照らす（d8b67296・0be9a056・d353fff2・3b99fdd3・10bacfd6・9d3f1d9b・c5bf6bb1・09355335 が、それぞれの印・決まり・文を入れた commit で、その日付）。照合: `git log -S <印> --reverse` の最初の commit と日付が案の文と同じ。失敗の兆し: 違う commit か日付
  basis: 8つの commit と日付が git log -S の結果と合った（coverage の commit-dates）
- [x] L17: main に入った 261217-064658-reworded-open-commit-stays-stale が `scripts/README.md` 166 行の段落を書き換えたので、候補版のその段落に「従来」が無いことと、開いた commit が見つからない場合の判定を書く文があることを照合する。照合: 段落に「従来」が無い。失敗の兆し: 「従来」が残る
  basis: 候補版の scripts/README.md 166 行の段落に「従来」が無い（coverage の l17-paragraph、試験の C24 ok）
- [x] 候補 3・5・6・7 のリンク: 候補版で `python3 tools/check-links.py` を回し、`USAGE.md` から `INSTALL.md#既知の移行手順`・`INSTALL.md#stop-hook`、`INSTALL.md` から `scripts/report-prompt.txt`、SKILL から `scripts/README.md#worker-を起こす` へのリンクがあることを grep で照らす。照合: 終了値0とリンクの行。失敗の兆し: 切れたリンクか、リンクが無い
  basis: check-links.py が 731 ファイルで終了値0。USAGE.md 33・39 行、INSTALL.md 83 行、SKILL.md 142 行にリンクの行がある（試験の C3・C5〜C7 ok）
- [x] SKILL.md の文字数: 候補版の `skills/pdh/SKILL.md` を `len(text)` で数え、`tests/gate/test_pdh_status.py` の上限の数が 8,642 のままであることを照らす。照合: 8,642 以下で、上限の数が変わっていない。失敗の兆し: 超える、上限の数が変わる
  basis: SKILL.md は 8,565 文字（前は 8,642）、上限の行は assertLessEqual(len(skill), 8642) のまま（試験の C32 ok）
- [x] 変わるファイルの範囲: 候補版で `git diff main...HEAD --name-only` から `tickets/` を除いた一覧が、AC が挙げたファイルと `tests/gate/test_pdh_status.py`・消した `tests/test_report_prompt.py` に収まり、`product-brief.md`・`PRINCIPLES.md`・`AGENTS.md`・`pdh/` を含まないことを照らす。失敗の兆し: ほかのファイルが入る
  basis: git diff main...HEAD の tickets/ の外は AC が挙げた 10 ファイルと消した tests/test_report_prompt.py だけ（試験の C33 ok）
- [-] 全体試験: チケットの worktree で `next` が起こす `bash scripts/test-all.sh`。照合: 終了値0。特に `tests/gate/test_pdh_status.py` の L6・L20・候補 1 の照合を直した試験と、SKILL.md の長さの試験が通る。失敗の兆し: gate の試験の失敗
  basis: 全体試験は PDH-check-readiness で next が起こし、suite-pass の記録を ready が照合する。このチェックリストの観察では扱わない
