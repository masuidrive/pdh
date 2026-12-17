## Q1 open | human | 2026-12-17T07:27:20Z#human-agreement | Q1. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件を、下の AC で直してよいかを決めてください（AC を聞いた版 bdb8ce4c）。
    Q1. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件を、下の AC で直してよいかを決めてください（AC を聞いた版 bdb8ce4c）。
    
    ## 誰が何をできるようになるか
    coding agent に製品を作らせる人が対象です。agent が照合の外（別のチケットのディレクトリ、自分のチケットの `tests/` の外、`pdh-prose.txt` に載る文書）にある試験のファイルの実行権限だけを変えて commit したとき、古い結果のまま完了と言われなくなります。`bind` の時点で試験の名前とファイルを示して止まり、`status`・`ready` も止まるので、agent は `collect` をやり直して先へ進めます。
    
    ## 確かめたこと（main 4dce0c63 の写しで再現）
    - 3つの置き場所のどれでも、実行権限だけを外しても足しても（runner が直接起こす形と `sh` で起こす形の両方）、`bind` 終了値0、`verify-coverage.sh` 終了値0で、`status` は coverage で止まりませんでした。成果物だけのチケットで別のチケットのディレクトリに置いた場合も同じです。
    - 製品のパスに置いた場合は、今も `bind`・`verify` が `validated files differ since …` で止まります（mode だけの変更を拾う）。
    - git が通常のファイルに付ける mode は 100644 と 100755 の2つだけです。symlink への置き換えと削除は、今も `expected a committed regular file at …` で止まります。そのため「比べる mode の範囲」は実行権限の有無だけになります。
    
    ## 案（比べる範囲）
    - **A（推奨。下の AC はこの案）: `--source` に渡したすべてのファイルで、結果の版と今の版の実行権限を比べる。**
      - pros: 直す所が `scripts/pdh_coverage.py` の比べる関数1か所で、`bind` と `verify`（`status`・`ready`）の判定がそろいます。製品のパスの扱い（mode だけの変更でも止まる）とも同じです。runner が別のファイルを起こす形も見落としません。
      - cons: 実行権限が結果に関わらないファイル（`sh` や `python3` で読むファイル）でも、変えれば `collect` のやり直しが要ります（1回数分）。
    - **B: runner が直接起こすファイル（runner の最初の引数）だけ比べる。**
      - pros: 実行権限が結果に関わらないファイルでは止まりません。
      - cons: runner が中で起こすファイルの実行権限の変化を見落とし、同じ許せない失敗が残ります（known-limits の行が要ります）。比べ方が製品のパスと食い違い、コードも増えます。AC 1 を書き直します。
    - **C: 直さず known-limits に受け入れる。**
      - pros: コードを変えません。
      - cons: Brief の許せない失敗（確かめていない AC で完了と言われる）に触れるので、Brief の費用の文では known-limits に書けません。依頼者の「バグチケは全部進めて」にも合いません。
    
    ## 今ある記録の扱い（A でも B でも同じ）
    - `coverage-results.json` の形は変えません。今ある結果の行は、結果の版のあと `--source` の中身も実行権限も変わっていなければ、今と同じく通ります（AC 4）。
    - 結果の版のあとに実行権限だけが変わった行は、この版から止まり、`collect` のやり直しを求めます（AC 1、AC 2）。PDH を入れ替えた製品で途中のチケットが止まった場合も、同じ手順で取り直せます。
    - 閉じたチケット（`tickets/done/`）の記録は読み直さないので、影響しません。
    
    ## AC（scope.md の全文）
    1. 後回しでない AC に結び付けた auto の試験の、`collect` の `--source` に渡したファイルが、別のチケットのディレクトリ、自分のチケットのディレクトリの `tests/` の外、`pdh-prose.txt` に載る文書のどれかにあり（今の `bind` の版の照合 `check_revision` から外れる場所）、結果の版のあとにそのファイルの実行権限だけ（git の mode の 100755 から 100644、または 100644 から 100755）が変わって commit されたとき、`pdh_coverage.py bind` は終了値1で終わり、理由の行に試験の名前と `<ファイル> differs from the observed revision` を出す。その試験の古い結果は `coverage-results.json` に書かず、ほかの試験の結果は今と同じく書く。初回合意のあとのチケットでは、`verify-coverage.sh` も同じ理由で終了値1で終わり、`status` と `next` は試験の名前とファイルを含む coverage の理由で `PDH-verify-behavior` を返し、`pdh.py ready` は終了値1で終わる（初回合意の前のチケットで確かめるのは `bind` だけ）。成果物だけのチケットで別のチケットのディレクトリに置いた場合も、`bind` と `verify-coverage.sh` は同じ理由で終了値1で終わる。`tests/gate` の試験の使い捨ての repo で、説明の文書の外に製品の差分がある初回合意のあとのチケットについて、runner が `sh` でそのファイルを起こす形で3つの置き場所と2つの向きを、runner がそのファイルを直接起こす形で別のチケットのディレクトリと 100755 から 100644 の向きを確かめ、成果物だけのチケットの場面も確かめる。同じ試験が直す前の版では（`bind` と `verify` が終了値0で通るため）落ちる
    2. AC 1 の場面のうち runner が `sh` でファイルを起こす形で（直す前の版でも通る、取り直しの手順を壊さない確認）、今の版で `collect` をやり直して `bind` し、`coverage-results.json` を commit すると、`status` と `next` は coverage を理由に `PDH-verify-behavior` を返さず、ほかの記録がそろっていれば `pdh.py ready` が通る。`tests/gate` の試験の使い捨ての repo で確かめる
    3. 後回しの AC だけに結び付けた試験で、`--source` のファイルの実行権限だけが変わったときは、中身が変わったときと同じく `bind` がその結果を書かずに終了値0で終わる（GitHub issue 228 のチケットの扱い）。`tests/gate` の試験の使い捨ての repo で確かめる
    4. `coverage-results.json` の形は変わらず、今ある結果の行は、結果の版のあと `--source` のファイルの中身も実行権限も変わっていなければ、今と同じく `bind`・`verify-coverage.sh` を通る。中身が変わった場合の理由と終了値、試験のファイルを自分のチケットの `tests/` の下か製品のパスに置いた場合の結果（今も `validated files differ since …` で終了値1）、symlink への置き換えと削除の結果（今も `expected a committed regular file at …` で終了値1）、manual の結果の `bind` は変わらない。`tests/gate/test_pdh_coverage.py` と `tests/gate/test_pdh_status.py` の既存の試験は、このチケットで試験の関数を変えずに通る
    5. main との共通の祖先から閉じる版までの差分（`git diff main...HEAD`）で、`tickets/` の下を除いて変わるファイルは `scripts/pdh_coverage.py`・`tests/gate/` の下の試験のファイル・`USAGE.md`・`scripts/README.md` の中に収まる。`product-brief.md`・`checks/`・この repo に入れた写しの `pdh/` は変わらない
    6. 閉じる版で、手元の macOS で `bash scripts/test-all.sh` が終了値0で終わる
    
    ## 今回やらないこと
    - macOS 以外での全体試験（今までのチケットと同じ）。
    - `status` の出力の文の変更（理由の行は `verify` の理由をそのまま出す）。
    
    ## PM が決まりで選んだこと（progress.md の ac-read の行）
    - AC の読み手の指摘に従い、AC 1 で確かめる組み合わせを決めました。`sh` で起こす形では3つの置き場所と2つの向き、直接起こす形では別のチケットのディレクトリと 100755→100644 の向きです。直接起こす形の逆向きは、古い合格の結果を作れないので外しました。AC 2 の取り直しは `sh` で起こす形に絞りました。
    - 初回合意の前のチケットで確かめるのは `bind` だけにしました。
    - 読み手が挙げた、成果物だけのチケットの場面は、PM が再現してから AC 1 に足しました。
    - 読み手が挙げた pdh-update の後の取り直しは AC 2 と同じ手順なので、AC は足していません。
    - 起票した issue はありません。
    
    返事（例: `Q1=1`）を受けたら初回合意を記録し、start して進めます。
    1. A で、AC 1〜6 のとおり進める
    2. B で進める（AC 1 を書き直して聞き直す）
    3. C（直さず known-limits に受け入れる）
    4. AC を直す（直す所を書いてください）

