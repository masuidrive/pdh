---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "verify-coverage.sh を引数が足りないときに使い方を出し、全体試験の構文の確かめを消した .sh で落とさず、check-links.py を読めない .md で traceback を出さずに1行で知らせる（GitHub issue 146・147・148）"
created_at: "2026-12-08T04:01:20Z"
started_at: 2026-12-08T04:22:20Z # Do not modify manually
closed_at: 2026-12-08T06:27:00Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# verify-coverage.sh の使い方、消した .sh での構文の確かめ、check-links.py の読めない .md

[完了条件](scope.md)

## 解決したいこと（GitHub #146・#147・#148）

2026-12-07 に GitHub #141 のチケットで、AC の外として起票の候補にした3つ。依頼者は 12/08 に、この3つを1つのまとまりとして始めると決めた。3つとも、道具が、原因の分かりにくい落ち方をする小さな誤り。

- GitHub #146: `checks/verify-coverage.sh`（導入すると `pdh/checks/verify-coverage.sh`）を引数なしで打つと、使い方を出さずに `$1: unbound variable` で終了コード 1 で終わる。打った人は、打ち方の誤りかチェックの不合格かを見分けられない。本来は、同じ checks/ の `ticket-name.sh`・`verify-checklist.sh`（GitHub #141 で直した）と同じく、使い方の1行を標準エラーに出して終了コード 2 で終わる。
- GitHub #147: 配布元で、追跡している .sh を消すか名前を変えて、まだ index に載せていないときに `bash scripts/test-all.sh` を回すと、最後の構文の確かめで `bash: <パス>: No such file or directory`（終了コード 127）を出して全体試験（約 12〜18 分）が落ちる。本来は、GitHub #141 で直した check-links.py と同じく、作業ツリーに無いファイルは調べる対象から外し、消したことを index に載せたあとと同じ結果になる。
- GitHub #148: 配布元で、追跡している .md のパスに壊れたシンボリックリンクかディレクトリがあるときに `python3 tools/check-links.py` を打つと、FileNotFoundError か IsADirectoryError の traceback で落ちる。index に載せる前もあとも同じ。本来は、どのファイルを読めなかったかを1行で知らせる。

## 今のコードで分かったこと（main 45a1bd5 の使い捨ての clone で確かめた）

- `checks/verify-coverage.sh` は 4 行で `set -euo pipefail`、5 行で `PDH_PHASE` が `test` なら終了コード 0、6 行で `exec python3 -B pdh/scripts/pdh_coverage.py verify "$1" "$2"`。引数なしだと `line 6: $1: unbound variable`、引数1つだと `line 6: $2: unbound variable`、どちらも標準出力は空で終了コード 1。`PDH_PHASE=test` なら引数なしでも終了コード 0。引数を2つ渡すと `pdh_coverage.py verify` が動き、3つ目からは使わない。
- `pdh_coverage.py verify` は引数を2つ（`work`・`agreed`）取る。pdh が checks/ のスクリプトを呼ぶときは、いつもチケットのパスと合意の SHA の2つを渡す（`scripts/pdh.py` 384 行の `run_ticket_checks`、`scripts/pdh_status.py` 730 行の `run_check`）。
- 同じ checks/ の `ticket-name.sh` は引数の数が違うと `Usage: bash pdh/checks/ticket-name.sh TICKET [AGREED]`、`verify-checklist.sh` は引数が無いと `Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR` を標準エラーに出して終了コード 2。`verify-checklist.sh` は `PDH_PHASE` の行のあとで引数の数を見る。
- `tools/test-all.sh` の 22〜24 行は、`git ls-files -z --cached --others --exclude-standard -- '*.sh'` が挙げる .sh を1つずつ `bash -n` にかける（3 行の `set -euo pipefail` の下）。index に載っていて作業ツリーに無い .sh も `--cached` で一覧に入るので、`bash -n` が `No such file or directory`（終了コード 127）で落ちる。追跡している `tickets/done/261207-230603-links-skip-deleted-checklist-usage/tests/test-ticket-local.sh` を作業ツリーの外へ `mv` して 22〜25 行を回すと終了コード 127、`git add -- <パス>` で消したことを index に載せてから回すと `test-all: all checks passed` で終了コード 0。そのパスに壊れたシンボリックリンクを置くと `No such file or directory`（127）、ディレクトリを置くと `is a directory`（126）で、どちらもパスを書いた1行で落ちる（index の状態によらない、前からの動き）。
- 同じ repo の `tools/fast-checks.sh` 300〜310 行は、同じ `git ls-files` の一覧から `[[ -f "$file" ]]` で通常のファイルだけを残している。`tools/check-links.py` 98 行（GitHub #141）は `os.path.lexists` で作業ツリーのそのパスに何も無いものだけを外す。
- `tools/check-links.py` は一覧の各 .md を `links()`（80 行）の `read_text` で読み、リンクの `#` が指す見出しを調べるときは `anchors_of()`（102〜105 行）から `headings()`（62 行）の `read_text` で読む。どちらも誤りを受け止めない。どこからもリンクされていない `tickets/done/261207-143547-request-tag-action/requests.md` を壊れたシンボリックリンクに替えると、index に載せる前も `git add` のあとも FileNotFoundError の traceback で終了コード 1。ディレクトリに替えると IsADirectoryError の traceback。読む権限を外すと PermissionError、自分を指すシンボリックリンクにすると OSError（Too many levels of symbolic links）の traceback。どれも Python の OSError の仲間。`USAGE.md` をディレクトリに替えると、一覧の USAGE.md を読む所（`links()`）で IsADirectoryError の traceback。USAGE.md の見出しを指すリンク（`pdh/skills/pdh/SKILL.md` 63 行の `../../USAGE.md#実装中にacを見直すとき` など）は `anchors_of()` で同じファイルを読むので、`links()` だけを直しても traceback が残る。
- 切れたリンクがあるときの今の出力は、標準エラーに `check-links: <リンク元>:<行>: link target does not exist: <リンク先>` か `... anchor not found: ...` の行、標準出力は空、終了コード 1（123〜141 行）。切れたリンクが無ければ標準出力に `check-links: <数> files, all intra-repo links resolve`、終了コード 0（142〜143 行）。

## この issue の範囲（監督から受けたもの）

- 直すのは上の3つの起きることだけ。直す形は issue の「本来は」に書いた形（GitHub #146 は使い方の1行と終了コード 2、#147 は作業ツリーに無いファイルを外す、#148 は読めなかったファイルを1行で知らせる）。依頼者はそれ以上を決めていない。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行している GitHub #159・#156・#150 と #152・#153 のチケットは、主に `scripts/pdh_status.py` と `scripts/pdh.py` を変える。このチケットは `checks/verify-coverage.sh`・`tools/test-all.sh`・`tools/check-links.py` とその試験を変えるので、重ならない見込み。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント「レビューをやり直す」）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
