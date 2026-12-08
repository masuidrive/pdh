---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "AC の読み手と差分の読み手が挙げた範囲の外のバグを、その番で起票し、起票した番号を合意と完了承認の依頼に並べる（GitHub issue 145）"
created_at: "2026-12-08T00:58:50Z"
started_at: 2026-12-08T01:29:18Z # Do not modify manually
closed_at: 2026-12-08T02:33:39Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# AC の読み手と差分の読み手が挙げた範囲の外のバグを、その番で起票し、起票した番号を合意と完了承認の依頼に並べる

[完了条件](scope.md)

## 解決したいこと（GitHub #145）

PDH を入れた製品で、AC の読み手（合意の前）か差分の読み手が今回の範囲の外のバグを挙げると、`pdh.py next` の案内は「known-limits に書くか起票の候補にする」とだけ言う。候補は `progress.md` の行と合意の依頼の中に書かれるが、そのあとのどの番の案内にも、完了承認の依頼の文にも、候補を起票する文が無い。監督のいない coding-bot の run では、候補は起票されないまま残る。見つかったバグが issue に残らず、依頼者が直す順番を決める材料から抜ける（Brief の費用の行「見つかったバグは、いつ見つかったものでも、放っておかずに起票する。直す順番は、起きる頻度と1回の損失から頼んだ人が決める」）。

2026-12-08、pdh 自身の3つのチケット（GitHub issue 141、142、118・119・117 をまとめたもの）の合意の前に、合わせて7件の候補が出た。pdh 自身のチケットでは、監督がチケットを閉じたあとに候補を拾って起票している。監督のいない run で実際に消えた例は探していない（issue の本文）。

## 依頼者が決めた直す形（12/08、issue の本文。会話の Q303=1）

- AC の読み手の番と差分の読み手の番の「起票の候補にする」を、その番で `pdh/skills/pdh-file-issue/SKILL.md` に従って起票する文にそろえる
- 起票するのは、今の版でもおかしく動くバグだけ。AC の外の場面のうちバグでないものは、今までどおり known-limits に書く
- 起票した issue の番号を、合意の依頼と完了承認の依頼に並べる
- ステップは足さない（閉じたあとの振り返りのステップは足さないと決めた）

## 今のコードで分かったこと（main b3af4e0 の scripts）

- 起票を言う `needs:` は `scripts/pdh_status.py` の `forms` が返す。AC の読み手の番（343〜347 行）は「ほかは AC に入れずに known-limits に書くか起票の候補にする。どちらにしたかと決めた決まりを `ac-read` の行の処置の欄に書き」と言う。差分の読み手の番（371〜378 行）は「手順を示せない指摘、初回合意の版でも動かなかったもの、それ以外の指摘は直さず、known-limits に書くか起票の候補にする（起票の手順は `pdh/skills/pdh-file-issue/SKILL.md`）」と言う。反例の読み手の番（404〜409 行）だけが「範囲外の欠陥は `pdh/skills/pdh-file-issue/SKILL.md` に従って1件ずつ起票し、close の依頼文に並べる」と、起票することを言う。読み直しの上限の番（392〜394 行）は、人に聞く選択肢の1つに「範囲外として起票する」を挙げる。
- 合意の依頼に見せるものは、`scripts/pdh_status.py` の `inspect`（943〜948 行。`status` の `next:` と `next` の `needs:`）と、`scripts/pdh.py` の `check_first_agreement`（294〜302 行。`ready` と、全体試験を起こす前の `next` の検査（`scripts/pdh_next.py` の 288〜297 行）の「次にすること」。`pdh.py test` というコマンドは無い）が言う。どちらも「AC に入れなかった読み手の場面を known-limits と起票の候補のどちらにしたかを含む」と言い、起票した番号は言わない。
- 完了承認の番の `needs:` は、`scripts/pdh_status.py` の `approval_needs`（413〜424 行）が、読む記録を言う1行（`progress.md` を含む）と、報告のプロンプト（`scripts/report-prompt.txt`。`.pdh-config.json` の `prompts.report` があればそれで置き換える）の各行を返す。どこにも起票や issue の番号の文が無い。
- 差分の読み手と反例の読み手の番の `evidence.md` の行は、節ごとに1行で、前の判定の行を残さない（「経緯は progress.md に書く」。`forms` の 369〜370 行）。そこで、差分の読み手の番と反例の読み手の番で起票した番号を完了承認の番まで残す場所は、`progress.md` になる。
- 使い捨ての製品（b3af4e0 の scripts・checks・skills を `pdh/` に置き、`tests/gate/test_pdh_status.py` の Fixture で記録を1つずつ欠いたもの）で `status` と `next` を回し、起票と issue の番号に触れる行を集めた（このチケットの `tests/filing_lines.py`）。上の文がそのまま出て、完了承認の番では `prompts.report` の有無によらず触れる行が無かった。
- `skills/pdh/SKILL.md` には「起票の候補」の文が無く、PDH-close-ticket は「`next` の `needs:` にある記録を読み、同じく返るプロンプトに沿って」書くと言う。このチケットでは SKILL.md を変えずに済む。
- `scripts/README.md` の「今のステップを進める」の表の `ac-read` の行（94 行）が、`next` の案内と同じ「known-limits に書くか起票の候補にする」を書いている。
- `github-bot/` の文書には「起票の候補」の文が無く、進め方は SKILL.md と USAGE.md に従うと書いている（`github-bot/_pdh.md`）。食い違う文は見つからなかった。

