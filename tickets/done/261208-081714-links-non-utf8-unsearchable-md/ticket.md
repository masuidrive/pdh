---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "check-links.py を、UTF-8 として読めない .md と、検索の権限の無いディレクトリの中の .md でも、ほかの読めない .md と同じ cannot read の1行で知らせて終了コード 1 で終わらせる（GitHub issue 163・164）"
created_at: "2026-12-08T08:17:14Z"
started_at: 2026-12-08T08:27:08Z # Do not modify manually
closed_at: 2026-12-08T10:12:53Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# check-links.py の、UTF-8 として読めない .md と、検索の権限の無いディレクトリの中の .md

[完了条件](scope.md)

## 解決したいこと（GitHub #163・#164）

どちらも 2026-12-08 に GitHub #146・#147・#148 のチケットで見つかり、起票の候補になったもの。どちらも同じ `tools/check-links.py` の、GitHub #148 で足した「cannot read」の扱いから漏れた場面。依頼者は 12/08 に会話で「平行で進められることは先のも含めてて進めて」と言い、監督がこの2件を1つのチケットで並行して始めると決めた。

- GitHub #163: `python3 tools/check-links.py` が読む .md（調べる一覧の .md と、リンクの `#` が見出しを指す先の .md）のうちに、UTF-8 として読めない .md（たとえば Shift_JIS で保存した .md）があると、`UnicodeDecodeError` の traceback を出して落ちる。どの .md が読めなかったかは traceback を読まないと分からない。本来は、ほかの読めない .md と同じく、読めなかったパスを1行で示して終わる。
- GitHub #164: 追跡している .md が、検索の権限（x）の無いディレクトリの中にあると、check-links.py はその .md を調べる一覧から黙って外す。`cannot read` の行も出さず、ほかのリンクが切れていなければ終了コード 0 で終わる。外れた .md の中の切れたリンクは見つからない。本来は、ほかの読めない .md と同じく、`check-links: <パス>: cannot read: <説明>` の行を出して終了コード 1 で終わる。

## 今のコードで分かったこと（main 67d45f4 の使い捨ての clone で確かめた。check-links.py は 6ac993b のまま）

- `tools/check-links.py` は 91〜96 行で `git ls-files -z --cached --others --exclude-standard '*.md'` の一覧を取り、98 行で `github-bot/.github/` の下と、`os.path.lexists` が偽になるパスを外す。`os.path.lexists` は lstat がどんな OSError を返しても偽になるので、検索の権限の無いディレクトリの中のパス（lstat が Permission denied）も「無い」と扱って外す（GitHub #164）。
- 104〜112 行の `read_markdown` が、一覧の .md（120〜123 行）とリンク先の .md の見出し（114〜118 行の `anchors_of`）の両方を読む。受け止めるのは OSError だけで、`cannot read: <strerror>` の行にして、そのファイルを `unreadable` に入れる。UTF-8 として読めない .md の `UnicodeDecodeError` は ValueError の仲間で OSError ではないので受け止めず、traceback になる（GitHub #163）。
- 同じ repo の `tools/check-shell-syntax.sh`（GitHub #147 の直し）は、lstat が ENOENT か ENOTDIR を返すパスだけを外し、ほかの誤りのパスは bash に渡して誤りを出させる。`tests/test_shell_syntax.py` は、mode 000 のディレクトリの中の .sh で誤りを出すことを、root でないときに確かめている。
- ほかの .md が、検索の権限の無いディレクトリの中の .md を指すリンクを持つときは、133〜140 行の `dest.exists()` が先に動く。Python 3.12（GitHub Actions の CI の版）・3.10・3.9 では PermissionError の traceback、3.14 では `link target does not exist` の行になる。直す前から同じ動き。

## この issue の範囲（監督から受けたもの）

- 直すのは上の2つの起きることだけ。出発点は issue の「本来は」（ほかの読めない .md と同じく `check-links: <パス>: cannot read: <説明>` の1行を出して終了コード 1 で終わる）。依頼者はそれ以上を決めていない。AC に要る以上のコードを足さない（Brief の費用の行。pdh を simple にする作業の中のチケット）。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行している 6 つのチケット（GitHub #159・#149・#157・#158・#161・#162）は `scripts/`・`docs/known-limits.md`・`skills/pdh/SKILL.md` を変える。check-links.py を変えるものは無い。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
