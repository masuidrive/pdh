## 完了条件

- 配布元の repo のルートに MANIFESTO.md があり、PDH を入れた製品では pdh/MANIFESTO.md に同じ内容で置かれる。本文は、合意した commit の ticket.md の「宣言の本文（案）」の引用から行頭の「> 」を除いたものと同じ。
- skills/pdh/SKILL.md（製品では pdh/skills/pdh/SKILL.md）の見出しのすぐ下に「全ては、Brief を最小のコストで実現するために作業する。」の1文と、MANIFESTO.md へのリンクがある。
- PDH を新しく入れたときと新しいバージョンに入れ替えたとき、インストーラーが製品のルートの CLAUDE.md と AGENTS.md に「作業の前に、製品のルートにある product-brief.md（Brief）と pdh/MANIFESTO.md（PDH 宣言）を読む。」の1行を足す。この1行がすでにあれば足さず、ファイルが無ければ作り、片方がもう片方へのリンクならリンク先にだけ足し、製品が書いた行は1字も変えない。足したあとの install.py --check は変更予定が空になる。
- PDH を入れた製品で起動した Claude Code と Codex CLI の会話（PM、pdh.py next が起こす実装の worker と読み手）に、ファイルやコマンドを使わずに作業の前に読むファイルを聞くと、product-brief.md と pdh/MANIFESTO.md を答え、その会話の記録（Claude の stream-json、Codex の標準エラー）にファイルを開く操作が無い。
- pdh の repo のルートの CLAUDE.md と AGENTS.md にも同じ1行があり、pdh/ をこのチケットの版で入れ直したあとの install.py --check は変更予定が空になる。README.md の冒頭の案内の行に MANIFESTO.md へのリンクがある。
- pdh の repo の AGENTS.md の「配布元で開発するとき」に「LLM が動く所（PM、worker、読み手）を直すとき、走らせた1回の結果（ベンチを含む）は起きうる失敗の例として使い、決める理由にも先送りの理由にもしない。」の1行があり、同じ節の「事例が1件だけなら必須にせず、勧める形にする。」の文は無い。
