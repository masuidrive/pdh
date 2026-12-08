# 経過

調べた main は 7420faa。issue 102 の本文は監督が書いたもので、依頼者の言葉ではない。依頼者の決まり「simpleにするのは行数とかの話じゃないよ」に沿って、分ける理由を行数ではなく issue の「影響」（ステップを足したり条件を変えたりするとき、どこを直せばよいかが分かりにくい）に置き、分けるとその影響が減るかを調べた。

## 今の pdh_status.py

- 1,377 行。中身: 調べるチケットを決める所（`locate`・`started_tickets`・`worktrees`・`unlocated`・`elsewhere`）、記録を読む所（`progress_lines`・`labelled`・`initial_agreement`・`evidence_entries`・`recorded`・`requests`・`settled`・`brief_diff_lines`）、流れ図の順に最初に欠けた記録を探す `inspect`（968〜1231 行、264 行）、worker の記録から番を決める所（`recorded_workers`・`failing_workers`・`reread_limit`）、PM に返す文面（`forms`・`move`・`human_turn`・`approval_needs`・`approval_sections`・`evidence_lines`・`main`）。
- `inspect` は 24 か所で `Unmet(step, waiting, missing, action, key)` を投げ、「何が欠けているか」と「次に何をするか」の文をその場で組み立てる。判定と文面は今も1つの関数に入っている。
- 読み込む所: `pdh.py`（`status`・`evidence-lines` の入口）、`pdh_next.py`（約20の名前）、`pdh_request.py`（`locate`・`judge`・`run_ready`・`approval_sections`・`brief_diff_lines` など）、`pdh_worker.py`（`locate`・`elsewhere`・`initial_agreement`・`uncommitted_work`・`stopped_work` など）。Stop hook は `pdh.py status` を別のプロセスで実行して出力を読むだけで、モジュールは読み込まない。

## 実際の変更で、issue の3つの部分にまたがったか

12/07〜12/08 に pdh_status.py を変えたチケットの commit 14件（d7c6455〜4a5b3fa。その前の3件は PR の時代の大きな変更なので数えない）で、変わった行を含む関数・定数（今の pdh_status.py に無い名前は除く）を issue の3つの部分（R: 記録の読み取り、J: ステップの判定、O: 出力の組み立て）に振り分けた。数えたスクリプトは `tests/touched_parts.py`（`python3 tests/touched_parts.py <repo> <commit>…`。振り分けの表はスクリプトの中にある）。

| commit | チケット | 部分 | 変わった関数 | 同じ commit で変えたほかの Python のスクリプト |
| --- | --- | --- | --- | --- |
| d7c6455 | 261206-134200-check-against-ac-after-agreement | J・O | `inspect`・`forms` | `pdh_next.py` |
| 68ca1b1 | 261206-161232-suite-runs-once-per-tree | J・O | `recorded_workers`・`forms` | `pdh.py`・`pdh_next.py`・`pdh_worker.py` |
| 09660c8 | 261207-010350-pm-writes-final-report | J・O | `inspect`・`human_turn`・`forms`・`approval_needs`・`main` | `pdh_next.py`・`pdh_worker.py`・`pdh-stop-hook.py` |
| 55cdf91 | 261207-014424-brief-rules | O・R | `forms`・`brief_diff_lines` | `pdh_next.py`・`pdh_request.py` |
| 33ef06b | 261207-021659-file-issue-skill | O | `forms` | なし |
| 7c83a2e | 261207-120844-pm-chooses-what-rules-decide | J・O | `inspect`・`forms` | `pdh.py` |
| 4a1e02c | 261207-143547-request-tag-action | J | `human_turn` | `pdh_request.py`・`pdh-stop-hook.py` |
| 0be9a05 | 261207-231030-ac-range-closed-before-agreement | J・O | `inspect`・`examine`・`human_turn`・`forms` | `pdh.py`・`pdh_next.py` |
| 75923a7 | 261207-230952-no-needless-reagreement | J・R | `inspect`・`agreement_sha_problem` | `pdh.py`・`pdh_next.py` |
| 540dc8d | 261208-005850-reader-bugs-filed-at-step | J・O | `inspect`・`forms`・`approval_needs` | `pdh.py` |
| 3e94142 | 261208-040318-parallel-base-conflict-own-diff | J・O | `inspect`・`reread_limit`・`approval_needs` | `pdh.py`・`pdh_next.py` |
| 97f038f | 261208-040609-approval-request-facts-and-marks | J・O・R | `inspect`・`examine`・`judge`・`run_ready`・`forms`・`approval_needs`・`approval_sections`・`known_limits_place`・`known_limits_paths` | `pdh.py`・`pdh_request.py` |
| 309ba70 | 261208-065653-limits-only-and-open-request-status | J・O | `human_turn`・`forms` | なし |
| 4a5b3fa | 261208-070119-readers-and-suite-start-together | J | `inspect`・`examine`・`failing_workers`・`check_suite_pass`・`check_suite_revision` | `pdh_next.py`・`pdh_worker.py` |

