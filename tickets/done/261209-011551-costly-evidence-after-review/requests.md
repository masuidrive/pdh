## Q1 open | human | 2026-12-09T01:24:01Z#human-agreement | PDH（GitHub issue 182）: 課金 API や人の操作を含む高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しの、完了条件（AC）に合意してください。
    PDH（GitHub issue 182）: 課金 API や人の操作を含む高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しの、完了条件（AC）に合意してください。
    
    ## 背景と理由
    
    導入先の製品のチケットで、実 provider の API を呼ぶ確認（1回 約0.5 USD）を、verify のあとに読み手の指摘や全体試験で落ちた試験を直すたびに3回取り直し、承認待ちで約3時間20分止まりました。今の PDH では、証拠を取ったあとに反例・差分の読み手と全体試験が来て、そこで直すと証拠は無効になります。チケットの `demo/` だけを変えた版でも、証拠は無効になります。
    
    今の main（3f6a5cb）を、gate の試験と同じ配置の使い捨ての repo で動かして確かめました。
    - このチケットの `demo/record.ts`、ほかのチケットの `progress.md`、`tickets/done/` の下のファイルの、どれか1つだけを足して commit すると、`status` も `ready` も «validated files differ» で証拠を無効にしました（issue ではコードを読んで分かっただけだった「ほかのチケットの記録だけが変わる場面」も、ここで観察しました）。
    - `checklist.md` に `- [ ]` の行が1つ残ると、`status` は verify で止まります。高い確認の checklist の行は後でしか埋められないので、案B を入れるにはこの検査を後に回す必要があります。
    - 今の `ready` は観察の欄の中身を見ません。観察の欄に `deferred: 課金 API 約0.5 USD` と書いた行は、今は証拠として通り、完了承認を求める番まで進みました。案B では、この行を明示して止めます。
    
    AC の読み手（会話を引き継がない読み手）に AC を読ませ、指摘8件で AC を直しました。
    
    ## 依頼者が決めた向き（12/09 の会話の問い Q631 への答え「推奨」= Q631=1。問いの文は監督が書いた）
    
    - 案A: `tickets/` の下を証拠の照合から外す。自分のチケットの `tests/` は今までどおり照合に入れる。失うもの: 製品のコードや試験が `tickets/` の下を読んでいると、変わったことに気づけない（PDH を入れた製品は `tickets/` を読まない前提）。
    - 案B: 高い確認の証拠だけ、読み手と全体試験のあとに取れるようにする。`evidence.md` の行の観察の欄に `deferred:` と、かかる費用を書くと、その AC の証拠は後で取るものとして、読み手と全体試験に進める。`deferred:` の行は、完了の承認の前（PDH-check-readiness）に本物の証拠に書き換えないと進めない。失うもの: 印が1つ増える。読み手はその AC の証拠を見ずに読む。PM が安い確認にも `deferred:` を付けると証拠の検査が遅れる。
    - 案C（証拠の行ごとに無効になる範囲を決める）は入れない。
    - 依頼者の目標「pdhをsimpleにすることです。性能をおとさずに。」
    
    ## issue の本文（依頼者が起票した GitHub issue 182）
    
    «何が起きたか» は3つ: (1) 証拠の後に来る修正のたびに課金 API の確認を取り直した、(2) 全体試験でだけ走る製品の検査が証拠の後まで見つからなかった、(3) 製品の振る舞いを変えない差分でも証拠が無効になる。末尾の «案» は「参考です。直し方は PDH で決めてください」と書いてあります。
    
    ## PM が解釈して足したこと
    
    - 案A は「証拠の照合」だけに当て、全体試験の記録 `suite-pass` と完了承認の照合には当てません（3つ目の AC）。PDH 自身の全体試験は `tools/check-links.py` で `tickets/` の下の Markdown を読むので、全体試験の照合から外すと、全体試験を落とす変更が入った版で古い `suite-pass` が通ってしまいます（Brief の許せない失敗に触れる新しい制約になるので入れませんでした）。
    - 案B の書き換えを求める番は、PDH-check-readiness の、`suite-pass` がそろったあとにしました。issue の (2)（全体試験でだけ走る検査が証拠の後まで見つからない）を直すには、全体試験の後で求める必要があるためです。
    - `deferred:` の行があるあいだは、verify で checklist と coverage の検査をせず、PDH-check-readiness の `ready` に回します（4つ目の AC）。高い確認の checklist の行と coverage の対応は、証拠と一緒にしか書けないためです。close の前には今までどおり必ず通ります。
    - 印の綴りは `deferred:` にしました（AGENTS.md の「プログラムが読む印は英語の短い ASCII」）。
    
    ## AC（7件）
    
    1. GitHub issue 182 の «何が起きたか» の3: 合意のあとに、`tickets/` の下のファイルのうち、`tickets/<このチケット>/scope.md` でも `tickets/<このチケット>/tests/` の下でもないものだけを変えて commit した版では、`status` と `ready`（`ready` が走らせる `verify-coverage.sh` を含む）と `pdh_coverage.py bind` は、それより前の版で取った4つの記録（AC ごとの証拠の行、`## counterexample` の行、`## diff-review` の行、`coverage-results.json` の結果）を今の版の記録として数え、«validated files differ» で取り直しを求めない。このチケットの `demo/` の下のファイル、ほかのチケットのディレクトリの下のファイル、`tickets/done/` の下のファイルのどれを変えた版でも同じ
    2. 次のどちらかを変えて commit した版では、`status` と `ready` は今までどおり、それより前の版で取った4つの記録（AC ごとの証拠の行、`## counterexample` の行、`## diff-review` の行、`coverage-results.json` の結果）を今の版の記録として数えない: (1) `tickets/<このチケット>/tests/` の下で、その記録の版にすでにあったファイル（`tests/coverage.tsv` を除く）、(2) `tickets/` の外のファイルのうち、`pdh/scripts/pdh-prose.txt` に挙げたものでないもの
    3. 全体試験の記録 `suite-pass` と完了承認の `approval` の行の照合は変えない。`tickets/` の下の、このチケットの記録・`ticket.md`・`tests/` の下・`tickets/ignore.md` のどれでもないファイルを変えて commit した版では、今までどおり、`status` はそれより前の版の `suite-pass` と `approval` を、`ready` はそれより前の版の `suite-pass` を、今の版のものとして数えない
    4. `evidence.md` の AC の行の観察の欄（3つ目の欄）が `deferred:` で始まり、そのあとに空白でない文（かかる費用を書く欄。中身はプログラムが見ない）が続くとき、`status` と `next` は、その AC の証拠を後で取るものとして PDH-verify-behavior を通し、反例の読み手・差分の読み手・全体試験を起こす番に進む。その行の SHA の欄は、空でなければ中身を照合しない。`deferred:` の行が1つでもあるあいだは、`checklist.md` に `- [ ]` の行が残っていても、`tests/coverage.tsv` に対応の無い AC があっても、`status` は PDH-verify-behavior で止まらない（この2つは、PDH-check-readiness の `ready` が今までどおり調べる）。`deferred:` のあとが空か空白だけの行は、証拠の行として数えない
    5. `deferred:` の行が残っているあいだ、`status` と `next` は、`suite-pass` が今の版を覆ったあとに `step=PDH-check-readiness waiting=agent` を返し、`deferred:` の行の AC と費用の文を挙げて、今の版で確かめた証拠の行に書き換えるよう求め、PDH-close-ticket（完了承認を求める番）には進まない。`ready`（`./ticket.sh close` が呼ぶ）は、`deferred:` の行が1つでもあると、その行の SHA が今の版でも、`checklist.md` と coverage の検査が通っても失敗する
    6. GitHub issue 182 の «何が起きたか» の1と2: 1つの AC の行を `deferred:` にしたチケットで `next` に従って進めると、その AC の証拠を求められるのは、`## counterexample` の行・`## diff-review` の行・`suite-pass` がそろったあとになる。それより前に読み手の指摘を直して製品を変えても、`deferred:` の行の書き換えは求めない（ほかの AC の証拠は今までどおり取り直す）。そのあと、その AC の証拠の行と coverage の対応と結果だけを今の版で取って commit すると（変えるのはこのチケットの記録と、`tests/` に足すファイルだけ）、読み手と全体試験を起こし直さずに PDH-close-ticket の番になる
    7. `deferred:` の書き方を、`skills/pdh/SKILL.md` の PDH-verify-behavior の節、`USAGE.md` の「シナリオと実行結果」の節、証拠の番（`status` が PDH-verify-behavior で AC ごとの証拠の行を求めるとき）の `needs:` に書く。書くことは次の3つ: 取り直すたびに費用か人の時間がかかる確認に使う。`deferred:` のあとにかかる費用を書く。PDH-check-readiness で今の版の証拠に書き換えるまで完了承認に進めない
    
    ## AC のほかにすること（`docs/known-limits.md` に足す2行。受け入れるかは完了の承認で決めてください）
    
    - 案A の制約: 製品のコードか通常の試験が `tickets/` の下を読んでいると、そこだけを変えた版で AC ごとの証拠を取り直さない。
    - 案B の制約: 費用の文の中身はプログラムが見ないので、PM が安い確認にも `deferred:` を付けると、その AC の違反に気づくのが読み手と全体試験のあとになる（AC の読み手が挙げた場面。Q631 の案B の「失うもの」にあたる）。
    
    ## 今回やらないこと
    
    - 案C。`github-bot/` は変えない。
    
    ## 確かめられなかった前提
    
    - 1〜5 つ目の AC の前提は、今の main のコードと、使い捨ての repo で動かした結果で確かめました。6つ目の AC の前提（証拠の行の書き換えは記録だけの commit なので、`suite-pass` と読み手の行は今のまま通る）は、コードを読んで確かめただけで、動かしてはいません。実装のあとに試験で確かめます。
    - `SKILL.md` は、試験が求める長さの上限まで残り21文字です。短く書き、足りなければ同じ節の文を詰めます。
    
    ## PM が決まりで選んだこと
    
    - `next --alternatives` は回しませんでした。Q631 で案A・案B・案C を比べて選んでいただいたためです。
    - AC の読み手が挙げた場面のうち、AC に入れなかったもの（起票は0件）:
      - PM が安い確認まで `deferred:` にできる: 制約として、上の known-limits の2行目に書きます。
      - 人の時間がかかる確認を後回しにしたとき: 今の決まりのとおり、PM が依頼で人に頼むので、何もしません。
      - 後回しにした確認で AC を満たしていなかったとき: 今の決まりのとおり実装に戻すので、何もしません。
      - readiness より前に再開したとき: `status` に従えば必ず書き換えを求められるので、何もしません。
      - bot の `pr-merge` の承認と組み合わせたとき: close は `ready` を通るので、5つ目の AC で止まります。何もしません。
      - チケットの途中で PDH を更新したとき: 今の known-limits のとおり取り直しになります。何もしません。
    
    ## 返し方
    
    - `Q1=1`（推奨）: この7件の AC で進める。issue の3つの起きることを、依頼者が Q631 で選んだ案A・案B だけで直し、完了を誤って言う道（`deferred:` の行を残したままの完了承認と close、このチケットの試験の変更や全体試験の照合の緩み）は開かないためです。
    - `Q1=2`: 直してほしい点を書いて返す（どの AC をどう変えるか）。AC を直して、もう一度合意を聞きます。
    
    返事を受けたら記録して `./ticket.sh start` し、実装に進みます。

