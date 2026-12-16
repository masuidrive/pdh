## Q1 open | human | 2026-12-16T16:20:03Z#human-agreement | Q1. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1200）
    Q1. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1200）
    
    ## 背景と理由
    
    PDH を新しい版に入れ替える人が、stage 版か旧配置から `install.py --target` で更新すると、PDH が消したファイルの入っていたディレクトリが `pdh/` の外に空のまま残ります。`pdh/` の下は GitHub issue 219 のチケットで消すようにしましたが、`pdh/` の外は消していません。git は空のディレクトリを追わないので commit には入りませんが、作業ツリーには残ります。
    
    今の main（3303bfd4）で、使い捨ての配布元と製品を作って確かめました。
    - issue の場面: stage 版の `scripts/checks/bin/pdh-stage-skill-sections.sh` を消したあと、`scripts/checks/bin` が空のまま残る。
    - issue が「再現していない」と書いた旧配置: `scripts/pdh-checks/` の下の4つを消したあと、`scripts/pdh-checks` が空のまま残る。
    - 同じ道を通るもの: stage 版の `.claude/agents/pdh-*.md`、`.codex/agents/pdh-*.toml` を消したあと、`.claude/agents`、`.codex/agents` が空のまま残る。
    
    原因は `install.py` の `Plan.apply` にあります。消したファイルの親を消す処理を、`pdh/` の下の名前にだけ当てています。
    
    ### 依頼者・監督がすでに言葉で決めた向き（写し）
    - 依頼者:「バグチケは全部進めて」（監督が渡した言葉）。
    - issue 223 の本文: stage 版の配置から更新したときに `scripts/checks/bin` が空で残ることと、旧配置の `scripts/pdh-checks/…` も同じ道を通るという読み。
    - 監督の指示: 消すのは `install.py` が自分で消したファイルの親のうち、空になったディレクトリだけに限る。製品が置いたファイルやディレクトリは消さない。
    
    ### PM が解釈して足した部分
    - 止める所は製品のルートの手前（`pdh/` の下は今までどおり `pdh/` の手前）。
    - `.claude/agents`・`.codex/agents` も、PDH の消したファイルしか入っていなければ消える（AC1 に明記）。
    - ディレクトリごと消すもの（stage 版の `.claude/skills/pdh-*`）の親は今のまま消さない。同じ更新で PDH のスキルのリンクを置くので、空にはなりません（AC2）。
    - 更新の出力の行と `--check` の出力は変えない（GitHub issue 219 のチケットと同じ）。消えたディレクトリは出力に出ません。
    
    ## AC（scope.md の全文）
    1. 製品で `python3 <配布元>/install.py --target <製品>` を実行して PDH を更新し、`pdh/` の外のファイルかリンクを製品から消す（出力の、`delete` のあとに `pdh/` の外のパスが続く行）とき、それが入っていたディレクトリが消したあと空（中にファイルもディレクトリもリンクも無い）になれば、そのディレクトリも消す。そうして消したことで空になった親のディレクトリも、製品のルートの手前まで順に消す。issue の場面（stage 版の配置から更新し、`scripts/checks/bin` に stage 版の `pdh-stage-skill-sections.sh` しか無かった製品）では、更新のあと製品に `scripts/checks/bin` が無い。旧配置から更新して `scripts/pdh-checks/` の下のファイルが全部消える製品では、更新のあと `scripts/pdh-checks` が無い。stage 版の `.claude/agents/pdh-*.md` だけが入っていた `.claude/agents`、`.codex/agents/pdh-*.toml` だけが入っていた `.codex/agents` のように、PDH が消したファイルだけが入っていたディレクトリは、製品が自分でも使う名前のディレクトリでも消える。更新の出力の行と、そのあとの `install.py --check` の「PDH already up to date」は今と変わらない。ディレクトリを消すのに失敗したとき（書き込みの権限が無い、消すまでのあいだに中に何かが置かれた）は、そのディレクトリを残し、更新は今と同じく成功として終わる
    2. 同じ更新で、消したファイルかリンクが入っていたディレクトリに、ほかのもの（製品が置いたファイル、`retain` の行で残したファイル、同じ更新で PDH が作るか書き換えるファイル、Git が追わないファイルや無視するファイル、この更新で中身を消さなかったディレクトリ）が1つでも残るなら、そのディレクトリとその親は消さない（issue の場面で製品の `scripts/checks/product.sh` があれば `scripts/checks` は残る）。この更新で中身を消さなかったディレクトリ（もとから空だったものを含む）と製品のルートは、空でも今と同じく消さない。ディレクトリごと消したもの（`delete` の行のパスがディレクトリのもの。stage 版の `.claude/skills/pdh-*`）の親も、今と同じく消さない。`pdh/` の下のディレクトリの扱い（GitHub issue 219 のチケットで決めたもの）は変えない。更新の前に変更予定を見る `install.py --check` は、今と同じくディレクトリを消さない
    3. 更新の途中で書き込みに失敗して元に戻すときは、今と同じく消したファイルを元の場所に戻し、そのファイルが入っていたディレクトリも残る
    
    ## 今回やらないこと
    - 直す前の版でもう更新を済ませた製品に残っている空のディレクトリは、直した版へ更新しても消しません（AC2 の「この更新で中身を消さなかったディレクトリ」）。合意のあとに、`docs/known-limits.md` に次の1行を書きます。決まりは Brief の「費用」と `skills/pdh-file-issue/SKILL.md` です。stage 版か旧配置から移る更新は製品ごとに1回だけで、残るのは空のディレクトリだけです。git の commit にも入りません。
      `- 直す前の版で stage 版か旧配置から今の配置へ更新した製品の、pdh/ の外に残った空のディレクトリ（scripts/checks/bin、scripts/pdh-checks、.claude/agents、.codex/agents）は、直した版へ更新しても消えない（GitHub issue 223） / 作業ツリーに空のディレクトリが残り、git も install.py --check も知らせない / 中が空のことを確かめてから rmdir で消す（rmdir は中身のあるディレクトリを消さない） / 残ったディレクトリで製品の検査や試験が失敗した報告が出たら見直す / install.py の Plan.apply / 見張り: 試験なし`
    - `.DS_Store` や `__pycache__` のように Git が無視するファイルが残るディレクトリは消しません。AC2 と監督の指示どおりの動きなので、起票も known-limits への記入もしません。
    - 別の進め方（`next --alternatives`）は回しません。DB のスキーマも、外部が使う API・CLI の契約（`install.py` の引数と出力の行）も変えないためです。
    
    ## 確かめられなかった前提
    無し。3件とも、今の main のコードと使い捨ての製品での更新で確かめました（`progress.md` の `ac-check`）。会話を引き継がない読み手の指摘は AC に反映しました（`ac-read`）。
    
    ## 依頼と返し方
    - Q1=1（推奨）AC 3件で進め、合意のあとに上の1行を `docs/known-limits.md` に書く。issue の場面と旧配置の場面で、PDH が消したファイルしか無かったディレクトリが更新のあと残らなくなります。製品が置いたものの入ったディレクトリは残ります。Brief の「製品の開発手順と通常の試験を保ったまま、PDH を入れ替えられる」を、製品のものに触れずに満たします。
    - Q1=2 `.claude/agents`・`.codex/agents` は消さない形にする（`scripts/` の下だけを消す）。製品がエージェントの定義を置くつもりで用意した空のディレクトリも残ります。ただ、git は空のディレクトリを追わないので、clone した先にはもともとありません。範囲が `install.py` の消す名前ごとの扱いに広がり、コードが増えます。
    - Q1=3 進めない（issue を known-limits の1行で受け入れる）。
    
    返事は `Q1=1` のように番号で返してください。自由な返事も受け付けます。1 なら、テストの計画を立てて実装に進みます。