## Q1 closed | human | 2026-12-17T07:28:30Z@206b68639b454b8a69b2789efb2600622c8d87b1 | Q1. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件を、下の AC で直してよいかを決めてください（AC を聞いた版 bdb8ce4c）。
    Q1=1（会話の Q1330=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。A: --source に渡したすべてのファイルの実行権限を比べる。AC 1〜6 で進める。決まり: 依頼者の「バグチケは全部進めて」。C は Brief の許せない失敗に当たり known-limits の条件（1回の損失が小さい）を満たさない。B は runner が中で起こすファイルで同じ失敗が残りコードも増える。A は直す所が1か所で bind・status・ready と製品のパスの扱いがそろう。A の費用は確かめていない結果を数えない側の費用）

## Q2 open | human | 2026-12-17T08:09:39Z#approval | Q2. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件の直しです。候補版 fa461fa0cf65f829da4e7dd69543e091f1bd63ef で閉じてよいかを決めてください。
    Q2. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件の直しです。候補版 fa461fa0cf65f829da4e7dd69543e091f1bd63ef で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    - PDH を使う agent が、AC の auto の試験の `collect --source` に渡したファイルの実行権限だけを結果の版のあとに変えて commit すると、中身を変えたときと同じく、`bind` が終了値1で止まり、試験の名前と `<ファイル> differs from the observed revision` を出すようになりました。その試験の古い結果は書きません。`verify-coverage.sh`・`status`・`next`・`ready` も同じ理由で止まるので、agent は `collect` をやり直して先へ進めます。今までは、別のチケットのディレクトリ、自分のチケットの `tests/` の外、`pdh-prose.txt` に載る文書に置いたファイルでは、どれも古い結果のまま通っていました。
    - 直した所は `scripts/pdh_coverage.py` の試験のファイルを読む関数で、中身と一緒に git の mode（100644 か 100755）を返し、結果の版と今の版で比べます（案 A。`--source` のすべてのファイルが対象）。`coverage-results.json` の形は変えていないので、中身も実行権限も変わっていない今ある結果は今と同じく通ります。
    - 利用者が確かめる方法: 配布元の worktree で、claude と codex を PATH から外して `./pdh/scripts/test-ticket-local.sh` を実行します。初回合意の版 bdb8ce4c の scripts では新しい試験4つが落ち、候補版の scripts では coverage の試験22件と status の coverage の試験9件が通り、最後に `issue 250 ticket checks passed` と出ます（約4分）。
    
    ## 前回の報告のあとに起きたこと
    - 実装の途中で main に #246（dd32c227）と pdh/ の入れ替え（1a1aabb7）が入ったので、91d4ee21 で取り込みました。取り込みで変わった `tickets/` の外のファイルは、#246 の `tests/gate/test_pdh_status.py`・`pdh/tests/gate/test_pdh_status.py`・`.pdh-install.lock` だけです。このチケットの差分は変わっていません。
    - 取り込んだ版で、チケットの試験・AC ごとの証拠・反例の行・coverage・全体試験を取り直しました。チケットの試験の2回目は、#246 が変えた既存の試験の関数を初回合意の版と比べて落ちたので、比べる版を main との共通の祖先に直しました（3回目で通った）。
    
    ## AC ごとの確かめ（evidence.md の行。証拠の版は取り込みのあと、全体試験は 30304fbf。その後に変わったのはチケットの記録だけ）
    1. 実行権限だけが変わると止まる: `test_mode_changes_invalidate_external_auto_coverage`（sh で起こす形で3か所×2つの向き、直接起こす形で別のチケット×755→644。bind・verify・status・next・ready）、`test_mode_change_invalidates_deliverables_only_coverage`（成果物だけのチケット）、`test_bind_rejects_mode_change_before_agreement`（合意の前は bind だけ）。直す前の版では3つとも落ちた。
    2. collect をやり直せば進める: `test_recollecting_after_mode_change_restores_readiness`（status・next が PDH-close-ticket、ready が終了値0）。直す前の版でも通る、壊さない確認。
    3. 後回しの AC だけの試験は bind が結果を書かず終了値0: `test_bind_omits_deferred_auto_result_after_mode_change`。直す前の版では古い結果が残って落ちた。
    4. 記録の形と今までの判定は変わらない: coverage の22件と status の coverage の9件（issue 228 の試験、製品のパスと自分の tests/、中身の変化、manual を含む）が通る。既存の試験の関数（26件と415件）は、このチケットで変えていない。
    5. `tickets/` の外で変わったのは `scripts/pdh_coverage.py` と `tests/gate/test_pdh_coverage.py` の2つだけ。
    6. 全体試験: `next` が起こした suite-2 が、取り込んだ版 30304fbf で終了値0（取り込む前の suite-1 も 144f366c で終了値0）。
    
    ## 読み手の結果
    - 反例の読み手 review-1: AC を満たさない場面は見つかりませんでした。いちばん崩れそうな場面として、実行権限の変更を main の上で行ってチケットの枝に `git merge` で取り込む形を試し、AC のとおり止まりました。PM も取り込んだ版で同じ場面を試し、同じく止まりました。
      - 補足: `bind` の理由の行で試験の名前が2回並ぶ（`list: list: …`）のは、直す前から中身の変化でも同じ形で、AC の文字列は含みます。
    - 差分全体の読み手 review-2: 指摘はありませんでした。取り込みのあとの変更は製品に触れないので、`next` は読み手を起こし直していません。
      - 補足: review-2 は、自分で作った一時的な検査のファイルとディレクトリを消したと結果に書いています（repo の記録されたファイルは変えていない）。反例の読み手 review-1 も、使い捨ての gate の配置を消したと書いています。
    
    ## 知っておいてほしいこと
    - 実行権限が結果に関わらないファイル（`sh` や `python3` で読むファイル）でも、実行権限を変えれば `collect` のやり直しが要ります（合意した案 A の費用）。
    - PDH を入れ替えた製品で、途中のチケットの結果の版のあとに `--source` の実行権限だけが変わっていれば、そのチケットは止まり、`collect` のやり直しを求めます。
    - このチケットで起票した issue はありません。
    
    返事（例: `Q2=1`）を受けたら承認を記録し、監督の指示を待って close します。
    1. 候補版 fa461fa0cf65f829da4e7dd69543e091f1bd63ef で閉じてよい
    2. 閉じない（直してほしい所を書いてください）
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    合意のあとに足した行はありません。
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `fa461fa0cf65f829da4e7dd69543e091f1bd63ef`。初回合意の版 `bdb8ce4cc672ad7f1916603dc2d77cd57f09b727`。
    - 全体試験を通した版（`suite-pass`）`30304fbff1429fcb486619b0fdf69b1e22fae2db`。その版から候補版までに変わったファイルは `tickets/261217-072033-source-mode-change-keeps-stale-coverage/checklist.md`、`tickets/261217-072033-source-mode-change-keeps-stale-coverage/coverage-results.json`、`tickets/261217-072033-source-mode-change-keeps-stale-coverage/evidence.md`、`tickets/261217-072033-source-mode-change-keeps-stale-coverage/suite-pass`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-17T08:15:29Z@8db5102266026d8b33e3f687da7ead3cc435ef0d | Q2. pdh（GitHub issue 250）: auto の試験のファイルの実行権限だけを変えても coverage の `bind`・`status`・`ready` が古い結果で通る件の直しです。候補版 fa461fa0cf65f829da4e7dd69543e091f1bd63ef で閉じてよいかを決めてください。
    Q2=1（会話の Q1331=1。12/17、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 fa461fa0cf65f829da4e7dd69543e091f1bd63ef で閉じてよい。根拠: 依頼者の「バグチケは全部進めて」「全部進めて」）

