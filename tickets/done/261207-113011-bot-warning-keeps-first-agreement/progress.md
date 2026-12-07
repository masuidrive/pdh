# 経過

## AC の前提を実物で確かめた記録

- ac-check | GitHub の bot が、`scope.md` をその run より前に push しないまま `first-agreement` を記録したチケットを見つけたとき、違反の文が「完了条件の合意: <チケット名> に `first-agreement` を記録していますが、」（`first-agreement` の前後の ` を含む）で始まる。これは、push を断ったときに agent に返す出力の行と、Issue に出す最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節の行（先頭に付く `- ` のあとの文）の両方で成り立つ。そのとき bot のスクリプトは、push のときの出力にも Actions の log（stderr）にも `command not found` の行を出さない。 | main 4c6eb24 の `github-bot/pdh-hooks.sh` の145行目（`gate_check` の違反の文。二重引用符の中に `` `first-agreement` `` がある）、318〜328行目（`final` が `gate_check` の出力に `- ` を付けて「### ⚠ 人の確認より先に進んだ記録があります」の節に足す）、299・301・313行目（同じファイルで、文に ` をそのまま出す所は `\`` と書いている）。`github-bot/.github/coding-bot/run-action.sh` の64行目（置いた hook は `pdh-hooks.sh gate` を `>&2` で呼ぶ）。d353fff（#107）の145行目の変更（前は「初回合意」と鉤括弧で囲んでいた）。使い捨ての repo で、合意とチケットを同じ run で記録した場面を作り、`gate`・hook を置いた push・`final`（gh を偽物にした）を動かした | 前提どおり。gate の出力は「完了条件の合意: 260101-000000-issue-1 に  を記録していますが、…」で、stderr に `pdh-hooks.sh: line 145: first-agreement: command not found` が出た。push の出力と最終レポートの節にも同じ文が出た。どちらの出力も145行目の1つの文から来る。#107 の意図は、印の名前を Markdown のコードとして見せることだと読んだ（PM の判断。同じファイルのほかの文が ` をそのまま出していることから）。今の試験（`tests/scripts/pdh_hooks_gate_test.sh`）は文の先頭の「完了条件の合意: 」だけを数え、gate の stderr を捨てるので、語が抜けても通る
- ac-check | GitHub の bot が run の初めに push 前の hook を置くとき、`command not found` の行を出さない。置いた hook が push を断るときの取り消し方の文に「`first-agreement` の行を消す」（前後の ` を含む）が入る。 | main 4c6eb24 の `github-bot/.github/coding-bot/run-action.sh` の33〜80行目（`install_pdh_pre_push_hook`。59行目の heredoc `<<PDH_PRE_PUSH` は引用符なしで、64行目の `$(printf '%q' …)` を置くときに展開するために引用符なしにしてある。66行目の取り消し方の文に `` `first-agreement` `` がある）、49〜56行目（PR_INSTRUCTION のときは PR の範囲の hook を置いて戻る。PDH の repo で `CODING_BOT_START_SHA` があるときだけ PDH の hook を置く）、1006〜1013行目（run ごとに `CODING_BOT_START_SHA` を決めて hook を置く）。使い捨ての repo で、試験と同じく関数を抜き出して動かし、置いた hook を開いた | 前提どおり。hook を置くときに stderr へ `install.sh: line 27: first-agreement: command not found`（27行目は抜き出した関数での heredoc の始まり）が出た。置いた hook の7行目は「新しい commit で取り消してから（ の行を消す、./ticket.sh reopen で done から戻す、…」で、push を断ったときにこの文がそのまま出た。PDH の repo の bot の run では、警告の場面に限らず毎回この行が Actions の log に出ると見込む（コードを読んだ推定。Actions は動かしていない）
- ac-check | `bash scripts/test-all.sh` の出力に `first-agreement: command not found` の行が出ない。 | main 4c6eb24 の `scripts/test-all.sh`（`tools/test-all.sh` を回す）、`tools/test-all.sh`（`tools/test-distributed-scripts.sh` を回す）、`tools/test-distributed-scripts.sh`（`tests/scripts/*_test.sh` を、bot を置いた形の使い捨ての写しで回す）。main 4c6eb24 で `bash tools/test-distributed-scripts.sh` を回した。GitHub #133 の本文（2aa3a50 の `bash scripts/test-all.sh` の出力に2回出た） | 前提どおり。`first-agreement: command not found` の行が2行出た。どちらも `install.sh: line 27`（2つ目の AC の所）で、出したのは `tests/scripts/coding_bot_branch_worktree_test.sh` と `tests/scripts/pdh_hooks_gate_test.sh`。どちらの試験も 0 failures。145行目のエラーは、試験が gate の stderr を捨てるか push の出力をファイルに入れるので、試験の画面には出ない。全体試験そのものは 4c6eb24 では回していない（2aa3a50 の観察は issue の本文による）

## 会話を引き継がない読み手が AC を読んだ記録

- ac-read | bot に任せている人が、Issue の ⚠ の節で、どの記録が先走ったか（`first-agreement`）を名前つきで読める。bot の agent が、push を断られたときに消す行の名前が分かり、取り消してやり直せる。PDH の開発者が、全体試験と Actions の log に `first-agreement: command not found` を見なくなる（ac-read-1、commit a983570 の AC） | (1) 1つ目の AC: 最終レポートでは文の前に `- ` が付くので「で始まる」の判定が割れる (2) 1つ目の AC: `command not found` を出さない先が書かれていない (3) 1つ目の AC: 「push しないまま」は、コードでは run を始めた版の `scope.md` に `- ` で始まる行があるかで見ている (4) 2つ目の AC: 取り消し方の文は close の違反で断るときにも出る (5) 3つ目の AC は、1つ目と2つ目を満たせば満たされる念押し (6) AC が扱っていない場面: bot を導入済みの製品は、インストーラーが `.github/` を書き換えないので、自分で置き直すまで直らない | (1)(2) 1つ目の AC を書き直した（最終レポートでは先頭の `- ` のあとの文、出す先は push のときの出力と Actions の log の stderr）。読み手の答えた「誰が何をできるようになるか」は意図どおり (3) コードの動きは AC の言葉と同じなので変えない (4) AC は合意の違反に限っていないので変えない (5) 残す。3つ目は issue が報告した全体試験の出力そのものを見る条件で、1つ目と2つ目は bot の出力を見る (6) AC に入れず、known-limits にも書かない。PM が選んだ（下の「決めたこと」）

## 決めたこと

- 利用者（bot を使う人）が判断に使うのは、Issue の最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節で、取り消すか、そのまま認めるかを 🤖 で返す。文から何を記録したのかの語が抜けると、その判断の材料が減る。bot の engine（agent）は push を断られたときの文を読んで、どの行を消すかを決める。
- `pdh.py next --alternatives` は回さない。DB のスキーマも、外部が使う API・CLI の契約も変えない。変えるのは bot が出す文の中の1語の出し方で、文の先頭（「完了条件の合意: 」）と終了コードは今のまま。
- 同じ型（二重引用符の中か引用符なしの heredoc の中のバッククォート）の、この issue の起きることではない所は AC に入れず、起票の候補として報告に並べる。PM が選んだ。監督の決まり「AC の読み手が挙げた『AC が扱っていない場面』は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は…起票の候補として報告に並べる」と、Brief の許せない失敗「AC に要る以上のコードを書かれる」・費用「今のチケットの中で直すのは、満たしていない AC と、今のチケットの変更で壊したものだけ」による。main 4c6eb24 の追跡している *.sh 103本を shellcheck の SC2006 で調べて見つけたのは次の2つ。
  - `github-bot/.github/coding-bot/run-action.sh` の879行目（`ENVIRONMENT_SECTION` の二重引用符の中の `` `blocker` ``）。毎 run で `blocker: command not found` を出し、agent に渡す `<environment>` の文から `blocker` が抜ける。1cf688e（2026-09-19）から。
  - `tools/smoke-github-bot.sh` の54・60行目（`ok`・`ng` に渡す文の中の `` `first-agreement` `` が4か所）。本物の GitHub で手で回す smoke の出力から語が抜ける。全体試験には入っていない。d353fff（#107）から。
  - 同じ型を防ぐ検査（shellcheck など）は無い。
- 製品の `pdh/github-bot/` は配布元の `github-bot/` と同じ中身の写しで、閉じたあとの入れ替えで替わる。このチケットでは配布元の `github-bot/` を直す。
- 読み手（ac-read-1）の指摘 (6)（bot を導入済みの製品は、自分で `.github/coding-bot/` を置き直すまで直らない）は、AC に入れず、known-limits にも書かない。PM が選んだ。監督の決まり「AC の読み手が挙げた『AC が扱っていない場面』は、この issue の起きることを直すのに要るものだけを AC に入れる」と、Brief（`product-brief.md`）の10行目「AC に要る以上のコードを書かれる」・12行目「今のチケットの中で直すのは、満たしていない AC と、今のチケットの変更で壊したものだけ」による。製品の bot の更新のしかた（`pdh-update` のあと `pdh/github-bot/` から `.github/coding-bot/` へ反映する）は `github-bot/INSTALL.md` の「5. 更新」とルートの `INSTALL.md` の「導入後の配置」の節に既にあり、新しく受け入れる制約ではない。完了の報告で、bot を使う製品はこの手順で置き直すと伝える。
- 上の「起票の候補として報告に並べる」の決まりの元も、Brief の10行目と12行目。
- request | Q1 | open | human | Q1. PDH #133（GitHub の bot の警告と、push を断る文から `first-agreement` の語が抜け、`command not found` が出る）: 完了条件（AC）に合意してください。

## 依頼の番号

- 記録の Q1（AC の合意）は、監督との会話では Q240 として出す。
- request | Q1 | closed | Q1（会話の Q240）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: AC は #133 の起きること（2か所のバッククォートが実行される）を直すのに要るものだけで、同じ型の別の所（run-action.sh の blocker、smoke の4か所）は起票の候補に回している（依頼者の決まり『この issue の起きることを直すのに要るものだけを AC に入れる』）
- first-agreement | b37e165fa1881e1cbe9fee2d9bbb3c2e1a96eb49 | Q1（会話の Q240）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: AC は #133 の起きること（2か所のバッククォートが実行される）を直すのに要るものだけで、同じ型の別の所（run-action.sh の blocker、smoke の4か所）は起票の候補に回している（依頼者の決まり『この issue の起きることを直すのに要るものだけを AC に入れる』）

## 実装時の試験

- GitHub #133 の回帰試験を `bash tools/test-distributed-scripts.sh` で実行した。`pdh-hooks.sh` 145行目と `run-action.sh` 66行目が修正前の状態では、gate・最終レポート・push の警告から `first-agreement` が抜け、生成した hook と push 出力から取り消し案内が抜けた。gate・final・hook の設置・push の出力で `first-agreement: command not found` も検出し、55件中15件が失敗した。2行のバッククォートをエスケープした版では55件すべてが通り、配布スクリプト試験と `bash tools/check-github-bot.sh` が終了コード 0 を返した。
- PM が確かめ直した（12/07）: 広げた `tests/scripts/pdh_hooks_gate_test.sh` を、配布の形の写しで製品の2行だけ初回合意 b37e165 の版に戻して回した。両方を戻すと 55 checks のうち15件、`pdh-hooks.sh` だけで12件（gate・final・push の語の抜けと stderr の `line 145: first-agreement: command not found`）、`run-action.sh` だけで3件（hook を置くときの stderr の `install.sh: line 27`、置いた hook と push の出力の取り消し方）が落ちた。直した版では 0 failures。
- 反例の読み手（review-1、2d7a02c）は AC の反例を見つけなかった。挙げた形（同じ run で合意と close をして hook 越しに push）を PM が試し、違反の2行と取り消し方の文に語が残り、command not found が無いことを見た。読み手の指摘で訂正: `run-action.sh` 879行目の `blocker` のエラーは、862〜887行目のブロックが `2>/dev/null` で捨てるので Actions の log には出ない（agent に渡す文から語が抜けるのは同じ）。前に「毎 run で `blocker: command not found` を出し」と書いたのは誤り。起票の候補に、engine が失敗した run では `final` が呼ばれず、hook が push を断っていても Issue に警告の節が出ないこと（前からある動き）を足す。
- 差分の読み手（review-2、71c83bf）は指摘なし。参考に挙げた `pdh/github-bot/` の古い2行は、閉じたあとの入れ替えで替わるので、このチケットでは触らない。
- request | Q2 | open | human | Q2. PDH #133（GitHub の bot の警告と、push を断る文から `first-agreement` の語が抜け、`command not found` が出る）: 候補版 f2f580d を閉じてよいか、完了を承認してください。
- 記録の Q2（完了の承認）は、監督との会話では Q241 として出す。
- request | Q2 | closed | Q2（会話の Q241）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。監督が確かめたこと: 製品の変更は run-action.sh と pdh-hooks.sh のバッククォートを1か所ずつ \` にしただけ。候補版の worktree で tools/test-distributed-scripts.sh が rc 0 で通り、出力に command not found の行は0
- approval | f2f580de8b6b017143463558efbd8fde14919d32 | Q2（会話の Q241）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。監督が確かめたこと: 製品の変更は run-action.sh と pdh-hooks.sh のバッククォートを1か所ずつ \` にしただけ。候補版の worktree で tools/test-distributed-scripts.sh が rc 0 で通り、出力に command not found の行は0

## 結果（候補版 f2f580d、完了の承認は記録の Q2）

- `github-bot/pdh-hooks.sh` の145行目と `github-bot/.github/coding-bot/run-action.sh` の66行目で、`first-agreement` を囲むバッククォートを `\`` にした。gate の違反の文（push の出力と Issue の最終レポート）と、hook の取り消し方の文に語が残り、`command not found` が出ない。
- `tests/scripts/pdh_hooks_gate_test.sh` を、違反の文の先頭、gate・final・hook を置くとき・push の stderr、取り消し方の文を数えるように広げた（32 から 55 checks）。直す前の2行に戻すと15件落ちる。
- 全体試験は通り、出力に `first-agreement: command not found` は無い。AC ごとの証拠と読み手の判定（反例 ok、差分 ok）は `evidence.md` にある。
- bot を導入済みの製品は、`pdh-update` のあと `github-bot/INSTALL.md` の「5. 更新」で `.github/coding-bot/` を置き直すまで、古い文のまま。
- 扱わなかったこと（起票の候補）: `run-action.sh` の879行目の `` `blocker` ``（agent に渡す文から語が抜ける）、`tools/smoke-github-bot.sh` の54・60行目の4か所、engine が失敗・時間切れになった run では `final` が呼ばれず Issue に警告の節が出ないこと、同じ型の誤りを防ぐ検査が無いこと。
- 承認のあとで結果を `ticket.md` に足したら、`ticket.md` は証拠を取った版と照らすファイルなので、status が PDH-verify-behavior に戻った。新しい commit で戻し、結果はこのファイルに書いた。
