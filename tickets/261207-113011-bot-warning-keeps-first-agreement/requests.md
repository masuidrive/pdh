## Q1 open | human | 2026-12-07T11:35:29Z#human-agreement | Q1. PDH #133（GitHub の bot の警告と、push を断る文から `first-agreement` の語が抜け、`command not found` が出る）: 完了条件（AC）に合意してください。
    Q1. PDH #133（GitHub の bot の警告と、push を断る文から `first-agreement` の語が抜け、`command not found` が出る）: 完了条件（AC）に合意してください。
    
    **背景と理由**
    
    - 起きていること: 全体試験（`bash scripts/test-all.sh`）は通るのに、出力に `first-agreement: command not found` が2行出ます。bot が「完了条件（`scope.md`）を push する前に `first-agreement` を記録したチケット」を見つけたときの警告の文からも、`first-agreement` の語が抜けます。
    - 原因（main 4c6eb24 で、使い捨ての repo で再現しました）: 2か所で、`first-agreement` を囲んだバッククォートを bash がコマンドとして実行しています。
      1. `github-bot/.github/coding-bot/run-action.sh` の、push 前の hook を置く所（引用符なしの heredoc）。hook を置くたびにエラーが出て、hook が push を断るときの取り消し方の文が「新しい commit で取り消してから（ の行を消す、…」になります。全体試験に出る2行はこれです。bot は PDH の repo の run ごとにこの hook を置くので、Actions の log には警告の場面に限らず毎回出ると見込みます（コードを読んだ推定です。Actions は動かしていません）。issue の本文の「まれ」より多くなります。
      2. `github-bot/pdh-hooks.sh` の gate の違反の文（二重引用符の中）。文が「完了条件の合意: <チケット名> に  を記録していますが、…」になり、Issue の最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節と、push を断ったときに agent が読む出力の両方に、そのまま出ます。今の試験は文の先頭しか見ていないので、通ってしまいます。
    - 入ったのは 12/04 の d353fff（#107、記録の印を ASCII にした変更）です。
    - 会話を引き継がない読み手に AC を読ませ、指摘を受けて1つ目の AC を書き直しました（最終レポートでは先頭に付く `- ` のあとの文で判定すること、`command not found` を出さない先）。
    
    **このチケットで誰が何をできるようになるか**
    
    - bot に任せている人が、Issue の ⚠ の節で、どの記録が先走ったか（`first-agreement`）を読んで、取り消すか認めるかを決められます。
    - bot の agent が、push を断られたときに消す行の名前を読めます。
    - 全体試験を読む人が、通っているのにエラーの行を見なくなります。
    
    **AC（全文）**
    
    - GitHub の bot が、`scope.md` をその run より前に push しないまま `first-agreement` を記録したチケットを見つけたとき、違反の文が「完了条件の合意: <チケット名> に `first-agreement` を記録していますが、」（`first-agreement` の前後の ` を含む）で始まる。これは、push を断ったときに agent に返す出力の行と、Issue に出す最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節の行（先頭に付く `- ` のあとの文）の両方で成り立つ。そのとき bot のスクリプトは、push のときの出力にも Actions の log（stderr）にも `command not found` の行を出さない。
    - GitHub の bot が run の初めに push 前の hook を置くとき、`command not found` の行を出さない。置いた hook が push を断るときの取り消し方の文に「`first-agreement` の行を消す」（前後の ` を含む）が入る。
    - `bash scripts/test-all.sh` の出力に `first-agreement: command not found` の行が出ない。
    
    **今回やらないこと**（決まりで PM が選びました。起票の候補として完了の報告に並べます）
    
    - 同じ型の、別の所の誤り: `run-action.sh` の879行目の `blocker`（毎 run で `blocker: command not found` が出て、agent に渡す `<environment>` の文から語が抜ける。9月から）と、`tools/smoke-github-bot.sh` の4か所（本物の GitHub で手で回す smoke の出力から語が抜ける。全体試験には入っていない）。この issue で起きていることを直すのには要らないためです。
    - 同じ型を防ぐ検査（shellcheck など）を足すこと。
    - bot を導入済みの製品への反映。インストーラーは `.github/` を書き換えないので、製品は今までどおり `github-bot/INSTALL.md` の「5. 更新」の手順で置き直します。完了の報告でそう伝えます。
    
    **確かめられなかった前提**
    
    - 実際の GitHub Actions での動きと、Issue での見え方（push しないため）。Actions の log に毎回出るというのは、コードを読んだ推定です。
    - 全体試験そのものは 4c6eb24 では回していません。その中の bot の試験（`tools/test-distributed-scripts.sh`）で2行が出ることを再現しました。2aa3a50 で2回出たのは issue の本文によります。
    
    **選んでください**
    
    - Q1=1（推奨）この AC で合意する。理由: 人が完了条件を見ないまま合意が記録された run を、取り消すか認めるかを決めるための警告（Brief の許せない失敗「合意していない AC で作られる」を防ぐ所）の文を、意図どおりに戻せます。直すのは、この issue で起きていることに要る2か所だけです（Brief の許せない失敗「AC に要る以上のコードを書かれる」）。
    - Q1=2 直してほしい点がある（直す点を書いてください）。
    
    返事のあと: 1 なら、返事を記録して `./ticket.sh start` し、実装に進みます。2 なら AC を直して、もう一度見せます。

## Q1 closed | human | 2026-12-07T11:39:53Z@b37e165fa1881e1cbe9fee2d9bbb3c2e1a96eb49 | Q1. PDH #133（GitHub の bot の警告と、push を断る文から `first-agreement` の語が抜け、`command not found` が出る）: 完了条件（AC）に合意してください。
    Q1（会話の Q240）=1: 監督が選んだ（依頼者の答えではない）。依頼者は 12/07 に『並行してできるならぜんぶやっといて』と言った。選んだ理由: AC は #133 の起きること（2か所のバッククォートが実行される）を直すのに要るものだけで、同じ型の別の所（run-action.sh の blocker、smoke の4か所）は起票の候補に回している（依頼者の決まり『この issue の起きることを直すのに要るものだけを AC に入れる』）

