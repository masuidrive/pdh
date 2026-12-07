## 完了条件

- pdh の repo で、index に載っているのに作業ツリーのそのパスに何も無い .md ファイル（追跡している .md を消すか `mv` で名前を変えて、まだ index に載せていないもの）があるときに `python3 tools/check-links.py` を打つと、traceback を出さずに、そのファイルを調べる対象から外して残りのファイルを調べる。標準出力・標準エラー・終了コードは、同じ作業ツリーでそのファイルを消したことを index に載せたあとに打ったときと同じになる（そのファイルを指すリンクがあれば、今までどおり `check-links: <リンク元>:<行>: link target does not exist: <リンク先>` の行を出して終了コード 1、切れたリンクが1つも無ければ `check-links: <数> files, all intra-repo links resolve` を出して終了コード 0）。
- このチケットの版の PDH を入れた製品のルートで、`bash pdh/checks/verify-checklist.sh` を引数なしで打つと、`$1: unbound variable` を出さずに、標準出力には何も出さず、標準エラーに `Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` の1行を出して終了コード 2 で終わる（`pdh/checks/ticket-name.sh` を引数なしで打ったときと同じ形）。環境変数 `PDH_PHASE` が `test` のときは、今までどおり何もせず終了コード 0 で終わる。引数を1つ以上渡したときの動きは変えない。