## Q1 closed | human | 2026-12-09T01:25:16Z@62d3c7b87d507e49150bedfd2f0b41295e0ceec3 | PDH（GitHub issue 182）: 課金 API や人の操作を含む高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しの、完了条件（AC）に合意してください。
    Q1=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) 依頼者の Q631=1（原文: 推奨）で選んだ案A と案B の向きのとおりで、案C を入れていない。(2) PM が足した3つ（案A を suite-pass と approval の照合には当てない、書き換えを求めるのは suite-pass のあと、deferred: のあいだは checklist と coverage の検査を ready に回す）は、Brief の許せない失敗（通っていない試験が通ったと記録される、確かめていない AC があるのに完了と言われる）を防ぐ検査を弱めないため、または issue の起きることの2を直すために要るもので、範囲を広げていない。(3) known-limits の2行は、pdh-file-issue の決まりどおり、依頼者が完了の承認の依頼で見て受け入れるかを決める。(4) product-brief.md・PRINCIPLES.md・github-bot/ を変えない。

## Q2 open | human | 2026-12-09T03:14:41Z#approval | PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 a19c9943801e9e1530664b315b9171409e29203d で閉じてよいかを決めてください。
    PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 a19c9943801e9e1530664b315b9171409e29203d で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で、coding agent（PM）に会話か GitHub の bot で作業させる人。会話でも bot でも、`status`・`next`・`ready`（close）の動きは同じです。
    
    1. **高い確認を最後に1回だけ取れる（案B）。** 課金 API や人の操作のように取り直すたびに費用がかかる確認は、`evidence.md` の AC の行の観察の欄に `deferred: <かかる費用>` と書けます。その AC の証拠は後で取るものとして verify を通り、`next` が反例・差分の読み手と全体試験を起こします。読み手の指摘で製品を直しても、`deferred:` の行は取り直しを求められません（ほかの AC の証拠は今までどおり取り直します）。読み手と全体試験がそろうと、PDH-check-readiness が `deferred:` の行の AC と費用を挙げて、今の版の証拠に書き換えるよう求めます。書き換えは記録だけの commit なので、読み手と全体試験は起こし直しません。`deferred:` の行が残っているあいだは、完了承認の番に進まず、`ready`（close）も失敗します。issue の (1) と (2) にあたります。
    2. **`tickets/` の下の製品でない差分で証拠を無効にしない（案A）。** チケットの `demo/` や、ほかのチケット・`tickets/done/` の下だけを変えた版では、AC ごとの証拠・反例・差分レビュー・coverage の結果を取り直しません。このチケットの `tests/` の既存ファイルと `tickets/` の外のファイルを変えたときは、今までどおり無効になります。全体試験の記録 `suite-pass` と完了承認は今までどおり無効になります。issue の (3) にあたります。
    3. **書き方を文書に書いた。** `skills/pdh/SKILL.md` の PDH-verify-behavior、`USAGE.md` の「シナリオと実行結果」、証拠の番の `needs:` に、使う場面・費用を書くこと・書き換えるまで完了承認に進めないことを書きました。SKILL.md は試験が求める上限の 8556 文字に収めるため、同じ節の6つの文を短く言い換えています（意味は変えていないと PM が判断しました）。
    
    結果を左右する試験の開始条件: gate の試験は、使い捨ての製品 repo に PDH を置き（`tools/test-shared-gate.sh` と同じ配置）、合意・製品の変更・証拠・反例・差分レビュー・suite-pass までそろえたチケットから始めます。読み手と全体試験は試験の stand-in の engine で回しました。実際の課金 API や人の操作では試していません。
    
    ## 利用者が確かめる方法
    
    - 準備: 候補版の worktree（ブランチ `features/261209-011551-costly-evidence-after-review`）。
    - 操作: `bash tickets/261209-011551-costly-evidence-after-review/tests/gate-junit.sh <JUnit の出力先の絶対パス> test_pdh_status.NextTest.test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`。ほかの AC の試験名は下の表にあります。
    - 成功の見え方: 試験が通り、JUnit に failure が無いこと。`GATE_SCRIPTS_REVISION=ec4f8c885b4f125b88ad11726f84cb2b665c4b75` を前に付けると、直す前の scripts で回り、新しい試験は落ちます（AC2 の試験だけは、今のまま残る動きなので通ります）。
    
    ## AC ごとの確かめ方（どれも `evidence.md` の行。確かめた版は aac7b47ea4cfae877aa1824eb38732a89582f1cc）
    
    1. 案A で取り直さない: `StatusTest::test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `CoverageTest::test_binding_and_verifying_keep_results_after_ticket_metadata_changes`。`demo/`・ほかのチケット・`tickets/done/` の下のどれを変えても、suite-pass を書き直すと PDH-close-ticket になり、`ready` は exit 0。coverage の verify は通り、bind は結果を変えなかった。直す前の版では落ちた。
    2. 今までどおり無効にする: `StatusTest::test_evidence_still_depends_on_existing_ticket_tests_and_product`。このチケットの `tests/` の既存ファイルか `app.txt` を変えると validated files differ。`docs/known-limits.md` だけなら無効にしない。直す前の版でも通った（今のまま残る動き）。さらに、deferred のあいだに製品を直して coverage の結果が古いままなら止まることを `StatusTest::test_deferred_coverage_only_allows_omitting_the_deferred_mapping` で見た。
    3. suite-pass と approval は変えない: AC1 の試験の前半。suite-pass は status と ready で無効、approval は status で聞き直しになった。`tickets/ignore.md` だけなら無効にしない。
    4. deferred で verify を通る: `StatusTest::test_deferred_evidence_requires_a_cost_and_nonempty_revision`、`StatusTest::test_deferred_coverage_only_allows_omitting_the_deferred_mapping`、NextTest の流れの試験。費用が空なら止まり、SHA は照合しない。`- [ ]` の checklist と対応の無い AC が残っても反例の番に進み、`next` が読み手2人と全体試験を同じ回に起こした。
    5. 書き換えまで完了承認と close に進めない: `StatusTest::test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks` と NextTest の流れの試験。SHA が今の版で checklist と coverage が通っても `ready` は exit 1。status と next は `step=PDH-check-readiness waiting=agent` で AC と費用を挙げた。
    6. issue の (1)(2) の流れ: `NextTest::test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`。直したあとはほかの AC の証拠だけを求められ、読み手と全体試験のあとに deferred の書き換えを求められた。書き換えたあとは、worker の記録が増えないまま PDH-close-ticket になった。
    7. 文書: `SkillTest::test_skill_explains_deferred_evidence`、`SkillTest::test_skill_describes_parallel_readers_and_suite`（8556 文字以下）、`UsageTest::test_deferred_evidence_in_scenarios_and_results`、証拠の番の `needs:`（AC4 の試験）。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1）は needs-fix を挙げた。最初の実装は、deferred のあいだ coverage の検査を丸ごと飛ばしていた。このため製品を直したあと、ほかの AC の古い coverage の結果で止まらなかった（AC2・AC6 に反する）。→ 直した（ffdb61f）。この場面を試験にし、直したあとの版で反例の行を ok にした。
    - 差分の読み手（review-3、修正の差分の1回目）は needs-fix を挙げた。上の直しが、対応が無くてよいのを deferred の AC だけにしていた（AC4 の「対応の無い AC があっても止まらない」に反する）。→ 直した（a6c7b9c）。対応の無い AC はどれでも止めず、対応を書いた試験の結果だけを照合する形にした。
    - 差分の読み手（review-2 は全体、review-4 は修正の差分の2回目）は指摘なし。修正の差分を読ませたのは2回で、上限の2回までに収まった。
    - 反例の読み手が AC の外として挙げた候補（観察の欄を `` `deferred:` 費用 `` とバッククォートで囲むと deferred と数えず、普通の証拠として通る）は直していない。直す前の版でも、`ready` は観察の欄の中身を見ず、どんな文でも通すため。下の起票の候補にした。
    
    ## 全体試験
    
    - `scripts/test-all.sh` は、suite-1（112e9ac）、suite-2（2656df9）、suite-3（d0b5dde。最後の製品の版）のどれも exit 0 で通った。log の最後の行は `test-all: all checks passed`。
    
    ## 起票の候補（起票はしていない）
    
    - `ready` が観察の欄の中身を見ない。`TODO:` の雛形のままの行や、バッククォートで囲んだ `deferred:` の行も、SHA が今の版なら証拠として通す（前からの動き）。
      - 頻度: まれ。`status` が雛形の行と `deferred:` の行で止めるので、`status` に従わずに close したときだけ起きる。
      - 1回の損失: 確かめていない AC があるまま閉じられる（Brief の許せない失敗）。
      - 見直す時期: Brief の許せない失敗に触れるので、まれでも起票を勧める。
      - 直し方の候補: `ready` も `TODO:` の行と、`deferred:` を含む観察の欄を止める。
    
    ## 未確認のこと
    
    - 実際の課金 API と人の操作の確認では動かしていません。読み手と全体試験は試験の stand-in の engine で回しました（本物の読み手と全体試験は、このチケット自身の流れで3回ずつ動いています）。
    - `work/` の下に置く旧形式のチケットでの案A の扱いは試していません。
    
    ## 依頼と返し方
    
    候補版 a19c9943801e9e1530664b315b9171409e29203d を閉じてよいかを答えてください。閉じると、下に `request open` が足す known-limits の2行（案A と案B の制約）を受け入れたことになります。
    
    - `Q2=1`（推奨）: この版で閉じてよい。7件の AC を、それぞれ直す前の版で落ちる試験（AC2 は今のまま残る動きの試験）で確かめ、全体試験も通ったため。
    - `Q2=2`: 差し戻す。直してほしい点（AC と理由）を書いてください。その AC の担当のステップに戻ります。
    
    返事を受けたら approval を記録します。close は監督から close の番と手順を受け取ってから行います。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。このチケットの `scope.md` と `tests/` は従来の規則で照合する（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても以前の証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    - `deferred:` の費用欄は空欄かどうかだけを調べる（12/09 の Q631、GitHub issue 182） / PM が安い確認も後回しにすると、その AC の違反に気づくのが読み手と全体試験のあとになる / 取り直すたび費用か人の時間がかかる確認だけに使う / 安い確認を後回しにして読み手や全体試験をやり直した事例が1件出たら、後回しにする条件を見直す / `scripts/pdh_status.py` の PDH-verify-behavior / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `a19c9943801e9e1530664b315b9171409e29203d`。初回合意の版 `ec4f8c885b4f125b88ad11726f84cb2b665c4b75`。
    - 全体試験を通した版（`suite-pass`）`d0b5dde1baffc911c8fa2ad9fbaa488fce288568`。その版から候補版までに変わったファイルは `tickets/261209-011551-costly-evidence-after-review/evidence.md`、`tickets/261209-011551-costly-evidence-after-review/progress.md`、`tickets/261209-011551-costly-evidence-after-review/suite-pass`、`tickets/261209-011551-costly-evidence-after-review/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q2 cancelled | human | 2026-12-09T03:17:08Z | PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 a19c9943801e9e1530664b315b9171409e29203d で閉じてよいかを決めてください。
    監督（team-lead）が SKILL.md の1文の言い換えで決まりの絞る強さが落ちていると指摘し、直すよう求めたため。製品が変わるので、直したあとの版で完了承認を聞き直す

