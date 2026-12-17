## 利用場面の試験計画

- [x] チケットの worktree で `scripts/report-prompt.txt` を読み、「DB の変更」の行の次の1行を見る。照合: その行に (1) 「API の非互換の変更」の欄を必ず設けること、(2) 欄の中身（変わる API（エンドポイント・関数・引数・返り値・エラー）、変更前と後、影響を受ける利用者、移行の手順と期間、戻し方と戻せなくなる点）、(3) 外部に公開している API の範囲（ネットワーク越しのエンドポイント、ライブラリの関数・クラス・型、コマンドの引数と出力、利用者が書く設定やデータのファイルの形式。製品の中だけの関数と内部の形式は含まない）、(4) 互換の無い変更の範囲（消す・名前を変える、必須の引数を足す、型・意味・形式・既定の動きを変える。省略できる引数や新しい入口を足すだけは含まない）、(5) 閉じてよいかとは別の質問番号で聞き返答を `progress.md` に記録すること、がある。ほかの6行は初回合意の版（7baad436）と同じ。失敗の兆し: (1)〜(5) のどれかが無い、ほかの行が変わる
  basis: チケットの試験 test-ticket-local.sh の1回目（終了値0）で、追加の行が5行目にあり (1)〜(5) の語句がそろい、ほかの6行が初回合意の版 7baad436 と1行ずつ同じと確かめた
- [x] チケットの worktree で、候補版の gate の写し（`tools/test-shared-gate.sh` と同じ並べ方）と初回合意の版の `scripts/` を入れた写しの両方で、`tests/gate/test_pdh_status.py` に足す試験（`prompts.report` の無い製品のチケットを `PDH-close-ticket` まで進め、`status` と `next` を打つ）を回す。照合: 候補版では、「「API の非互換の変更」の欄」を含む `needs:` の行が1行あり、その行に「外部に公開している API」「互換の無い変更」「移行の手順と期間」「戻し方と戻せなくなる点」「別の質問番号」「progress.md」があって通る。初回合意の版の `scripts/` では落ちる。失敗の兆し: 初回合意の版でも通る、候補版で落ちる
  basis: 同じ回で test_approval_default_prompt_asks_separately_about_breaking_api_changes が候補版の写しで通り、初回合意の版の report-prompt.txt を入れた写しで status と next の2つの subTest が落ちた
- [x] 同じ候補版の gate の写しで、`prompts.report` を書いた製品の承認の試験（test_approval_uses_only_the_configured_report_prompt など `-k approval` に当たる試験）と `tests/gate/test_pdh_status.py` の全体を回し、既存の試験の関数を main との共通の祖先と ast で比べる。照合: 全部通り、既存の関数が変わっていない。DB の変更の行が初回合意の版と同じ。失敗の兆し: 既存の試験の失敗か書き換え、`prompts.report` のある製品に新しい行が出る
  basis: 同じ回で候補版の写しの -k approval の54件と test_each_missing_record_comes_with_the_form_of_the_line_to_write が通り、既存の試験の関数426件が ast で main との共通の祖先 913d0010 と同じ
- [x] `git diff main...HEAD --stat` を打つ。照合: `tickets/` の外で変わるのは `scripts/report-prompt.txt` と `tests/gate/test_pdh_status.py` だけ。`INSTALL.md` は GitHub issue 251 の直しで `scripts/report-prompt.txt` へのリンクになっている（main の 7fbac3a5 から）ので変わらない。`skills/pdh/SKILL.md`・`product-brief.md`・`checks/`・`pdh/` も変わらない。失敗の兆し: ほかのファイルが差分に出る
  basis: git diff --name-only main...HEAD の tickets/ の外は scripts/report-prompt.txt と tests/gate/test_pdh_status.py の2件。INSTALL.md は main の 7fbac3a5 からリンクで差分なし
- [x] チケットの worktree で `bash scripts/test-all.sh` を `next` から回す。照合: 終了値0。失敗の兆し: 終了値0以外
  basis: next が起こした suite-1 が 2164573d で終了値0（test-all: all checks passed）。以後の commit は tickets/ の下だけ
