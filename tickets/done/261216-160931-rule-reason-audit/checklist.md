## 利用場面の試験計画
- [x] 網羅と欄の検査（AC 1〜4）: チケットの worktree で、版 `e0b90573` を `git show` で読む状態から、commit した `audit.tsv` に対して `./pdh/scripts/test-ticket-local.sh` を回す。照合する事実: 試験とは別に `git show e0b90573:<path>` を grep して数えた空行以外の行数（16ファイル 899 行、`pdh_worker.py` 51〜69 行の19行、`report-prompt.txt` の6行）と、試験が数えた対象の行数が同じ。失敗: 範囲に入らない行、一字一句でない引用・抜き書き、決まった値の外の欄、そのファイルを変えていない SHA、消さない3つの行の `keep` 以外が1件でも出る
  basis: 91a49cdd で test-ticket-local.sh が6件 ok、対象 924 行・未収録 0 行（試験と別に数えた 899＋19＋6 と同じ）。欄・引用・SHA・消さない3つも通った
- [x] 試験が抜けを見つけること（AC 1〜4）: チケットの tmp に `audit.tsv` を写し、行を1つ消したもの、引用を1字変えたもの、候補の SHA を別のファイルだけを変えた commit に替えたもの、流れ図の行を `delete-candidate` にしたものの4つで試験を回す。照合する事実: 4つとも試験が0でない終了値で終わり、壊した行を名指す。失敗: どれかが通る
  basis: 壊した写し4つ（行を消す、引用を1字変える、そのファイルを変えていない SHA、流れ図の行を候補にする）で、4つとも壊した行を名指して落ちた（最初に SHA の写しに選んだ 68ca1b10 は SKILL.md も変えていたので通った。e0b90573 に替えて落ちた）
- [x] 報告の件数と根拠（AC 5）: commit した `report.md` と `audit.tsv` で試験を回し、PM が候補から3件を選んで `git show` と `gh issue view` で根拠を開く。照合する事実: 4分類の件数が `audit.tsv` の判定の数と同じ。開いた commit と issue に report.md の書いたことがある。残りは差分の読み手がすべて開く。失敗: 件数が違う、根拠の commit・issue に書いたことが無い
  basis: 件数 2・5・3・7 が表と一致（test_report_counts）。PM が3件を開き、2件は報告どおり、README.md:204 の根拠の誤りを 6c64f011 で直した。残りは差分の読み手が照らす
- [x] 後から変わった対象（AC 6）: 完了承認の依頼を書く直前に、main で `git diff --stat e0b90573 main --` を対象の16ファイルと2つの指示文に回す。照合する事実: 出たファイルが report.md の「後から変わった対象」と同じ（出なければ「変わっていない」と書いてある）。失敗: 出たファイルが report.md に無い
  basis: main f604c153 で5ファイルが変わったと出て、report.md の節に同じ5ファイルと行番号のずれを書いた。承認の依頼の直前にもう一度回す
- [x] 決まりを変えない（AC 7）: チケットの worktree で `git diff --name-only main...HEAD` を回す。照合する事実: すべて `tickets/261216-160931-rule-reason-audit/` の下。失敗: ほかのパスが出る
  basis: `git diff --name-only main...HEAD` でチケットの外は0件
- [x] やり方の大きさ（AC 8）: `workers.json` の `implement` の記録を読む。照合する事実: 失敗して起こし直したもの以外の `implement` が1件で、開始から終了までが3時間以内（超えたら `requests.md` に PM の問いがある）。失敗: 2件以上か、3時間を超えて問いが無い
  basis: implement-1 の1件、約10分
- [x] 仮定: 実装の worker（Codex）の中から `gh issue view` で masuidrive/pdh の閉じた issue を読める。worker の依頼で最初に `gh issue view 114` を回させ、読めなければ結果に書かせて PM が issue の本文を渡す
  basis: implement-1 の stderr.txt（128〜131 行）で `gh issue view 114 --repo masuidrive/pdh` が succeeded in 924ms、題と CLOSED を読めた。Codex の worker からも gh が使えた
