## 利用場面の試験計画

- [x] 使い捨ての製品の repo（候補版の配布元を install.py で導入し、導入を commit した main、bare の remote を upstream に持つ）で、main のまま製品のファイルを書き換え、git が無視しない新しいファイルを置き、PDH のコマンドを含まない transcript で Claude Code 形式と Codex CLI 形式の Stop の入力を `pdh/scripts/pdh-stop-hook.py` に渡す。出力が `{"decision": "block"}` で、理由に作業ツリーの場所・2つのパス・戻すか start したブランチへ移すこと・他人の変更は戻さず人に知らせること・文の決まりの1行があることを照合する。`tmp/` の下のファイル（git が無視）は理由に出ない。出力が空なら失敗（直す前の版は空だったことを再現済み）
  basis: ticket-local-scenarios の1（Claude Code と Codex の両方で decision=block、理由に場所・2つのパス・戻すか移す・他人の変更は戻さない・決まりの1行、tmp/ の下は出ない）と before-fix-repro（直す前の版は出力が空）
- [x] 同じ repo で、変わったものを `tickets/` の下・`product-brief.md`・`.pdh-config.json`・git が無視するファイルだけにしたときと、`.pdh-install.lock` を書き換えたまま `CLAUDE.md` などを変えたときは、出力が空であることを照合する。止めれば失敗
  basis: ticket-local-scenarios の2（両方の入力で出力が空）
- [x] 同じ repo で、main に製品のファイルを変える commit を足し（push しない）、作業ツリーをきれいにして Stop の入力を渡す。理由に短い SHA と件名、commit を消さず push せず人に知らせることがあることを照合する。`tickets/` だけの commit、`tickets/done/<名前>/ticket.md` を足した close の形の commit、`.pdh-install.lock` を変えた commit、remote の commit を取り込んだ merge commit だけのときは止めない。upstream を外して remote-tracking ref だけのときも同じに止める。remote の無い repo では commit で止めない
  basis: ticket-local-scenarios の3 と BaseBranchTest の test_constraint_upstream_or_remote_refs_bound_unpublished_commits（どちらも通った）
- [x] 同じ発言の続き（`stop_hook_active` が真）で4回目が通ること、agent の番と合わせて数えること、subagent・`PDH_WORKER`・動いている subagent・git が5秒を超えるとき（遅い git の偽物を PATH に置く）は止めないこと、人の返事を待つ返答でも止めることを `tests/test_stop_hook.py` に足した試験で照合する。止める変更が無いときは既存の試験がそのまま通ることも照合する
  basis: BaseBranchTest の3件と tests.test_stop_hook の既存の全件が通った。5秒は遅い git の偽物の代わりに、時計を進める試験（test_constraint_timeout_or_failed_git_lets_dirty_base_stop）で確かめた
- [x] チケットの worktree で動く会話で、元の checkout（main）に製品のファイルの変更があるときも止めることを照合する（worktree の一覧の先頭が元の checkout という仮定を、`git worktree list --porcelain` で測ってから頼る）
  basis: ticket-local-scenarios の5（worktree の一覧の先頭が元の checkout であることを git worktree list --porcelain で確かめてから、チケットの worktree からの入力で元の checkout の変更で止めた）
- [x] 使い捨ての製品に新しく導入したときと、直す前の版を入れた製品を更新したときに、`CLAUDE.md` と `AGENTS.md` に文の決まりの1行が1回だけ入り、2回目の `install.py --check` が「PDH already up to date」になることを照合する。リンク先が製品の外で1行が無いときは、導入が止まらずに note が出ることを照合する。止まれば失敗
  basis: ticket-local-scenarios の6 と InstallerTest の2件（tests.test_install_minimal・tests.test_entry_migration の全件が通った）
- [x] INSTALL.md の2つの節と `docs/known-limits.md` の行を AC と照らし、`bash scripts/test-all.sh`（文書のリンクの検査を含む）が通ることを照合する
  basis: docs-install-md と docs-known-limits で AC と照らし、tools/check-links.py が 661 ファイルで通った。bash scripts/test-all.sh の全体は PDH-check-readiness で next が回す
