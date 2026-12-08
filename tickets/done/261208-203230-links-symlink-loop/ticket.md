---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "check-links.py を、Python 3.12 以前でも、シンボリックリンクの輪を指すリンクで traceback を出さずに、3.14 と同じ行を出して終わらせる（GitHub issue 172）"
created_at: "2026-12-08T20:32:30Z"
started_at: 2026-12-08T20:44:29Z # Do not modify manually
closed_at: 2026-12-08T22:58:37Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# check-links.py の、シンボリックリンクの輪を指すリンク（Python 3.12 以前の traceback）

[完了条件](scope.md)

## 解決したいこと（GitHub #172）

2026-12-08 に GitHub #166・#167 のチケット（`tickets/done/261208-144259-links-unsearchable-target-unreadable-dir/`）の ac-check で見つかり、起票の候補から監督が起票したもの。そのチケットでは、AC1 に「この条件の外とする」と書いて直さなかった。依頼者は 12/09 に会話の Q469=1 で、#172 を「#166 と同じ形の小さい直し」として、#170 と並行してすぐ直すと決めた。直し方は依頼者は決めていない。

- issue の本文（監督が書いたもの）の起きること: pdh の repo で、読める .md が、シンボリックリンクの輪（たどると自分に戻るシンボリックリンク）をリンク先に指していると、Python 3.12 以前（GitHub Actions の CI の 3.12 を含む）では `python3 tools/check-links.py` が `RuntimeError: Symlink loop` の traceback を出して落ちる。ほかのリンクの結果も、ほかの読めない .md の `cannot read` の行も出ない。Python 3.14 では traceback は出ない。
- issue の本文の「本来は」: Python の版によらず、traceback を出さずに、そのリンク先を調べられなかったことが分かる1行を出し、ほかのリンクも調べて終了コード 1 で終わる。

## 今のコードで分かったこと（main の使い捨ての clone と一時の git repo で確かめた。check-links.py は 232308f のまま）

- `tools/check-links.py` 152 行で、リンク先のパスを `(path.parent / file_part).resolve()` で求める。Python 3.10〜3.12 の `Path.resolve()`（strict でないとき）は、`os.path.realpath()` でパスを求めたあと、そのパスを stat し、ELOOP の誤りなら `RuntimeError("Symlink loop from ...")` を投げる（3.12.8 の pathlib のソースで確かめた）。3.14 の `Path.resolve()` は `os.path.realpath()` を呼ぶだけで、輪でも投げない（3.14.2 のソースで確かめた）。3.9 の `Path.resolve()` は別の作りで、同じく RuntimeError を投げる。
- そのため 3.12 以前は、輪に当たるリンクがあると、158〜164 行（#166 の直しで足した `dest.stat()` と、`cannot check link target` の行）まで行かずに落ちる。3.14 は、輪のシンボリックリンクが repo の中なら 162〜164 行で `cannot check link target: <リンク先>: Too many levels of symbolic links` の行になり、repo の外なら 153〜156 行で repo の外として飛ばす。
- 輪が repo の外にあるリンク（`../` で repo の外を指すもの）でも、3.12 以前は同じ traceback で落ちる（`Path.resolve()` の中の stat が、repo の中か外かを見る前に走るため）。
- 一覧の .md 自体が輪のシンボリックリンクのときは、`read_text` が OSError を投げ、今の `cannot read: Too many levels of symbolic links` の行になる（3.12 でも落ちない）。

## この issue の範囲（監督から受けたもの）

- 直すのは上の起きることだけ。出発点は issue の「本来は」。依頼者はそれ以上を決めていない。AC に要る以上のコードを足さない（Brief の費用の行）。CI の Python は 3.12。Python 3.12 以前でも確かめる。
- 変えるのは `tools/check-links.py` と `tests/test_check_links.py` の見込み。その外を変えることになったら、合意の依頼の前に監督に知らせる。
- `github-bot/` は変えない（依頼者の決まり「coding botは触らなくていい」）。
- GitHub #175（名前に改行を含む読めないディレクトリ）は、12/09 に依頼者が known-limits に書いて閉じると決めた（b342568）ので、このチケットでは扱わない。
- 並行しているほかの PM（GitHub #170、#180、#178・#179）は `tools/check-links.py` を変えない見込み。承認の前の main とのぶつかりは PDH が知らせる。

## 依頼者が決めたこと（このチケットで使うもの）

- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。1〜4 は直し、3 は「触らない」で直せるならそうする。5 は消す。それ以外の気づきは直さず、known-limits か次のチケットの候補にする。
- simple にするのは行数の話ではない。ステップや読み手や検査を減らして、Brief の AC を守る力を落とさない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決め、決めたことは試験で確かめる。
- AC の読み手が挙げた「AC が扱っていない場面」は、この issue の起きることを直すのに要るものだけを AC に入れる。それ以外は AC に足さず、known-limits に書くか、起票の候補にする（依頼者には聞かない）。
- checklist の効き目を数える（12/09 の Q473=1）: 完了の承認の依頼を開く前に、`progress.md` に `- checklist で変えたこと（Q473）: ` で始まる1行を書く。