## Q3 open | human | 2026-12-09T03:19:52Z#reread-limit | PDH（GitHub issue 182）: 監督の指摘で SKILL.md の1文を直した（415ac01）。修正の差分を読ませる回数が上限の2回に達しているので、この直しを差分の読み手にもう1回読ませてよいかを決めてください。
    PDH（GitHub issue 182）: 監督の指摘で SKILL.md の1文を直した（415ac01）。修正の差分を読ませる回数が上限の2回に達しているので、この直しを差分の読み手にもう1回読ませてよいかを決めてください。
    
    ## 何が起きたか
    
    - 監督が、文字数の上限（8556 文字）に収めるための言い換えの1つを指摘しました。「他の層や条件はそこでしか起きない失敗を試す」と言い換えたことで、広げてよい場合を絞る決まりが、何を試すかの説明に変わっていたためです。
    - implement-4（415ac01）で、`skills/pdh/SKILL.md` の PDH-verify-behavior の節の4か所を置き換えました。
      - 「他の層や条件へは、そこでしか起きない失敗があるときだけ広げる。」に戻しました。
      - 増えた文字は、同じ節のほかの3か所を意味を変えずに詰めて収めました。
        - worktree での参照先を括弧に入れた。
        - 「所要時間」を「時間」にした。
        - 「完了承認には」を「完了承認に」にした。
      - ファイルは 8556 文字ちょうどで、`SkillTest` の4件は通りました。
    - 製品が最後に読ませた版（d0b5dde）から変わったので、今の製品を読んだ差分の読み手の記録が要ります。ところが、修正の差分を読ませる回数はもう上限の2回に達しています（review-3 と review-4）。
    - 最後の読み手 review-4 に残っている指摘はありません。
    
    ## 選択肢
    
    - `Q3=1`（推奨）: もう1回だけ、修正の差分（d0b5dde から。SKILL.md の6行）を読ませる。変わったのは文書の4か所だけで、読む量が小さく、今の製品を読んだ記録を残せるため。読み手が指摘を出したら、もう一度聞きます。
    - `Q3=2`: 読ませずに差し戻す。直してほしい点を書いてください。