- 2つか3つの部分にまたがった: 11件。1つの部分で済んだ: 3件（33ef06b、4a1e02c、4a5b3fa）。issue のとおりに分けていたら、11件は2つか3つのファイルを直すことになる（今は pdh_status.py の1つ）。
- 振り分けで迷う `human_turn`（番を決め、文面も組み立てる）を O に数えても、2つ以上の部分にまたがるのは10件（309ba70 が O だけになる）。
- `inspect` が変わったのは9件、`forms` は10件、両方が同じ commit で変わったのは6件。
- 12件は、同じ commit で `pdh_next.py`（8件）や `pdh.py`（7件）など、ほかの Python のスクリプトも変えている。pdh_status.py のほかに Python のスクリプトを変えなかったのは2件（33ef06b、309ba70）。
- 並行している GitHub issue 165 のチケットの変更（main...features/261208-144046-approval-answer-then-record-edit）も、`human_turn`（J）と `settled`（R）の2つの部分にまたがる。

## どこを直すかが分かりにくい元: `key` で分かれる所

`inspect` は欠けた記録ごとに `key`（`scope`・`agreement-shape`・`open-ac-range`・`ac-records`・`human-agreement`・`checklist`・`records`・`product`・`evidence`・`checks`・`counterexample`・`diff-review`・`reread-limit`・`reread-allowed`・`suite`・`ready`・`approval`・`approval-shape`・`close`。`examine` が `start` を、`judge` が `worker`・`stuck` を足す）を付ける。ステップを足したり、ステップが待つものを変えたりすると、この `key` で分かれる所を直す。

- `scripts/pdh_status.py` の7つの関数: `evidence_lines`（どの節の雛形を出すか）、`human_turn`（`REFLECT` の表、取り下げた依頼を見る番、`open-ac-range` では依頼を見ない）、`forms`（`needs:` の文面）、`move`（1行目の `next=`）、`examine`（start の前でも返す番、`open-ac-range` では worker を見ない）、`judge`（`NEEDS_ROLE` の表と `ac-records` の特別扱い。続けて失敗した worker を数える役割）、`main`（`approval` のときの文面）。
- `scripts/pdh_next.py` の5つの関数: `suite_turn`、`diff_turn`、`post_evidence`、`advance`（`REVIEW_TURNS`・`AFTER_BUILD` の表、順序を外した起動を断る番、番ごとの動き）、`main`。
- `scripts/pdh_request.py` の1つの関数: `write_opening`（`approval` の節、`human-agreement` の Brief の差分）。
- 165 のチケットは `settled` に `key == "approval"` の分かれを1つ足している。
- issue のとおりに分けても、この13か所はそのまま残り、置き場が3つのファイルから5つのファイルに増える。
- 14件のうち、`key` で分かれる所を2か所以上直したのは3件: 0be9a05（`open-ac-range` を足し、`examine` の2か所・`human_turn`・`pdh_next.py` の `main` を直した）、75923a7（`agreement-shape` の扱いで `pdh_next.py` の `suite_turn`・`advance` を直した）、4a5b3fa（`REVIEW_TURNS` の表を作り、`pdh_next.py` の5つの関数を直した）。残りの11件は、`inspect` の条件か `forms` の文面だけの変更か、`key` の所を1か所だけ直した変更。