## 依頼者が決めたこと（このチケットで使うもの）

- 12/08: #145 を上の4つの形で直す（会話の Q303=1）。
- レビューは製品の範囲を広げない。レビューはあくまでコードレビュー。simple にするのは行数の話ではない。coding bot（`github-bot/`）は触らない。
- コードレビューの定義（GitHub #113 の2つ目のコメント）: 読むのは仕様（issue・AC）と差分のコード。探すのは5つだけ（仕様どおりに動かない所、失敗を成功として通す所、前のバージョンでできていたことが落ちる所、何も確かめていない試験、仕様より多くのことをしているコード）。仕様に無い使われ方を探して挙げない。新しい要件を足さない。
- pdh.py のように毎回同じに動く所は、何を保証したいかを先に書き、それが仕組みで成り立つかを考えて決める。LLM が動く所（PM、worker、読み手）は保証できない。ゴールと要る資料を必ず渡す、頼む文を少なくする、ステップと戻り道を少なくする、の3つで決める。
- この repo（pdh の配布元）で PM が動くときは、PM は GitHub に書き込まない。このチケットの読み手が挙げたバグも、PM は起票せずに報告に並べ、監督が起票する（このチケットの変更のあとも同じ）。

## このチケットの読み手と全体試験について

このチケットの読み手と全体試験は、この repo に入っている直す前の `pdh/` が起こす。このチケットの版の `status` と `next` の文は、`tools/test-shared-gate.sh` と同じく、候補の `scripts/` を使い捨ての製品の `pdh/` に入れて確かめる。

## AC のほかにすること

- `scripts/README.md` の「今のステップを進める」の表の `ac-read` の行（94 行）を、`next` の新しい文に合わせて書き直す。
- `pdh/skills/pdh-file-issue/SKILL.md` で `gh` が issue を作れなかったときは、今までどおり、作れなかったことと本文を依頼者に渡す（番号は無い）。AC は変えない。

## 閉じたあとにすること

閉じたあと、手元の main の squash commit を配布元にして、この repo の `pdh/` を INSTALL.md の手順で入れ替え、手元の main に commit する（push はしない）。チケットの中で入れ替えない理由は #113・#134・#138 と同じ（`./ticket.sh close` は squash merge で、チケットのブランチの commit は main の履歴に残らない。合意のあとに `pdh/` を入れ替えると、gate が記録の取り直しを求める）。

## このチケットで扱わないこと

- ステップ、記録の行の種類（ラベル）、`ready` と `checks/` の検査を足すこと。起票したかどうかや、依頼に番号を並べたかを `pdh.py` が数えること。起票した番号を `pdh.py` が `progress.md` から拾って出すこと（番号を並べるのは PM）。
- `skills/pdh/SKILL.md` と `skills/pdh-file-issue/SKILL.md` を変えること。
- 読み直しの上限の番で、人が選ぶ選択肢（直す／`accepted` にする／範囲外として起票する／もう1回読ませる）を変えること。
- `github-bot/` を変えること。
- push、PR、GitHub への書き込み。
