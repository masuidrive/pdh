## 完了条件

- GitHub の bot が、`scope.md` をその run より前に push しないまま `first-agreement` を記録したチケットを見つけたとき、違反の文が「完了条件の合意: <チケット名> に `first-agreement` を記録していますが、」（`first-agreement` の前後の ` を含む）で始まる。これは、push を断ったときに agent に返す出力の行と、Issue に出す最終レポートの「⚠ 人の確認より先に進んだ記録があります」の節の行（先頭に付く `- ` のあとの文）の両方で成り立つ。そのとき bot のスクリプトは、push のときの出力にも Actions の log（stderr）にも `command not found` の行を出さない。
- GitHub の bot が run の初めに push 前の hook を置くとき、`command not found` の行を出さない。置いた hook が push を断るときの取り消し方の文に「`first-agreement` の行を消す」（前後の ` を含む）が入る。
- `bash scripts/test-all.sh` の出力に `first-agreement: command not found` の行が出ない。
