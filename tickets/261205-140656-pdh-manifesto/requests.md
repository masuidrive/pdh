## Q1 open | human | 2026-12-05T14:19:41Z#human-agreement | PDH #125（PDH 宣言）: 宣言のファイルの名前と置き場所を決めてください。
    PDH #125（PDH 宣言）: 宣言のファイルの名前と置き場所を決めてください。
    
    **背景と理由**　作者は 12/05 に、PDH 宣言を SKILL.md とは別のファイルに書き、全員（PM、worker、読み手、PDH を入れた製品で作業する agent と人、pdh 自身を作る agent と人）が読むと決めました。ファイルの名前と置き場所はまだ決まっていません。配布元の repo で追跡するファイルは、インストーラーがそのまま製品の `pdh/` の下に置きます（例: ルートの `product-brief.md` は、製品では `pdh/product-brief.md`）。どこに置いても、インストーラーを変えずに製品へ届きます。SKILL.md（`skills/pdh/SKILL.md`）からは、どの案でも相対リンクで指せます。
    
    1. **配布元のルートに `MANIFESTO.md` を置く（製品では `pdh/MANIFESTO.md`）(推奨)**。宣言は全員が最初に読む共通の決まりなので、PM の手順の置き場所（`skills/pdh/`）や開発の文書の置き場所（`docs/`）ではなく、Brief（`product-brief.md`）や `README.md` と同じ一番上に置き、人も agent もすぐ見つけられるようにします。名前はアジャイル宣言の原題（Manifesto for Agile Software Development）にならい、ルートの `README.md`・`AGENTS.md` と同じく大文字にします。
    
    2. **`docs/manifesto.md` に置く（製品では `pdh/docs/manifesto.md`）**。`docs/` には今 `known-limits.md` だけがあります。一番上のファイルは増えませんが、開発の文書の一つに見えます。
    
    3. **`skills/pdh/MANIFESTO.md` に置く（製品では `pdh/skills/pdh/MANIFESTO.md`。`.claude/skills/pdh/` からも開ける）**。スキルと一緒に置かれますが、SKILL.md を読む PM のための文書に見えます。
    
    **返し方**　`Q130=1` のように番号で返してください。別の名前や場所にするなら、それを書いてください。答えで、AC の1つ目と、AC の中のファイルの道筋が決まります。
    
    （記録の番号と会話の番号は違う。依頼者との会話では Q130 と呼ぶ）

