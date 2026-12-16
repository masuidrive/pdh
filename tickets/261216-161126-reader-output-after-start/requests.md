## Q1 open | human | 2026-12-16T16:18:38Z#human-agreement | 件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても、start のあと PDH が読み手の出力を読めるようにする AC（下の10条件）で進めてよいか決めてください（会話の Q1220）
    件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても、start のあと PDH が読み手の出力を読めるようにする AC（下の10条件）で進めてよいか決めてください（会話の Q1220）
    
    ## 背景と理由
    
    - issue 241 は「start の前に AC の読み手（`ac-read`）が走っているうちに `./ticket.sh start` を打つと、PDH が読み手の出力を見つけられなくなる見込み（試していない）」と書いていた。
    - 12/16 に、今の main（a59fc6b2）で再現した。使い捨ての製品の repo と偽の claude を使った（本物の CLI は使っていない）。
      - 読み手の出力は、元の checkout の `tickets/<名前>/tmp/workers/ac-read-1/` に書かれる。そこは Git が無視するので、worktree には無い。
      - start のあと、worktree で打った `worker wait ac-read-1` も、元の checkout で打った `worker wait ac-read-1 --ticket-dir …` も、`出力ディレクトリが無い` で止まった。
      - `status` は「状態を確かめられない」と言い、`next` は同じ仕事の読み手 ac-read-2 を起こし直した。読み手の checkout も `git worktree list` に残った。
    - 対照: 読み手の終わりを start の前に受け取った場合も、start のあとの `status` と `next` が示す `result.md` のパスは worktree に無い。
    - 試しに、出力のディレクトリが今の checkout に無ければ同じ repo のほかの checkout の同じ相対パスを探すように変えた写しで回した。1か所の変更で、下の AC 1〜5 の場面がそろった。
    - 合意が無いと実装に入れないので、ここで聞く。
    
    ## 依頼者の言葉（出典つき）
    
    - 「バグチケは全部進めて」（監督が渡した依頼者の言葉）。
    - issue 241 の本文（監督が書いたもので、依頼者の言葉ではない）: 「本来は、worker が動いているうちの start を止めるか、start のあとも worker の出力を読めるはず。」
    
    ## PM が解釈して足したこと・決まりで選んだこと
    
    - start を止める側では直さない。上流の `ticket.sh` は改変しない（AGENTS.md）。ticket.sh には start の前に呼ぶ設定が無く、`post_start_command` は worktree を作ったあとに動き、失敗しても start を止めない。そのため「start のあとも読める」側で直す。
    - start の前に受け取った読み手の `result.md` のパス（AC 3）も入れる。issue の場面でも、PM は受け取ったあとに `result.md` を読んで `ac-read` の行を書く。原因も同じ所にある。
    - `workers.json` には手元の絶対パスを書かない（AC 4）。閉じると製品の repo に入るため。
    - AC の読み手の指摘で AC 2・3 を書き直し、AC 7（sandbox の known-limits）を足した。書き直した AC は読み手に読み直させていない（合意の前の読み手は1回の決まり）。
    - 読み手が挙げた場面のうち、次のものは AC に入れない（`progress.md` の `ac-read` の行の処置の欄）。
      - `next --alternatives` の読み手と、DONE 以外で終わった読み手のパス: 出力の場所を同じ所で解決するので、同じ直しで読める。
      - 別の clone で続ける bot: 出力がどこにも無いので、AC 5 の今の振る舞いと known-limits の既存の行（GitHub #128）のまま。
      - 閉じたあと元の checkout に残る `tmp/workers/`: Git の無視対象で、今も同じに残る。正しく動く場面なので、起票も known-limits への記入もしない。
    - 起票したものは無い。
    
    ## 今回やらないこと
    
    - `./ticket.sh` の start を止める仕組み（上の理由）。
    - worktree の外へ書けない sandbox の中で、start のあとに受け取る道を作ること（AC 7 で known-limits に書く）。
    
    ## 確かめられなかった前提
    
    - worktree の外へ書けない sandbox の中での動き（この環境で同じ sandbox を作れない）。コードの読みでは、Claude の読み手の `result.md` を書けずに止まり、読み手の checkout を消せずに note が出る見込み。
    - AC 5 の既存の試験が変えずに通ることは、実装のあとに確かめる。
    
    ## 合意のあとに docs/known-limits.md に足す行（AC 7。受け入れるかもこの返事で決まる）
    
    > - worktree の外へ書けない sandbox の中で PM が動くと、start の前に起こした読み手を start のあとにチケットの worktree で受け取るとき、`worker wait` は元の checkout の出力のディレクトリに書けない（GitHub issue 241） / Claude の読み手の `result.md` を書けずに止まり、読み手の checkout を消せずに note が出る見込み（試していない） / 読み手の終わりを start の前に受け取る / この形で止まった報告が出たら、書く場所を見直す / `scripts/pdh_worker.py` の `wait`・`retire_tree` / 見張り: 試験なし
    
    ## AC（tickets/261216-161126-reader-output-after-start/scope.md の全文）
    
    1. start の前のチケットで `pdh.py next --ticket-dir tickets/<名前>` が起こした AC の読み手（`ac-read`）が走っているうちに、元の checkout（ベースのブランチ）で `./ticket.sh start <名前>` を打って worktree が作られたとき、start の出力にある `pdh.py status`（`post_start_command`）は1行目に `waiting=worker` と `next=python3 pdh/scripts/pdh.py worker wait <読み手の名前>` を返し、`は出力のディレクトリが無く` の note を出さない
    2. 上のあと読み手が終わったとき、チケットの worktree で打った `pdh.py worker wait <読み手の名前>` と、元の checkout で打った `pdh.py worker wait <読み手の名前> --ticket-dir tickets/<名前>`（start の前に `next` が示したコマンド）のどちらを最初に打っても、1行目に `DONE name=<読み手の名前>` を返し、worktree の `workers.json` のその読み手に終わり（`exit_code` と `ended_at` と DONE の `state`）を書く。そのあともう一方を打っても1行目に `DONE name=<読み手の名前>` を返す。そのあと worktree で打った `pdh.py next` は同じ仕事の読み手を起こさず（1行目に `did=started-worker` が無い）、`ac-read` の行を書く番（`next=write-record`）を返す。`git worktree list` にその読み手の checkout（`tmp/workers/<読み手の名前>/.tree`）は残らない
    3. 読み手の終わりを start の前に受け取った場合と、上の場合のどちらでも、チケットの worktree で打った `pdh.py status`・`pdh.py next`・`pdh.py worker wait` が示す読み手の結果のファイル（`result.md`）のパスは、打った worktree からそのまま開ける（直す前の版では、start の前に受け取った場合の `status` と `next` は worktree に無い相対パスを示し、`worker wait` はどちらの場合も `出力ディレクトリが無い` で止まる）
    4. `workers.json` に書く `dir` と `tree` は、直す前の版と同じく checkout からの相対パスのままにする（チケットを閉じると製品の repo に入るので、手元の絶対パスを書かない）
    5. worker の出力のディレクトリがこの repo のどの checkout にも無いときは、直す前の版と同じく、`status` は `worker <名前> は出力のディレクトリが無く、状態を確かめられない` の note を、`worker wait` は `出力ディレクトリが無い` を返す。`tests/gate/test_pdh_status.py` の `test_missing_worker_output_starts_new_conversations` は変えずに通る
    6. 1つ目から3つ目の AC の場面を確かめる試験を `tests/gate/` に足す。直す前の版（main の a59fc6b2）の `scripts/` では、その試験が落ちる
    7. worktree の外へ書けない sandbox の中で PM が動くとき、start のあとに worktree で打った `worker wait` が元の checkout の出力のディレクトリに書けない（`result.md` を書く、読み手の checkout を消す）ことを、`docs/known-limits.md` に1行で書く。回避は、読み手の終わりを start の前に受け取ること
    8. `scripts/README.md` の「記録と出力の場所」の節に、start の前に起こした worker の出力は start のあとも元の checkout に残り、start のあとの PDH はそこを読むことを書く
    9. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは、`scripts/pdh_worker.py`・`scripts/pdh_status.py`・`scripts/pdh_next.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/` の下の試験のファイルの中に収まる。`product-brief.md`・`PRINCIPLES.md`・`AGENTS.md`・`skills/`・`pdh/`（この repo に入れた写し）・`integration/ticket.sh` は変わらない
    10. 閉じる版で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 依頼と返し方
    
    - Q1=1 (推奨) この10条件で進める。AC 7 の known-limits の行も受け入れる。理由: issue の場面（読み手を待たずに start した PM が読み手を起こし直す）を、上流の ticket.sh を変えずに直せる。合意と完了の確かめに要る記録も、今と同じ相対パスのまま残る。
    - Q1=2 AC を直す。どの条件をどう変えるかを書いて返す。直した AC で合意を聞き直す。
    - Q1=3 このチケットを取り消す。issue 241 は開いたまま残る。
    
    返事を受けたら first-agreement を記録し、`./ticket.sh start` して実装に進む。

## Q1 closed | human | 2026-12-16T16:19:24Z@d35df8e0c7c6d42fe2770a5d8e50ab27c97f2de6 | 件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても、start のあと PDH が読み手の出力を読めるようにする AC（下の10条件）で進めてよいか決めてください（会話の Q1220）
    Q1=1（会話の Q1220=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 1〜10 で進め、known-limits の1行も受け入れる。監督の文面は「AC 8 の known-limits」だが、known-limits の行の AC は7つ目（依頼の本文の AC 7）。監督の確認: 再現は今の main（a59fc6b2）で読み手の起こし直しまで出ている。start を止めず読む側で直す形は上流の ticket.sh を変えない決まりに合う。AC 3 は同じ原因で範囲に入れてよい。workers.json の相対パス、出力がどこにも無いときの今の動き、変わるファイルの範囲が AC にある）

