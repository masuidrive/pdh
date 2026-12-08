---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "check-links.py を、検索の権限の無いディレクトリの中を指すリンクで traceback を出さずに cannot check link target の1行で知らせ、git が開けなかったディレクトリを cannot read の1行で知らせて、どちらも終了コード 1 で終わらせる（GitHub issue 166・167）"
created_at: "2026-12-08T14:42:59Z"
started_at: 2026-12-08T14:54:22Z # Do not modify manually
closed_at: 2026-12-08T18:00:42Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# check-links.py の、検索の権限の無いディレクトリの中を指すリンクと、読む権限の無いディレクトリ

[完了条件](scope.md)

## 解決したいこと（GitHub #166・#167）

どちらも 2026-12-08 に GitHub #163・#164 のチケット（`tickets/done/261208-081714-links-non-utf8-unsearchable-md/`）で見つかり、起票されたもの。どちらも `tools/check-links.py` の、権限の無いディレクトリの扱い。依頼者は会話で「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」と決め、12/08 に GitHub #165〜#168 を並行して進めると決めた。監督がこの2件を1つのチケットにした。

- GitHub #166: 読める .md が、検索の権限（x）の無いディレクトリの中のファイル（.md でも、.md でないファイルでも）をリンクで指していると、Python 3.12 以前（GitHub Actions の CI の 3.12 を含む）は `PermissionError` の traceback を出して落ち、ほかのリンクの結果も出ない。3.14 は traceback は出ないが、実際にはあるリンク先を `link target does not exist` と書く。本来は、Python の版によらず、traceback を出さずに、リンク先を調べられなかったこと（Permission denied）が分かる1行を出し、ほかのリンクも調べて終了コード 1 で終わる。
- GitHub #167: 無視されていない追跡していない .md が、x はあって読む権限（r）の無いディレクトリの中にあると、check-links.py はその .md を調べず、調べられなかったことも出さずに、ほかのリンクが切れていなければ `all intra-repo links resolve` と終了コード 0 で終わる。本来は、ほかの読めない .md と同じく、調べられなかったことを1行で知らせて終了コード 1 で終わる。

## 今のコードで分かったこと（main の使い捨ての clone と一時の git repo で確かめた。check-links.py は 6dc0286 のまま）

- `tools/check-links.py` 143〜151 行で、リンク先のパスを `(path.parent / file_part).resolve()` で求め、`dest.exists()` で有無を見る。`Path.exists()` は、Python 3.12 以前では ENOENT・ENOTDIR・EBADF・ELOOP の誤りだけを偽にし、Permission denied は PermissionError として投げる（GitHub #166 の traceback）。3.14 はどの OSError でも偽を返す（GitHub #166 の `link target does not exist`）。
- 91〜95 行の `git ls-files` は `capture_output=True` で標準エラーを捨てる。git は、開けないディレクトリ（読む権限の無いディレクトリ。mode 000 も含む）があると標準エラーに `warning: could not open directory '<ディレクトリ>/': Permission denied` を出し、その中を一覧に入れず、終了コード 0 で終わる（GitHub #167）。無視されているディレクトリは開かず、warning も出さない。x が無く r のあるディレクトリは開けて、中の .md を一覧に入れる（GitHub #164 の直しで cannot read の行になる）。
- git は言葉の設定に合わせて warning を訳す。Debian の git 2.47.3 で LANG=de_DE.UTF-8 にすると `Warnung: konnte Verzeichnis 'zero/' nicht öffnen: Keine Berechtigung` になり、LC_ALL=C を付けると英語の行に戻る。macOS の Apple Git 2.50.1 は訳さない。git には日本語の訳が無い。
- Python 3.12 以前は、リンク先がシンボリックリンクの輪だと、`Path.resolve()` が RuntimeError の traceback を出す（`dest.exists()` の前）。3.14 は `link target does not exist` の行になる。直す前から同じ動き。

## この issue の範囲（監督から受けたもの）

- 直すのは上の2つの起きることだけ。出発点は2つの issue の「本来は」。依頼者はそれ以上を決めていない。AC に要る以上のコードを足さない（Brief の費用の行。pdh を simple にする作業の中のチケット）。CI の Python は 3.12。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- 並行しているほかの PM（GitHub #101・#114・#165・#168）は `tools/check-links.py` を変えない見込み。`docs/known-limits.md` は皆が触りうる。承認の依頼を開く前に `git merge-tree --write-tree main HEAD` で確かめる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
