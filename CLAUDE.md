作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。

@AGENTS.md
製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。