## 試験

- `tests/gate/test_pdh_status.py` は 4,387 行、173 件。クラスは `SkillTest`・`StatusTest`・`RequestTest`・`ApprovalRequestTest`・`NextTest` で、コマンドごとに分かれている。
- 試験は、試験用の repo で `pdh.py status`・`next`・`request` を別のプロセスで実行し、出力と終了コードを見る（`Fixture.pdh` が `subprocess.run`）。中のモジュールを直接読み込むのは、`open_with_fault` の1か所（`pdh_status.judge` と `pdh_status.subprocess.run` を差し替える）だけ。ソースを分けても試験の広さは変わらない。
- 試験用の repo に写すファイルの一覧が3か所ある（`tests/gate/test_pdh_status.py` の `Fixture.setUp`、`tests/gate/test_pdh_worker.py` の `WorkerTest.setUp`、`tests/gate/test_pdh_ticket.py` の `make_base`）。新しいモジュールのファイルを足すと、この一覧にも足さないと、試験用の repo で import が失敗する。「今の試験がそのまま通る」は、この3か所の一覧を除いてしか言えない。
- `open_with_fault` は `pdh_status.judge` を差し替えて `pdh_request.main` を呼ぶ。`judge` を別のモジュールに移し、`pdh_request.py` がそちらを直接呼ぶと、差し替えが効かなくなる。
- PDH 自身の known-limits の10行（13・20・26・31・39・40・41・42・47・62 行目）が `scripts/pdh_status.py` やその関数（`inspect`・`reread`・`forms`）を対象のコードとして指している。関数を移すと書き直す。

## 決めたこと

- PM が選んだ: issue の本文の「約1,200行」は分ける理由にしない。依頼者の決まり「simpleにするのは行数とかの話じゃないよ」（監督が渡したもの）で決まる。
- PM が選んだ: 試験のファイルを分けることは問いの選択肢に入れない。issue のやることは記録の読み取り・判定・出力を分けることで、試験のファイルを分けることは入っていない（PRINCIPLES.md の3「AC に要る以上のコードを書かず」）。試験は CLI を通すので、ソースの分け方と切り離して後から決められる。
- PM が選んだ: `github-bot/` は変えない。依頼者の決まり「coding botは触らなくていい」で決まる。
- 依頼者に聞く: issue のとおり分けるか、`key` で分かれる所を1つの表に集めるか、分けずに閉じるか（会話の Q540＝記録の Q1）。issue のとおりに分けても issue の影響が減らないことは数えて分かったが、どの形を選ぶか（または何もしないか）は、Brief・PRINCIPLES.md・AGENTS.md・依頼者の決まりで1つに決まらない。会話に出す形はチケットの `tmp/Q540.md`。
- AC はまだ書かない。PM の推奨は「分けずに閉じる」で、その場合は製品を変えない。依頼者が分けるか表に集める形を選んだら、その形の AC を書き、`ac-check`・`ac-read` を経て合意を聞く。

## 利用者が判断すること

- 依頼者は、pdh_status.py を issue のとおりに分けるか、`key` で分かれる所を1つの表に集めるか、分けずに閉じるかを選ぶ。判断に響く失敗は、直す場所が減らない形に費用を払うこと（Brief の許せない失敗「AC に要る以上のコードを書かれる」）と、並行している GitHub issue 165・171 の直し（人に要らない聞き直しをさせない。Brief の費用の行）が、移した関数の所でぶつかって遅れること。
- request | Q1 | open | human | PDH GitHub issue 102（pdh_status.py を振る舞いを変えずに分ける）: issue のとおり3つに分けるか、別の形にするか、分けずに閉じるかを決めてください。
- 依頼 Q1 は、会話の Q540 にあたる。会話に出す形はチケットの `tmp/Q540.md`
- request | Q1 | closed | Q540=1（依頼者が会話で答えた。原文: 540=1）