## Q3 closed | human | 2026-12-09T03:20:32Z@bda1b2d0d2715aceb2db93ccf8adeb02ae178c36 | PDH（GitHub issue 182）: 監督の指摘で SKILL.md の1文を直した（415ac01）。修正の差分を読ませる回数が上限の2回に達しているので、この直しを差分の読み手にもう1回読ませてよいかを決めてください。
    Q3=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: (1) 読み直す差分は SKILL.md の6行（415ac01）だけで、監督が指示した直しから来たもので、範囲を広げない。(2) AGENTS.md の、読み直しの輪の上限に達したら人に聞くか known-limits に書くかの決まりに対し、今の製品を読んだ diff-review の記録を残すほうが、Brief の許せない失敗（確かめていない変更で閉じる）を防ぐ。読み手1人分の費用は小さい。(3) 指摘が出たら、もう一度監督に知らせる。

## Q4 open | human | 2026-12-09T03:48:15Z#approval | PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 3e8ae494470b9bab72957d7d47abd2fc01234600 で閉じてよいかを決めてください。
    PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 3e8ae494470b9bab72957d7d47abd2fc01234600 で閉じてよいかを決めてください。
    
    ## このチケットで達成したこと
    
    対象: PDH を入れた製品で、coding agent（PM）に会話か GitHub の bot で作業させる人。会話でも bot でも、`status`・`next`・`ready`（close）の動きは同じです。
    
    1. **高い確認を最後に1回だけ取れる（案B）。** 課金 API や人の操作のように取り直すたびに費用がかかる確認は、`evidence.md` の AC の行の観察の欄に `deferred: <かかる費用>` と書けます。その AC の証拠は後で取るものとして verify を通り、`next` が反例・差分の読み手と全体試験を起こします。読み手の指摘で製品を直しても、`deferred:` の行は取り直しを求められません（ほかの AC の証拠は今までどおり取り直します）。読み手と全体試験がそろうと、PDH-check-readiness が `deferred:` の行の AC と費用を挙げて、今の版の証拠に書き換えるよう求めます。書き換えは記録だけの commit なので、読み手と全体試験は起こし直しません。`deferred:` の行が残っているあいだは、完了承認の番に進まず、`ready`（close）も失敗します。issue の (1) と (2) にあたります。
    2. **`tickets/` の下の製品でない差分で証拠を無効にしない（案A）。** チケットの `demo/` や、ほかのチケット・`tickets/done/` の下だけを変えた版では、AC ごとの証拠・反例・差分レビュー・coverage の結果を取り直しません。このチケットの `tests/` の既存ファイルと `tickets/` の外のファイルを変えたときは、今までどおり無効になります。全体試験の記録 `suite-pass` と完了承認は今までどおり無効になります。issue の (3) にあたります。
    3. **書き方を文書に書いた。** `skills/pdh/SKILL.md` の PDH-verify-behavior、`USAGE.md` の「シナリオと実行結果」、証拠の番の `needs:` に、使う場面・費用を書くこと・書き換えるまで完了承認に進めないことを書きました。SKILL.md は試験が求める上限の 8556 文字に収めるため、同じ節のほかの文を短く言い換えています。言い換えの1つ（他の層や条件へ広げてよい場合を絞る決まり）は、監督の指摘で絞る形に戻しました（415ac01）。ほかの言い換えは意味を変えていないと、PM と監督が前後を比べて判断しました。
    
    結果を左右する試験の開始条件: gate の試験は、使い捨ての製品 repo に PDH を置き（`tools/test-shared-gate.sh` と同じ配置）、合意・製品の変更・証拠・反例・差分レビュー・suite-pass までそろえたチケットから始めます。読み手と全体試験は試験の stand-in の engine で回しました。実際の課金 API や人の操作では試していません。
    
    ## 利用者が確かめる方法
    
    - 準備: 候補版の worktree（ブランチ `features/261209-011551-costly-evidence-after-review`）。
    - 操作: `bash tickets/261209-011551-costly-evidence-after-review/tests/gate-junit.sh <JUnit の出力先の絶対パス> test_pdh_status.NextTest.test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`。ほかの AC の試験名は下の表にあります。
    - 成功の見え方: 試験が通り、JUnit に failure が無いこと。`GATE_SCRIPTS_REVISION=ec4f8c885b4f125b88ad11726f84cb2b665c4b75` を前に付けると、直す前の scripts で回り、新しい試験は落ちます（AC2 の試験だけは、今のまま残る動きなので通ります）。
    
    ## AC ごとの確かめ方（どれも `evidence.md` の行。確かめた版は be1d56defe579035a3fff1128546caa7746ae357）
    
    1. 案A で取り直さない: `StatusTest::test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `CoverageTest::test_binding_and_verifying_keep_results_after_ticket_metadata_changes`。`demo/`・ほかのチケット・`tickets/done/` の下のどれを変えても、suite-pass を書き直すと PDH-close-ticket になり、`ready` は exit 0。coverage の verify は通り、bind は結果を変えなかった。直す前の版では落ちた。
    2. 今までどおり無効にする: `StatusTest::test_evidence_still_depends_on_existing_ticket_tests_and_product`。このチケットの `tests/` の既存ファイルか `app.txt` を変えると validated files differ。`docs/known-limits.md` だけなら無効にしない。直す前の版でも通った（今のまま残る動き）。さらに、deferred のあいだに製品を直して coverage の結果が古いままなら止まることを `StatusTest::test_deferred_coverage_only_allows_omitting_the_deferred_mapping` で見た。
    3. suite-pass と approval は変えない: AC1 の試験の前半。suite-pass は status と ready で無効、approval は status で聞き直しになった。`tickets/ignore.md` だけなら無効にしない。
    4. deferred で verify を通る: `StatusTest::test_deferred_evidence_requires_a_cost_and_nonempty_revision`、`StatusTest::test_deferred_coverage_only_allows_omitting_the_deferred_mapping`、NextTest の流れの試験。費用が空なら止まり、SHA は照合しない。`- [ ]` の checklist と対応の無い AC が残っても反例の番に進み、`next` が読み手2人と全体試験を同じ回に起こした。
    5. 書き換えまで完了承認と close に進めない: `StatusTest::test_ready_rejects_deferred_evidence_with_current_sha_and_passing_checks` と NextTest の流れの試験。SHA が今の版で checklist と coverage が通っても `ready` は exit 1。status と next は `step=PDH-check-readiness waiting=agent` で AC と費用を挙げた。
    6. issue の (1)(2) の流れ: `NextTest::test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`。直したあとはほかの AC の証拠だけを求められ、読み手と全体試験のあとに deferred の書き換えを求められた。書き換えたあとは、worker の記録が増えないまま PDH-close-ticket になった。
    7. 文書: `SkillTest::test_skill_explains_deferred_evidence`、`SkillTest::test_skill_describes_parallel_readers_and_suite`（8556 文字以下）、`UsageTest::test_deferred_evidence_in_scenarios_and_results`、証拠の番の `needs:`（AC4 の試験）。
    
    ## レビューの指摘と扱い
    
    - 反例の読み手（review-1）は needs-fix を挙げた。最初の実装は、deferred のあいだ coverage の検査を丸ごと飛ばしていた。このため製品を直したあと、ほかの AC の古い coverage の結果で止まらなかった（AC2・AC6 に反する）。→ 直した（ffdb61f）。この場面を試験にし、直したあとの版で反例の行を ok にした。
    - 差分の読み手（review-3、修正の差分の1回目）は needs-fix を挙げた。上の直しが、対応が無くてよいのを deferred の AC だけにしていた（AC4 の「対応の無い AC があっても止まらない」に反する）。→ 直した（a6c7b9c）。対応の無い AC はどれでも止めず、対応を書いた試験の結果だけを照合する形にした。
    - 差分の読み手（review-2 は全体、review-4 は修正の差分の2回目）は指摘なし。
    - 監督が SKILL.md の言い換えの1つを指摘した（広げてよい場合を絞る決まりが、何を試すかの説明に変わっていた）。→ 直した（415ac01）。修正の差分を読ませる回数が上限の2回に達していたので Q3 で聞き、監督が依頼者に代わって Q3=1（もう1回読ませる）を選んだ。review-5 は指摘なし。
    - 前に開いた完了承認の依頼 Q2 は、この直しで製品が変わったので取り下げた。
    - 反例の読み手が AC の外として挙げた候補（観察の欄を `` `deferred:` 費用 `` とバッククォートで囲むと deferred と数えず、普通の証拠として通る）は直していない。直す前の版でも、`ready` は観察の欄の中身を見ず、どんな文でも通すため。下の起票の候補にした。
    
    ## 全体試験
    
    - `scripts/test-all.sh` は、suite-1（112e9ac）、suite-2（2656df9）、suite-3（d0b5dde）、suite-4（0f949c5。最後の製品の版）のどれも exit 0 で通った。log の最後の行は `test-all: all checks passed`。
    
    ## 起票の候補（起票はしていない）
    
    - `ready` が観察の欄の中身を見ない。`TODO:` の雛形のままの行や、バッククォートで囲んだ `deferred:` の行も、SHA が今の版なら証拠として通す（前からの動き）。
      - 頻度: まれ。`status` が雛形の行と `deferred:` の行で止めるので、`status` に従わずに close したときだけ起きる。
      - 1回の損失: 確かめていない AC があるまま閉じられる（Brief の許せない失敗）。
      - 見直す時期: Brief の許せない失敗に触れるので、まれでも起票を勧める。
      - 直し方の候補: `ready` も `TODO:` の行と、`deferred:` を含む観察の欄を止める。
    
    ## 未確認のこと
    
    - 実際の課金 API と人の操作の確認では動かしていません。読み手と全体試験は試験の stand-in の engine で回しました（本物の読み手と全体試験は、このチケット自身の流れで動いています）。
    - `work/` の下に置く旧形式のチケットでの案A の扱いは試していません。
    
    ## 依頼と返し方
    
    候補版 3e8ae494470b9bab72957d7d47abd2fc01234600 を閉じてよいかを答えてください。閉じると、下に `request open` が足す known-limits の2行（案A と案B の制約）を受け入れたことになります。
    
    - `Q4=1`（推奨）: この版で閉じてよい。7件の AC を、それぞれ直す前の版で落ちる試験（AC2 は今のまま残る動きの試験）で確かめ、全体試験も通ったため。
    - `Q4=2`: 差し戻す。直してほしい点（AC と理由）を書いてください。その AC の担当のステップに戻ります。
    
    返事を受けたら approval を記録します。close は監督から close の番と手順を受け取ってから行います。
    
    ## 合意のあとに known-limits に足した行
    閉じてよいと答えると、下の行の制約を受け入れたことになります。
    - 製品コードや通常の試験が `tickets/` の付随ファイルを読む場合、そのファイルだけを変えても AC の証拠・反例・差分レビュー・coverage の結果を取り直さない。このチケットの `scope.md` と `tests/` は従来の規則で照合する（12/09 の Q631、GitHub issue 182） / 付随ファイルの変更で結果が変わっても以前の証拠が通る / 製品や通常の試験が読むファイルは `tickets/` の外に置く / 付随ファイルを読む製品で証拠の取り直しが必要になった事例が1件出たら、照合対象の指定方法を見直す / `scripts/pdh.py` の `check_revision` / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_ticket_metadata_keeps_evidence_but_invalidates_suite_and_approval` と `tests/gate/test_pdh_coverage.py` の `test_binding_and_verifying_keep_results_after_ticket_metadata_changes`
    - `deferred:` の費用欄は空欄かどうかだけを調べる（12/09 の Q631、GitHub issue 182） / PM が安い確認も後回しにすると、その AC の違反に気づくのが読み手と全体試験のあとになる / 取り直すたび費用か人の時間がかかる確認だけに使う / 安い確認を後回しにして読み手や全体試験をやり直した事例が1件出たら、後回しにする条件を見直す / `scripts/pdh_status.py` の PDH-verify-behavior / 見張り: `tests/gate/test_pdh_status.py` の `test_constraint_deferred_evidence_is_requested_after_reviews_and_suite`
    
    ## 機械で確かめたこと
    `pdh.py request open` が記録から書いた内容です。
    - 候補版 `3e8ae494470b9bab72957d7d47abd2fc01234600`。初回合意の版 `ec4f8c885b4f125b88ad11726f84cb2b665c4b75`。
    - 全体試験を通した版（`suite-pass`）`0f949c570775ab3082a4261e60d1aab059422b4e`。その版から候補版までに変わったファイルは `tickets/261209-011551-costly-evidence-after-review/evidence.md`、`tickets/261209-011551-costly-evidence-after-review/progress.md`、`tickets/261209-011551-costly-evidence-after-review/suite-pass`、`tickets/261209-011551-costly-evidence-after-review/workers.json`。
    - 候補版で `pdh.py ready` の検査が通りました（閉じたほかのチケットの検査を除く）。
    - 機械では確かめていないことは、AC を満たすかどうかと、チケットの試験が初回合意の版で落ちるかどうかです。

## Q4 closed | human | 2026-12-09T04:35:02Z@6f8d6e3747c2353aee86bf6166934a8d1fdee80c | PDH（GitHub issue 182）: 高い確認の証拠を読み手と全体試験のあとに取れるようにし、`tickets/` の下の製品でない差分で証拠を無効にしない直しを、候補版 3e8ae494470b9bab72957d7d47abd2fc01234600 で閉じてよいかを決めてください。
    Q653=1（原文: １）。依頼者の答え。承認する。known-limits の2行（tickets/ の下の付随ファイルを製品が読む場合に証拠を取り直さない行と、deferred: の費用欄は空欄かどうかだけを調べる行）も受け入れる。

