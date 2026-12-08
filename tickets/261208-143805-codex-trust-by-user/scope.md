## 完了条件

- PATH に `codex` があり、`CODEX_HOME` に一時のディレクトリを渡した環境で、このチケットの版の `install.py` で製品に PDH を導入し、続けて配布元の版を進めて更新しても（`--check` と適用のどちらも）、`install.py` は `codex` を起こさない。その `CODEX_HOME` の `config.toml` は、無ければ作られず、あれば中身が変わらない。出力に `codex` とタブで始まる行は出ない。
- `install.py` の出力（`--check` を含む）に `.codex/hooks.json` の `create` か `update` の行がある実行では、`.codex/hooks.json` の PDH の項目を足したか変えたことと、Codex を使うなら Codex の `/hooks` で信頼することを言う `note` の行が1行だけ出る。`.codex/hooks.json` の `create`・`update` の行が無い実行では、その行は出ない。
- `INSTALL.md` の Stop hook の節と `USAGE.md` に、Codex を PM にするときの手順として、最初に Codex を起動したときに project を信頼すること、Codex の `/hooks` で PDH の Stop hook を信頼すること、導入・更新の出力に2つ目の AC の `note` の行が出たら `/hooks` で信頼し直すこと、の3つが書かれている。`INSTALL.md` には、インストーラーが Codex の設定に信頼を書くという記述が残らない。
- `docs/known-limits.md` の、インストーラーが Codex の設定で project と PDH の Stop hook を信頼するとした行が、「インストーラーは信頼を書かない。利用者が project と PDH の Stop hook を信頼するまで、Codex は Stop hook を何も表示せずに飛ばす。回避は `INSTALL.md` の手順と導入の出力の `note` の行」という内容に書き直されている。あわせて、「Codex の worker が checkout で初めて動くと、Codex 自身が project の信頼の行を利用者の `~/.codex/config.toml` に足し、pdh は止めない。PM の Codex で先に project を信頼していれば行は増えない見込みで、確かめていない」という行が足されている。