## Q1 closed | human | 2026-12-16T16:20:52Z@4a167909a65b0a4534e5a8f4d1681a3bf0705bf1 | Q1. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 完了条件（AC）3件で進めてよいか決めてください（会話の Q1200）
    Q1=1（会話の Q1200=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。AC 3件で進め、合意のあとに docs/known-limits.md に、直す前の版で残った pdh/ の外の空のディレクトリは直した版でも消えないことを1行書く。その1行も受け入れる。監督の確認: 直す形は「install.py が自分で消したファイルの親で、空になったものだけ」のとおり。.claude/agents などが消えるのは PDH のファイルを消して空になったときだけで、git は空のディレクトリを追わないので製品の commit の中身は変わらない。旧配置と agents の場面は同じ原因なので範囲に入れてよい）

## Q2 open | human | 2026-12-16T16:45:37Z#approval | Q2. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 候補版 e8b0b0be でチケットを閉じてよいか決めてください（会話の Q1201）
    Q2. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 候補版 e8b0b0be でチケットを閉じてよいか決めてください（会話の Q1201）
    
    ## このチケットで達成したこと
    自分の製品の PDH を新しい版に入れ替える人が、stage 版か旧配置から `python3 <配布元>/install.py --target <製品>` で更新したときの変化です。PDH が消した `pdh/` の外のファイルだけが入っていたディレクトリは、空のまま残らずに消えます。対象は `scripts/checks/bin`、`scripts/pdh-checks`、`.claude/agents`、`.codex/agents` で、空になった親も製品のルートの手前まで消えます。製品のファイル、Git が無視するファイルや追わないファイルが残るディレクトリは消しません。もとから空のディレクトリと製品のルートも消しません。更新の出力の行と `--check` は変わりません。
    変更は `install.py` の `Plan.apply` の刈り込みの数行です。今まで `pdh/` の下の名前にだけ当てていた刈り込みを `pdh/` の外にも当て、止める所を製品のルートの手前にしました。
    
    ## AC ごとの確かめ（evidence.md。試験は 1cffee6f と 8147e626 で回し、この2つの版の `install.py` と試験は候補版と同じ）
    1. AC1（空になった親を消す。出力と `--check` は今と同じ。消せなければ残して成功）: 試験 `test_stage_retirement_prunes_empty_directories_outside_pdh`（stage 版の3つの親。`.codex/agents` の中身はリンク）、`test_previous_shared_installation_removes_only_proven_old_distribution_paths`（旧配置の `scripts/pdh-checks`）、`test_install_succeeds_when_a_retired_assets_directory_cannot_be_removed`（`pdh/` の外での `rmdir` の失敗）が pass しました。手でも直す前の main（3303bfd4）と比べました。出力の行は同じで、直す前に残った4つのディレクトリがこの版では無いことを見ました。
    2. AC2（ほかのものが残るディレクトリ、もとから空のディレクトリ、ルート、ディレクトリごと消したものの親、`pdh/` の下、`--check`）: `test_snapshot_retirement_preserves_custom_content` を広げて pass しました。
    3. AC3（書き込みの失敗で戻すときは今と同じ）: `test_apply_failure_restores_removed_assets_and_real_skill_directory` に `pdh/` の外のファイルを足して pass しました。
    - 実装の worker と差分の読み手がそれぞれ、直す前の `install.py` で新しい期待の4つの試験が落ちることを確かめました。戻す道の試験は、AC3 が「今と同じ」を求めているので、直す前でも通ります。
    - 反例の読み手は、`pdh/` の外で2段さかのぼって消す場面（`scripts/checks` と `docs` が丸ごと空になる製品）と、mock でない権限の失敗・書き込みの失敗を `install.py --target` で試しました。判定は ok です。差分の読み手は指摘なしです。
    - 全体試験（`scripts/test-all.sh`）は 8147e626 で通りました。
    
    ## 利用者が確かめる方法
    配布元で `python3 -m unittest tests.test_install_minimal.InstallerTest.test_stage_retirement_prunes_empty_directories_outside_pdh tests.test_install_minimal.InstallerTest.test_snapshot_retirement_preserves_custom_content` を実行すると、使い捨ての配布元と製品で更新を試して、`OK` と表示されます（PATH に `claude` か `codex` があると起動しない試験があるので、外して回してください）。
    
    ## 承認の前に知っておいてほしいこと
    - 起票した issue はありません。
    - 確かめたのは macOS だけです。Linux では回していません。
    - 直す前の版でもう更新を済ませた製品に残った空のディレクトリは消えません（下の known-limits の行。初回合意で受け入れを決めたものです）。
    - main とのぶつかりは、`pdh.py ready` の検査では見つかっていません。
    
    ## 依頼と返し方
    - Q2=1（推奨）候補版 e8b0b0befd5fed4383c7845e3701ec836fd60364 で閉じる。下の known-limits の1行も受け入れる。stage 版か旧配置から更新する製品で、PDH が消したファイルの空のディレクトリが作業ツリーに残らなくなります。Brief の「製品の開発手順と通常の試験を保ったまま PDH を入れ替えられる」に沿い、製品のものには触れません。
    - Q2=2 差し戻す（理由を添えてください。理由に応じて実装か合意に戻ります）。
    
    `Q2=1` のように番号で返してください。1 なら `approval` の行を記録し、監督から番を渡されたら `./ticket.sh close` を実行します。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 直す前の版で stage 版か旧配置から今の配置へ更新した製品の、`pdh/` の外に残った空のディレクトリ（`scripts/checks/bin`、`scripts/pdh-checks`、`.claude/agents`、`.codex/agents`）は、直した版へ更新しても消えない（GitHub issue 223） / 作業ツリーに空のディレクトリが残り、git も `install.py --check` も知らせない / 中が空のことを確かめてから `rmdir` で消す（`rmdir` は中身のあるディレクトリを消さない） / 残ったディレクトリで製品の検査や試験が失敗した報告が出たら見直す / `install.py` の `Plan.apply` / 見張り: 試験なし
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `e8b0b0befd5fed4383c7845e3701ec836fd60364`。初回合意の版 `74305dfa25424feaa6b0282bbb62a0fdf29655a3`。
    - 全体試験を通した版（`suite-pass`）`8147e62655b4c5c219ea09bada23a0a2ea80e300`。その版から候補版までに変わったファイルは `tickets/261216-161359-installer-prunes-emptied-dirs-outside-pdh/evidence.md`、`tickets/261216-161359-installer-prunes-emptied-dirs-outside-pdh/suite-pass`、`tickets/261216-161359-installer-prunes-emptied-dirs-outside-pdh/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 closed | human | 2026-12-16T16:49:14Z@242c379068b95d68c124264faadf258c118ffd49 | Q2. PDH（GitHub issue 223「stage 版の配置から更新すると、製品の pdh/ の外に、消したファイルの空のディレクトリが残る」）: 候補版 e8b0b0be でチケットを閉じてよいか決めてください（会話の Q1201）
    Q2=1（会話の Q1201=1。12/16、監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。候補版 e8b0b0be で閉じる。known-limits の1行も受け入れる）。監督の確認: merge-base からの差分は install.py・tests/test_install_minimal.py・docs/known-limits.md の3つ。main と merge-tree でぶつかりなし。first-agreement から scope.md と product-brief.md は変わっていない。suite-pass の版 8147e626 と候補版は tickets の外で差が無い。監督の手元の clone で tests.test_install_minimal が63件 OK）

