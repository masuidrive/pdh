## 利用場面の試験計画

### 合意の前に `など` の AC を PM に返す（1つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh_status.py` の Fixture と同じ作り方で、候補の `scripts/` を `pdh/scripts/` に入れたもの。チケットは起票して AC を書いたところから始める）で、AC の行のバッククォートの外に `など` がある `scope.md` を、(a) `ac-check` の行なし、(b) `ac-check` の行あり `ac-read` の行なし、(c) `ac-check` と `ac-read` の行あり、の3つの記録で commit し、それぞれで `status` と `next` を打つ。照合する事実: 1行目が `step=PDH-agree-scope waiting=agent`（終了コード 0）、`missing:` に `など` を含む AC の行がすべて入る（2行のときは2行とも）、`status` の `next:` と `next` の `needs:` に「`など` を消す」「全部書くか入る形を決める条件を書く」「そのまま引く部分はバッククォートで囲む」「commit する」が入る、(b) の `next` のあとに `workers.json` と `tmp/workers/` に `ac-read` の worker が無い。`waiting=human`（終了コード 10）か、読み手が起きていたら失敗。
  basis: 4ce04ad で test_pdh_status.NextTest の test_open_ac_ranges_are_reported_before_the_reader_or_human_is_asked が通った（3つの記録とも status と next が waiting=agent・終了コード 0、missing: に2行、直し方の4つ、workers.json と tmp/workers 無し）。coverage-results.json の C1
