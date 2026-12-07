## 利用場面の試験計画

### 合意の前に `ac-check`・`ac-read` の行を求める番の `needs:`（1つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture・NextTest と同じ作り方で、候補の `scripts/` を `pdh/scripts/` に入れたもの。チケットは起票して `scope.md` を commit した状態から始める）で、`ac-check` の行が無いとき、`ac-check` を書いて `ac-read` の読み手を起こす前、`next` が起こした ac-read-1 を `worker wait` で受け取ったあと、の3つの時点で `pdh.py status` と `pdh.py next` を打ち、`needs:` の行を見る。照合する事実: 合意済みの AC の文（AC に入れるのは依頼を果たすのに要る場面だけ、ほかは known-limits か起票の候補、どちらにしたかと決めた決まりを `ac-read` の行の処置の欄に書く、依頼者への問いにしない）と、前の版（656497f）の出力にある「合意を聞くときに依頼者に選んでもらう」。どれかの時点・どちらかのコマンドで「依頼者に選んでもらう」が出る、新しい文の要素が欠ける、出力の1行目・終了コード・`needs:` の行の数が前の版と変わる、のどれかなら失敗。
  basis: 51aa439（製品と試験は、b2f650f の中身に戻した 20ffac4 から同じ。反例の場面のための直しの連なりは Q2 で打ち消した）で、ac-check が無いとき（test_each_missing_record_comes_with_the_form_of_the_line_to_write の status と next）、読み手を起こす前（チケットの test_needs_before_reader の status）、ac-read-1 を受け取ったあと（test_agreement_gets_one_reader_and_then_waits_for_the_human の next と status）のどれでも、needs: の ac-read の行は新しい文で「依頼者に選んでもらう」は無い。出力の1行目（step・waiting・reason）と終了コードは同じ試験の advance と expect が前と同じ値で確かめ、needs: の行の数は上限7の試験で通った。直す前の 656497f の scripts では、3つの時点の試験が「依頼者に選んでもらう」で落ちた（coverage-results.json の old-version）

### 初回合意を聞く番に見せるもの（2つ目の AC）

- [x] 同じ製品で `ac-read` の行まで commit し、`status`（`next:` の行）と `next`（`needs:` の行）を打つ。続けて `first-agreement` の行を回答の欄なしで書いた製品と、行を2つ書いた製品で `pdh.py ready` を打ち、誤りの文を見る。照合する事実: 今の4つ（誰が何をできるようになるか・AC の全文・今回やらないこと・確かめられなかった前提）と、足す PM が決まりで選んだこと（`progress.md` の、`ac-read` の行の処置の欄と選んだことの行。AC に入れなかった読み手の場面の行き先）。3つの出力のどれかで、4つのどれかか足すものが欠ければ失敗。
  basis: test_agreement_gets_one_reader_and_then_waits_for_the_human の合意の番で、next の needs: と status の next: の両方に今の4つと「PM が決まりで選んだこと（progress.md の ac-read の行の処置の欄と、選んだことを書いた行。AC に入れなかった読み手の場面の行き先を含む）」が出た。test_first_agreement_requires_the_humans_answer の回答の欄が無い ready の誤りの文にも同じものが出た。行が2つのときの誤りの文は同じ文字列を使う（scripts/pdh.py の check_first_agreement は found だけを変えて同じ「次にすること」を返す）ので、試験は回答の欄が無いときで確かめた。直す前の版では3つとも落ちた
- [x] `first-agreement` の行の形と合意を数える検査が変わらないことを、今の試験（`tests/gate/test_pdh.py`・`tests/gate/test_pdh_status.py` の first-agreement と合意の番の試験）を候補と前の版（656497f）の両方の `scripts/` で回して見る。どちらかの版だけで落ちる、または `status` の waiting と step、`ready` の終了コードが2つの版で違えば失敗。
  basis: 合意の記録が無い・回答が空・回答の欄ができる前の形・ac-check と ac-read を数える検査・記録の要約が無いことの今の試験8件（coverage.tsv の C2 の auto の行）が、51aa439 と 656497f の両方の scripts で通った。status の step と waiting、ready の終了コードはこの試験が値で確かめていて、2つの版で同じ（coverage-results.json の old-version）

### SKILL.md の「質問と引き継ぎ」（3つ目の AC）

