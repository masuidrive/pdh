## 利用場面の試験計画

- [x] チケットの worktree で、候補版の `scripts/pdh-stop-hook.py` に、`tests/test_stop_hook.py` の `CheckoutScopeTest` の形の会話の記録（`./ticket.sh start A` のあと、Codex の exec の入力に JavaScript のコードの部分の `<<shift` と改行の7つの形を置き、その後ろで変数で `tools.exec_command` に渡す `status --ticket-dir tickets/X`、`tickets/X/progress.md` への書き込み、`tools.exec_command` を含まない入力の文字列の status）を当てる。照合: hook が X を調べて止める（理由に `pdh-status: ticket=X`）。同じ試験を初回合意の版（57e0126a）の hook に当てると X を調べずに通る。失敗の兆し: 候補版でも判定が None
  basis: チケットの試験 test-ticket-local.sh の5回目（746b35a1、終了値0）で、足した3つの試験（7つのコードの形と後ろの3つの文、反例の読み手と PM が見つけた正規表現の形）が候補版の hook で通り、初回合意の版 57e0126a の hook では 9・5・14 の subTest が落ちた
- [x] 同じ形で、テンプレートの中の here-document（`EOF` が単独の行）の本文に `--ticket-dir tickets/X` を書き、テンプレートの後ろで変数で渡す `status --ticket-dir tickets/X` を記録して hook に当てる。照合: 本文の名前では X を選ばず、後ろの status で X を調べて止める。失敗の兆し: 本文の名前で X を選ぶか、後ろの status を数えない
  basis: 同じ回で test_codex_exec_template_heredoc_resumes_after_standalone_delimiter が初回合意の版と候補版の両方で通った（本文の名前で X を選ばず、後ろの status で X を調べる）
- [x] チケットの worktree で `bash scripts/test-all.sh` を `next` から回す。照合: 終了値0、`tests/test_stop_hook.py` の既存の試験の関数がこのチケットで変わっていない（main との共通の祖先と ast で比べる）。失敗の兆し: 試験の失敗か、既存の試験の書き換え
  basis: suite-2 が 7d8e2225 で終了値0。チケットの試験の ast の比べで tests/test_stop_hook.py の既存の試験の関数85件が main との共通の祖先と同じ