- [x] 同じ作り方で、`など` がバッククォートの中にだけある AC の行（`` `名前などを確かめる` と出る `` の形）と、バッククォートが奇数個で最後の1つの後ろに `など` がある AC の行を、(c) の記録で commit し、`status` を打つ。照合する事実: 前者は前の版（main 6375771 の scripts）と同じ `waiting=human`、後者は `waiting=agent`（組にならない最後のバッククォートの後ろは調べる）。前者が止まるか、後者が通れば失敗。
  basis: 同じ試験で、バッククォートの中だけの `名前など` と `日付など` の行は missing: に入らず、開いた行を消したあと waiting=human（終了コード 10）。奇数個のバッククォートの後ろに など がある行（`名前など` と `時刻などを表示する）は missing: に入った
- [x] `など` の無い AC で、(a)・(b)・(c) の記録のそれぞれで、候補と前の版（6375771 の scripts）の `status` と `next` の1行目を比べる（`next` の (b) は読み手の CLI を偽物にした今の試験の作り方で）。照合する事実: 1行目が2つの版で同じ。違えば失敗。
  basis: 4ce04ad で test_ticket.TicketTest の test_closed_ac_keeps_the_first_lines_from_the_former_version が通った（など の無い AC と、バッククォートの中にだけある AC の両方で、3つの記録の status と next の1行目と終了コードが 6375771 の scripts と同じ。ac-check ありの next は偽の CLI の読み手を起こして受け取った）
- [x] 前の版（6375771 の scripts）で、この節の1行目の試験を回し、落ちる（`waiting=human` を返す）ことを見る。前の版でも通れば、試験がこのチケットの直しを確かめていないので失敗。
  basis: 4ce04ad で test_former_version_reproduces_the_open_ac_failure が通った: 6375771 の scripts で、この節の1行目の試験が waiting=human で落ち、など の AC と ac-check・ac-read の行で status と next が終了コード 10 と waiting=human を返した

### 合意した版の `など` を ready が止め、前の版の合意は変えない（2つ目の AC）

- [x] 使い捨ての製品（`tests/gate/test_pdh.py` の GateTest か、`test_pdh_status.py` の Fixture の作り方）で、候補の gate で初回合意を記録したあと、(a) 合意した版の `scope.md` に `など` がある、(b) 合意した版には無く、`re-agreement` の行が指す再合意の版の `scope.md` に `など` がある、の2つで `ready` と `status` を打つ。照合する事実: `ready` が 0 以外で、出力にその AC の行がある。`status` の1行目が `step=PDH-agree-scope waiting=agent`、`missing:` にその AC の行がある。`ready` が 0 か、`status` がほかのステップや人の番を返したら失敗。
  basis: 4ce04ad で test_pdh_status.StatusTest の test_open_ac_range_stops_status_and_ready_at_the_agreed_scope が通った（合意した版に など、再合意の版にだけ など、の2つとも ready が 0 以外でその AC の行を出し、status が PDH-agree-scope waiting=agent と missing: にその行）
- [x] 初回合意の commit の `pdh/scripts/pdh.py` を前の版（6375771）のものにして（合意したあとに候補に入れ替えた製品と同じ形）、合意した版の `scope.md` に `など` がある記録で、`status`・`next`・`ready` を候補と前の版の scripts の両方で打つ。照合する事実: 3つのコマンドの1行目・終了コード（`ready` は終了コードと止めた理由）が2つの版で同じ。候補だけが止まれば失敗。
  basis: 4ce04ad で test_agreement_made_with_the_former_version_keeps_status_next_and_ready が通った（6375771 の gate で初回合意し候補の scripts に入れ替えたチケットで、status・next・ready の1行目と終了コードが 6375771 の scripts と同じ。ready は 0）

### 読み手の指摘で書き直すときの案内（3つ目の AC）

- [x] 1つ目の節の作り方で、`など` の無い AC に、(a) `ac-check` の行なしで `status` と `next`、(b) `ac-check` の行ありで `next` が読み手（偽の CLI）を起こし、`worker wait` で受け取ったあとの `next`（`read-used`）を打つ。照合する事実: どちらも `ac-read` の行の形を示す `needs:` の行に「読み手の指摘で AC の範囲を書き直すときも、依頼を果たすのに要るものだけを AC に挙げる」があり、今の句（`assert_ac_read_needs` が確かめる5つ）も残る。句が無いか、今の句が消えていたら失敗。
  basis: 4ce04ad で test_each_missing_record_comes_with_the_form_of_the_line_to_write（ac-check の行が欠けている回の status と next）と test_agreement_gets_one_reader_and_then_waits_for_the_human（読み手を受け取ったあとの next の read-used と status）が通り、どちらも assert_ac_read_needs が足した句と今の5つの句を確かめた

### Brief の書き方の決まり（4つ目と5つ目の AC）

- [x] 候補と初回合意（c4e28fd）の差分で、`skills/pdh/references/brief.md` は9行だけが「Brief を作るときは許せない失敗・許せる失敗・費用・外部制約も書く。」に変わり、ルートの `product-brief.md`・`skills/pdh/SKILL.md`・写しの `pdh/` が変わっていないことを `git diff` で見る。ほかの行か、これらのファイルが変わっていたら失敗。
  basis: 4ce04ad で test_ticket.TicketTest の test_brief_changes_only_the_agreed_line が通った（brief.md は c4e28fd の9行だけが新しい文、product-brief.md・SKILL.md・pdh/ は差分なし）。SkillTest も通った
- [x] 使い捨ての場所で、候補を `install.py` で新しく入れた製品と、6375771 を入れてから候補に入れ替えた製品を作る（codex を PATH から外し、`env -u OPENAI_API_KEY` で動かす）。照合する事実: `pdh/skills/pdh/references/brief.md`、`.claude/skills/pdh/references/brief.md`、`.agents/skills/pdh/references/brief.md` が新しい文を持ち、古い文を持たない。入れ替えのあとの2回目の `install.py --check` が「PDH already up to date」。古い文が残るか、2回目の `--check` に予定が出たら失敗。動かしたあと `~/.codex/config.toml` の sha256 が `efec553b52d9d343` で始まることを照らす。
  basis: 4ce04ad で test_install_and_update_deliver_the_new_brief_guide が通った（新しく入れた製品と 6375771 から入れ替えた製品の3か所の brief.md が新しい文だけ、2回目の --check が PDH already up to date）。インストーラーは codex を PATH から外し OPENAI_API_KEY を外して動かした。そのあとの ~/.codex/config.toml の sha256 は efec553b52d9d343 で始まり、変わっていない