- [x] 候補の `skills/pdh/SKILL.md` の「質問と引き継ぎ」の、聞く必要があるかの項目を読み、答えを決める元（依頼・Brief・今の振る舞い・調べれば分かる事実・PDH 原則・`AGENTS.md`・記録（前の返事を含む））、聞かずに選ぶこと、選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書くこと、聞くのはそれでも答えが1つに決まらないときと本人しか知らない値や事情だけ、を照らす。照合する事実: 合意済みの AC の文と、SKILL.md の文字数（python3 で数える）と試験の上限 8,556。どれかの要素が無い、元の「決めたことと根拠を伝える」だけが残る、文字数が上限を超える、のどれかなら失敗。
  basis: 51aa439 の SKILL.md の項目は、答えを決める元（依頼・Brief・PDH 原則・`AGENTS.md`・記録（前の返事を含む）・今の振る舞い・調べれば分かる事実）、聞かずに選ぶ、選んだことと決めた決まり（ファイルと行）を `progress.md` に1行書く、聞くのはそれでも答えが1つに決まらないときと本人しか知らない値や事情だけ、を書き、「決めたことと根拠を伝える」は無い（test_skill_records_choices_when_the_rules_determine_the_answer）。文字数は 8,415 で上限 8,556 以下（test_skill_describes_evidence_and_counterexample_before_diff_review）。656497f の skills では項目の試験が落ちた

### 文書（4つ目の AC）

- [x] 候補の `scripts/README.md` の `ac-read` の行と `docs/known-limits.md` を読む。照合する事実: README に「依頼者が合意時に選ぶ」が無く、PM が選んで処置の欄に書くとある。known-limits に、今の 37 行目（`needs:` が依頼者に選んでもらうよう書くのは `ac-read` の行を書く番だけ）が無く、PM が聞いた問いと聞かずに選んだことが決まりで答えが決まるものかを pdh は調べない、という行が ` / ` で区切った6つの欄（何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り）である。どれかが違えば失敗。`git grep` で「依頼者に選んでもらう」「依頼者が合意時に選ぶ」を探し、tickets と `pdh/` のほかに残れば失敗。
  basis: チケットの tests/test_docs.py の3件が 51aa439 で通った。README の ac-read の行は PM が選んで処置の欄に書くと書き、「依頼者が合意時に選ぶ」は無い。known-limits の 37 行目は無く、問いが決まりで答えが決まるかを PDH は調べない、の行が6つの欄である。git grep は tickets・pdh/・tests のほかに見つけなかった（tests は、前の文が出ないことを確かめる試験が前の文を含むので除いた）。DOCS_REVISION=656497f では3件とも落ちた

### 試験が直しを確かめていること

- [x] 足した試験と直した試験を、前の版（656497f）の `scripts/`・`skills/`・文書で回し、1〜4つ目の AC を確かめる試験が落ちることを見る。前の版でも通る試験があれば、その試験はこのチケットの直しを確かめていないので失敗。
  basis: GATE_SCRIPTS_REVISION=656497f で、足した試験と直した試験の5件（subTest を含め9か所）と、チケットの test_needs_before_reader が落ちた。DOCS_REVISION=656497f で test_docs の3件が落ちた。前の版でも通ったのは今までどおりを確かめる試験だけ（coverage-results.json の old-version）

### 全体試験

- [-] 候補の版で `next` が起こす `scripts/test-all.sh` が通る。通らなければ失敗。
  basis: 全体試験は PDH-check-readiness で `pdh.py next` が最後の版で回し、`suite-pass` に記録する。このステップでは回さない

### 確かめられない前提

- [x] 確かめられない前提: PM（LLM）が、直したあとの文で実際に決まりで決まる問いを聞かなくなるかは、試験で確かめない（依頼者の決め方: LLM が動く所は保証できない）。Linux と GitHub の bot の run では回さない（push しないので CI は動かない）。macOS で確かめた結果だけを証拠にし、ほかは未確認と書く。
  basis: Linux と GitHub の bot の run では回していない。証拠はどれも macOS（Darwin 24.6.0）で取った。PM が直したあとの文で実際に決まりで決まる問いを聞かなくなるかは測っていない（docs/known-limits.md に足した行のとおり）。どちらも報告に未確認と書く
