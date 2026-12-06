## 完了条件

- 配布元の repo のルートに PRINCIPLES.md があり、PDH を入れた製品では pdh/PRINCIPLES.md に同じ内容で置かれる。本文は、合意した commit の ticket.md の「原則の本文（案）」の引用から行頭の「> 」を除いたものと同じ。
- skills/pdh/SKILL.md（製品では pdh/skills/pdh/SKILL.md）の見出しのすぐ下に「全ては、Brief を最小のコストで実現するために作業する。」の1文と、PRINCIPLES.md へのリンクがある。
- PDH を新しく入れたときと新しいバージョンに入れ替えたとき、インストーラーが製品のルートの CLAUDE.md と AGENTS.md に「作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。」の1行を足す。この1行がすでにあれば足さず、ファイルが無ければ作り、片方がもう片方へのリンクならリンク先にだけ足し、製品が書いた行は1字も変えない。足したあとの install.py --check は変更予定が空になる。
- `pdh.py` が起こす実装の worker は製品のルートで、読み手は対象の commit の checkout で起動する。起動のコマンドに、CLAUDE.md・AGENTS.md を読ませない指定が無い。Claude と Codex の両方について試験がこれを確かめ、試験の説明に「製品の CLAUDE.md・AGENTS.md の1行を読ませるため」と書いてある。
- pdh の repo のルートの CLAUDE.md と AGENTS.md にも同じ1行があり、pdh/ をこのチケットの版で入れ直したあとの install.py --check は変更予定が空になる。README.md の冒頭の案内の行に PRINCIPLES.md へのリンクがある。
- pdh の repo の AGENTS.md の「配布元で開発するとき」に「LLM が動く所（PM、worker、読み手）を直すとき、走らせた1回の結果（ベンチを含む）は起きうる失敗の例として使い、決める理由にも先送りの理由にもしない。」の1行があり、同じ節の「事例が1件だけなら必須にせず、勧める形にする。」の文は無い。
