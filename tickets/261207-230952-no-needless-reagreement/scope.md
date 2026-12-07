## 完了条件

- このチケットの版の PDH を入れた製品で、チケットの `progress.md` に `first-agreement` の行が無いとき、`ac-check` の行が無い AC があるか `ac-read` の行が無ければ、`pdh.py status` と `pdh.py next` が返す `missing:` の行は「at the agreement」「合意した版」「再合意」のどれも含まず、`ac-check` の行が無い AC があればその原文を、無ければ `ac-read` の行が無いことを示す（GitHub issue 142 の1つ目）。
- このチケットの版の PDH を入れた製品で、チケットの `progress.md` に `first-agreement` の行が1つだけあり、その SHA が40桁か64桁の16進で、この repo の commit を指さないとき、HEAD の祖先でない commit を指すとき、またはチケットの `scope.md` を含まない commit を指すとき、`pdh.py status` と `pdh.py next` は agent の番を返し、`re-agreement` の行を記録することも人間（依頼者）に変更を選んでもらうことも案内せず、`first-agreement` の行の SHA を合意を聞いた版の完全な SHA に直して commit するよう案内する。`missing:` の行には、その SHA と、3つのどれに当たるかを出す（GitHub issue 142 の2つ目）。
