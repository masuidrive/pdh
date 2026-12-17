---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AC の「変わるファイル」と「直す前の版」を動く起点で書くと、main が進んだり取り込んだりしたときに確かめが崩れ、AC の書き直しと再合意が要る（GitHub issue 236）"
created_at: "2026-12-17T07:54:49Z"
started_at: 2026-12-17T08:02:33Z # Do not modify manually
closed_at: null   # Do not modify manually
canceled_at: null # Do not modify manually
---

# AC の比べる起点を、ベースのブランチを取り込んでも崩れない形で書くよう、合意の前に PM に示す

GitHub issue 236（本文は監督が書いたもので、依頼者の言葉ではない）: チケットの AC の「変わるファイル」と「直す前の版では試験が落ち、直した版では通る」を、`main` のような動く起点で書くと、作業中にほかのチケットが閉じて main が進んだときに確かめが崩れ、AC の書き直しと合意の取り直しが要る。12/16 に配布元で並行して進めた約20枚のうち少なくとも3回起きた。issue は直し方の候補として、`checks/` か `ready` が数える形と、`skills/pdh/SKILL.md` と `skills/pdh/references/` に2行足す形を挙げている。

依頼者の言葉は「バグチケは全部進めて」「全部進めて」（監督が渡した）。

## 調べたこと（12/17、合意の前）

- 3回の元の AC の書き方（記録から）: 3回とも、AC は地の文で、バッククォートの git のコマンドではなかった。
  - 261215-231053-plain-strings-in-tests の AC 4「初回合意の版から閉じる版までの差分で…」: main を取り込むと main 側の 11 ファイルが差分に入った（再合意 1回目）。同じチケットの AC 3 は、直す前の版の `pdh_status.py` だけを閉じる版に入れると、取り込んだ `scripts/pdh.py` と合わずに落ちた（再合意 2回目。固定の版 d939965c を土台にした）。
  - 261216-034101-stop-hook-template-patch-backtick（issue 217）の AC 4「初回合意の版から閉じる版までの差分で…」: 合意の前の AC の読み手のあとで、監督の指示により `git diff main...HEAD` に直した（638e7f65）。
  - 261216-042855-accepted-preamble-told（issue 221）: main を取り込んだあと、チケットの試験の直す前の版（初回合意の版）で `pdh.py` だけを差し替えると、取り込んだ `pdh_status.py` と合わずに status が落ちたので、初回合意の版の scripts・checks・skills を組にして置く形に直した。
- このことから、崩れる原因は名前が動くことだけではない。初回合意の版のような固定の SHA でも、そこからの差分（2つの版を直に比べる差分）は取り込んだ変更を含み、古い版のファイルを1つだけ取り込んだ版に差し替えると合わない。崩れないのは、分かれ目からの差分（`git diff main...HEAD`）と、固定の SHA の版をファイルの組で使う形。
- 再現（使い捨ての repo、12/17）: main から枝を作って a.txt を変え、main で b.txt を変えて枝に取り込むと、`git diff --name-only <初回合意の版>..HEAD` は a.txt と b.txt、`git diff --name-only main...HEAD` は a.txt だけ。さらに main で c.txt を足して取り込まないと、`git diff --name-only main HEAD` は a.txt と c.txt、`main...HEAD` は a.txt だけ。
- 今の配布元: `skills/pdh/SKILL.md`、`skills/pdh/references/`、`scripts/pdh_status.py`、`scripts/pdh.py`、`USAGE.md` に、比べる起点の決まりは無い（`...HEAD`、分かれ目、共通の祖先で探して 0 件）。
- 数える形の見込み: 全 114 の `scope.md` の AC の行で、バッククォートの git のコマンド（diff・log・show・checkout・switch・stash・restore・worktree）は 29 件が `git diff main...HEAD`。2つの版を直に比べる形は 4 件で、4 件とも「変わるファイル」の確かめではなく、製品の振る舞いや文書の例を書いたもの（例: 261216-054620 の AC 1 が引いた INSTALL.md の `git diff --no-relative --name-only <始めの HEAD> HEAD …`、261207-124351 の AC 1 の「`git diff <base> <head>` は今までどおり使える」）。3回の元の AC はどれもバッククォートの git のコマンドではない。git のコマンドを数える検査は、3回のどれも止めず、この 4 件を止める。
- `skills/pdh/SKILL.md` は 8,642 文字で、`tests/gate/test_pdh_status.py` の `test_skill_describes_parallel_readers_and_suite` の上限 8,642 にちょうど達している。issue 251・252 のチケットも SKILL.md を変える。
- `pdh.py status` と `pdh.py next` は、合意の前に AC の記録を求める回に、`scripts/pdh_status.py` の `forms` が返す行を `needs:` の行で出す（`ac-check` と `ac-read` の行の形、欄の中に ` | ` を書かないこと、DB や外部の契約を変えるときの `--alternatives`）。PM が AC を実物で確かめて書き直す回で、合意の前なので AC を直しても再合意は要らない。

[完了条件](scope.md)
