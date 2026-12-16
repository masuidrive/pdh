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

## Q2 open | human | 2026-12-16T17:12:26Z#approval | 件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても PDH が読み手の出力を読めるようにしたチケットを、候補版 7ec66bc5 で閉じてよいか決めてください（会話の Q1221）
    件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても PDH が読み手の出力を読めるようにしたチケットを、候補版 7ec66bc5 で閉じてよいか決めてください（会話の Q1221）
    
    ## このチケットで達成したこと
    
    - 対象は、PDH を入れた製品で PM（Claude Code か Codex CLI の agent）がチケットを進めている場面。start の前のチケットで `pdh.py next --ticket-dir` が AC の読み手（`ac-read`）を起こし、読み手が終わる前に PM が元の checkout で `./ticket.sh start` を打ったとき。
    - 直す前（main の a59fc6b2）に再現した動き:
      - start のあとの `worker wait` は、worktree で打っても元の checkout で打っても「出力ディレクトリが無い」で止まった。
      - `status` は「状態を確かめられない」と返した。
      - `next` は同じ仕事の読み手（ac-read-2）を起こし直した。
      - 読み手の checkout が `git worktree list` に残った。
    - 直したあとの動き:
      - start の出力の `status` は `waiting=worker` と `worker wait ac-read-1` を返す。
      - worktree で打っても元の checkout で打っても、`worker wait` は `DONE` を返し、worktree の `workers.json` に終わりを書く。
      - `next` は読み手を起こし直さず、`ac-read` の行を書く番を返す。
      - 読み手の checkout は消える。
      - `status`・`next`・`worker wait` が示す `result.md` のパスは、worktree からそのまま開ける。読み手を start の前に受け取ってから start した場合も同じ（直す前は worktree に無い相対パスを示していた）。
    - 直し方: `scripts/pdh_worker.py` の `absolute` を1か所変えた。今の checkout に無い相対パスを、同じ repo のほかの checkout（`git worktree list`）の同じパスから探す。どこにも無ければ今までどおり。`workers.json` に書くパスは今と同じ相対パスで、手元の絶対パスは repo に入らない。
    - 試験の開始条件: 試験はすべて偽の claude（合図のファイルができるまで終わらない）で回した。本物の claude・codex は動かしていない。worktree の外へ書けない sandbox の中でも試していない。
    
    ### 利用者が確かめる方法
    
    - 準備: 配布元の候補版の worktree（`features/261216-161126-reader-output-after-start`）を使う。PATH から claude・codex を外す（試験はそれらがあると起動しない）。
    - 操作: worktree のルートで `./pdh/scripts/test-ticket-local.sh` を打つ。使い捨ての製品の repo を作り、上の3場面（worktree で先に受け取る、元の checkout で先に受け取る、start の前に受け取る）を回す。
    - 成功の目印: 終了値が0になり、出力に `waiting=worker next=python3 pdh/scripts/pdh.py worker wait ac-read-1`・`DONE name=ac-read-1`・`result.md opened:` が出る。
    
    ## AC ごとに何で確かめたか（evidence.md）
    
    1. start の出力の `status` が `waiting=worker` を返し、note が無い: gate の試験 `test_ac_reader_output_survives_ticket_start` と ticket test。確かめた版は a1cdffaf（main を取り込んだ版）。
    2. 2つの `wait` が `DONE` を返し、`workers.json` に終わりを書く。`next` は `write-record` を返し、読み手の checkout は残らない: 同じ試験と ticket test。版は a1cdffaf。
    3. `result.md` を worktree から開ける（start の前に受け取った場合も同じ）: 同じ試験の3場面と ticket test（12回開けた）。版は a1cdffaf。
    4. `dir`・`tree` は相対パスのまま: ticket test の `workers.json`。版は a1cdffaf。
    5. 出力がどこにも無いときは今の動きのまま: 既存の試験 `test_missing_worker_output_starts_new_conversations` を変えずに通した。版は a1cdffaf。
    6. 足した試験が直す前の版で落ちる: a59fc6b2 の scripts で3場面とも FAIL、候補版の scripts では通った。版は a1cdffaf。
    7. known-limits の sandbox の行: 合意の依頼に載せた文面のまま足した（下の節）。版は a1cdffaf。
    8. README の1文: 「記録と出力の場所」の表の直後に足した。版は a1cdffaf。
    9. 変わったファイル（`git diff main...HEAD` の `tickets/` の外）は `scripts/pdh_worker.py`・`scripts/README.md`・`docs/known-limits.md`・`tests/gate/test_pdh_ticket.py` の4つ。Brief・PRINCIPLES・AGENTS・skills・ticket.sh は変わっていない。版は a1cdffaf。
    10. 全体試験: suite-3 が 3f121bab で通過（`test-all: all checks passed`）。
    
    ## 読み手の結果と途中の直し
    
    - 反例の読み手（review-1）: 反例は見つからなかった（ok）。偽の codex の読み手に替えた写しでも同じ結果だった。
    - 差分の読み手（review-2）: needs-fix。implement-1 が足した `reader_checkout` は AC に要らない、という指摘。implement-2 で消し、修正の差分の読み手（review-3）は ok。
    - main を2回取り込んだ（GitHub issue 223 のチケットの close と、ほかのチケットの記録）。どちらもぶつかりは無く、そのつど証拠・反例の行・coverage・全体試験を取り直した。
    
    ## 未確認のことと懸念
    
    - worktree の外へ書けない sandbox の中での動き: 試していない。known-limits の行として受け入れを求める（下の節）。
    - 本物の claude・codex の CLI では動かしていない。
    - start の前に `ac-read` と `alternatives` の読み手が同時に走っている場面: 試していない。出力の場所を解決する所は同じなので、同じ直しで読める見込み。
    - 反例の読み手の気づき: start のあとに受け取ると、main に commit 済みの `workers.json` のその読み手は RUNNING のまま残る。start したチケットの記録は worktree のものを読み（`status` と `wait` は worktree へ回される）、close の squash で枝の記録が入る。今の版で正しく動く場面と判断し、起票も known-limits への記入もしていない。
    - 起票した issue: 無し。
    
    ## 依頼と返し方
    
    候補版 `7ec66bc5b85655ef9989701c501cf6b1c2f1b8e4` で閉じてよいかを決めてください。
    
    - Q2=1 (推奨) この版で閉じる。known-limits に足した1行も受け入れる。理由: issue の場面で読み手の答えが失われず、起こし直しも起きなくなる。そのことを直す前の版で落ちる試験で確かめた。記録のパスは今と同じ相対パスのまま残る。
    - Q2=2 差し戻す。理由と、どこを直すかを書いて返す。実装か合意のステップに戻る。
    
    返事を受けたら approval の行を記録して commit する。close は監督から番を渡されてから打つ。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - worktree の外へ書けない sandbox の中で PM が動くと、start の前に起こした読み手を start のあとにチケットの worktree で受け取るとき、`worker wait` は元の checkout の出力のディレクトリに書けない（GitHub issue 241） / Claude の読み手の `result.md` を書けずに止まり、読み手の checkout を消せずに note が出る見込み（試していない） / 読み手の終わりを start の前に受け取る / この形で止まった報告が出たら、書く場所を見直す / `scripts/pdh_worker.py` の `wait`・`retire_tree` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `7ec66bc5b85655ef9989701c501cf6b1c2f1b8e4`。初回合意の版 `42867cb6347ac8962effd8814b2d9b952983aae6`。
    - 全体試験を通した版（`suite-pass`）`3f121babb494449d174539737ccbb5d8358048a8`。その版から候補版までに変わったファイルは `tickets/261216-161126-reader-output-after-start/coverage-results.json`、`tickets/261216-161126-reader-output-after-start/evidence.md`、`tickets/261216-161126-reader-output-after-start/suite-pass`、`tickets/261216-161126-reader-output-after-start/ticket.md`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T17:14:01Z@4f61a6754614487978a645c29053b214912cef38 | 件名: pdh（GitHub issue 241）: 読み手が走っているうちに `./ticket.sh start` しても PDH が読み手の出力を読めるようにしたチケットを、候補版 7ec66bc5 で閉じてよいか決めてください（会話の Q1221）
    Q2=1（会話の Q1221=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 7ec66bc5b85655ef9989701c501cf6b1c2f1b8e4 で閉じてよい。known-limits に足した1行も受け入れる。監督の確認: merge-base からの差分は scripts/pdh_worker.py の absolute の1か所・README の1文・known-limits の合意した1行・tests/gate/test_pdh_ticket.py で AC の範囲。main と merge-tree でぶつかりなし。初回合意 42867cb6 から scope.md と product-brief.md は変わっていない。suite-pass の版 3f121bab と候補版は tickets の外で差が無い。監督の手元の clone で ticket test が rc=0）

