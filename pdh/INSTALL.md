# PDHを導入・更新する

Claude Code と Codex CLI に共通の `pdh`、`pdh-update`、`pdh-file-issue` を配布する。初回も旧stage方式からの更新も、対象のプロジェクトのGitルートで次を実行する。既存の `pdh-update` からこの手順を開いた場合も同じである。

```bash
project=$(git rev-parse --show-toplevel)
distribution=$(mktemp -d)
git clone --single-branch --branch main https://github.com/masuidrive/pdh.git "$distribution/pdh"
git -C "$distribution/pdh" rev-parse HEAD
python3 "$distribution/pdh/install.py" --target "$project" --check
python3 "$distribution/pdh/install.py" --target "$project"
python3 "$distribution/pdh/install.py" --target "$project" --check
git -C "$project" status --short
```

`install.py` が出す `note` で始まる行は、製品の人への案内である。agent が更新したときは、どの回で出た行も、行全体をそのまま報告に写す。

旧テンプレートの由来をGit履歴で照合するため、配布元は履歴を含めて取得する。適用前に表示された対象を読み、適用後の再検査で変更予定が空であることを確かめる。配布元の版と導入差分をプロジェクトのGitに記録する。製品の目的と完了条件は `product-brief.md`、製品の通常試験は `scripts/test-all.sh` に用意する。必要な開発環境やテスト用の接続先は各製品の手順に従う。

全体試験の入口は `scripts/test-all.sh` です。導入・更新はこのファイルが無ければ雛形を置きます。雛形の案内に従って試験を書きます。既存のファイルで結果を使い回すには、shebang の直後に次の1行を加えます。

```bash
if [ "${_PDH_SUITE_BODY:-}" = "$0" ]; then unset _PDH_SUITE_BODY; else exec python3 -B -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); import pdh; sys.exit(pdh.suite_entry(sys.argv[4:], sys.argv[1], sys.argv[2], sys.argv[3]))' "$(dirname "$0")/../pdh/scripts" "${BASH:-}" "$-" "$(if [ -n "${BASH:-}" ]; then set +o; shopt -p; fi)" "$0" "$@"; fi
```

前の版を試すときは、その版の worktree を作り、そこで `scripts/test-all.sh` を実行します。

この1行を付けて全体試験を起こすと、試験の前と後の作業ツリーを PDH が比べるので、製品の `scripts/test-all.sh` に比較を書く必要はありません。起動時に `tickets/` の外に commit していない変更が無ければ、本体が終わった時点で `tickets/` の外が変わっていると、変わったパスを表示し、成功を記録せずに失敗で終わります。引数を渡した回も、以前の全体試験の成功記録は使えます。引数を渡して本体を回した場合は、成功を記録しません。試験が作るファイルは `.gitignore` に入れます。

全体試験のあいだも、PDH は同じ作業ツリーの `tickets/<名前>/` を書き換えます。worker を起こすときと、`worker wait` が終了した worker の状態を受け取るときに `workers.json` を書き換えます。`pdh.py request` は `requests.md` と `progress.md` を commit し、PM は読み手の結果を `evidence.md` と `progress.md` に書いて commit します。

製品の `scripts/test-all.sh` でも試験の前後を比べる場合は、作業ツリーの変更と試験中の commit の両方で `tickets/` を比較から外します。次の例は、リポジトリ内のどのディレクトリで実行しても、リポジトリ全体から `tickets/` を除きます。

- 作業ツリーの変更は `git status --porcelain --untracked-files=all -- ':/' ':(top,exclude)tickets'`
- 試験中の commit は `git diff --no-relative --name-only <始めの HEAD> HEAD -- ':/' ':(top,exclude)tickets'`。Git の `diff.relative` の設定によらないように `--no-relative` を付けます。

## 導入後の配置

配布元の指定コミットが追跡するファイルから、ルートを基準に `pdh/`、`tickets/`、`.pdh-install.lock`、`.ticket-config.yaml`、`ticket.sh`、`current_ticket`、`.claude/`、`.agents/`、`.codex/`、`scripts/test-all.sh` を除き、残りを同じ相対パス・内容・実行権限で製品の `pdh/` に配置する。導入先の Git がこれらを通常のファイルとして管理する。製品を clone した人は、同じコミットの製品と PDH をそのまま使える。

| 導入先 | 用途 |
|---|---|
| `pdh/skills/pdh/`、`pdh/skills/pdh-update/`、`pdh/skills/pdh-file-issue/` | 両エンジンが使うスキルの原本 |
| `.claude/skills/`、`.agents/skills/` | それぞれの `pdh`、`pdh-update`、`pdh-file-issue` が原本を指す相対シンボリックリンク |
| `pdh/scripts/`、`pdh/checks/` | チケットの実行・検収と共通チェック |
| `pdh/PRINCIPLES.md` | PDH を使う人と agent が作業の前に読む原則 |
| `pdh/AGENTS.md`、`pdh/CLAUDE.md` | 管理範囲と配布元に修正を反映する手順 |
| `ticket.sh` | 配布元の `integration/ticket.sh` を置く。PDH のテストを通した[上流](https://github.com/masuidrive/ticket.sh)の版の写しで、PDH は改変しない。写した上流の commit は `pdh/integration/ticket.sh.upstream` にある |
| `.ticket-config.yaml` | `ticket.sh` の設定。原本は配布元の `integration/`。製品が足した項目は残す。[`post_start_command`](#start-の直後に表示する状態) は無ければ足す。`pre_close_command: "bash pdh/scripts/pdh-ticket-ready.sh"` はこの1行のまま置く。変更すると、close の前に `status`・`next` が実行する `ready` は設定の誤りを報告して止まる。close から `ready` が呼ばれた場合も同じ検査で止まる |
| `.claude/settings.json` | 製品の設定。インストーラーは [Stop hook](#stop-hook) と [要約のあとの hook](#要約のあとの-hook) の項目を各1つ足す |
| `.codex/hooks.json` | 製品の設定。インストーラーは [Stop hook](#stop-hook) の項目を1つ足す |
| `.pdh-install.lock` | 配布元の版と導入ファイルの記録 |
| `product-brief.md`、`tickets/`、`scripts/test-all.sh` | 製品側で管理する目的・チケット・通常試験 |
| `.pdh-config.json` | 製品側で管理する設定（任意）。[worker の役割ごとの engine・model・effort](scripts/README.md#役割ごとの割り当てを変える) |

PDH の skill は `pdh`、`pdh-update`、`pdh-file-issue` の3つである。インストーラーは実行のたびに、以前の stage 版が製品に置いたものを削除する。

- `.claude/skills/` と `.agents/skills/` にある、ほかの `pdh-*`
- `.claude/agents/pdh-*.md` と `.codex/agents/pdh-*.toml`
- `PDH-AGENTS.md`、`.pdh-lock`、`.pdh-legacy/`、`docs/pdh-glossary.md`
- `scripts/` の `check-pdh-ticket.sh`、`check-ticket-template-drift.sh`、`gen-codex-agents.sh`、`pdh-lock.sh`、`pdh-related-docs.sh`、`pdh-review-eval.sh`、`pdh-review-range.sh`、`pdh-review-tally.sh`、`pdh-session-hook.sh`、`pdh-stage-checklist.sh`
- `scripts/checks/` の `pdh-stage-skill-sections.check`、`bin/pdh-stage-skill-sections.sh`、`required-pdh-files.check`、`required-pdh-source-files.check`

製品が同じ形の名前で足した skill や agent も対象になるので、製品独自のものには `pdh-` で始まらない名前を付ける。未コミットの変更か Git の管理外のファイルがあるものは削除せず、導入を止めてパスを表示する。stage 版が配った `scripts/fast-checks.sh`、`scripts/docs-policy.py`、`scripts/gen-agents-md.sh`、`scripts/spawn-worker.sh` などの道具と、製品の `scripts/checks/*.check` は製品のものとして残す。

配布元の開発用テストも `pdh/` に含まれる。

## 完了承認の報告を設定する

完了承認の依頼を書くとき、PM は `needs:` が示す記録を読み、報告のプロンプトに従う。製品のルートの `.pdh-config.json` で、`prompts.report` を空でない文字列の配列（配列と各文字列が空でない形）にすると、承認の番の `status` と `next` がその要素を1行ずつ返す。

```json
{
  "prompts": {
    "report": [
      "達成したことと利用者が確かめる手順を書く。",
      "AC ごとの証拠と対象の版、未確認の事項を示して承認を求める。"
    ]
  }
}
```

`prompts.report` を省くと、導入先の `pdh/scripts/report-prompt.txt` を毎回読む。PDH の更新でこのファイルも更新される。デフォルトの全文は次のとおり。

```text
完了承認の依頼は「このチケットで達成したこと」から始める。対象の利用者・環境、どんな場面で何ができるようになったか、結果を左右した試験の開始条件（起動元、権限など）を書く
各成果に「利用者が確かめる方法」を添える: 開始場所、必要な準備、操作、成功したと分かる表示や結果。手元で再現しにくい条件には、試験の再実行方法か結果を読めるリンク
未確認の条件、原因不明の現象、懸念、引き継ぎたいメモは承認の前に書く: 観察したこと、利用への影響、回避策、再調査の条件
DB のスキーマか既存のデータを変えたなら「DB の変更」の欄を必ず設ける: 変更前後のテーブル・列・索引・制約、移行の内容と件数、適用の手順と時間、止まる機能、戻し方と戻せなくなる点、適用済みとこれから適用する環境。この変更でよいかは、閉じてよいかとは別の質問番号で聞き、返答も progress.md に記録する
最後に候補版を示し、その版を閉じてよいかを聞く。約束に含む条件を確認できていなければ検証に戻る。`approval` の行の返事の欄には、python3 pdh/scripts/pdh.py request close で残した返事と同じ質問番号を書く
AC ごとに1行、何で確かめたか（`evidence.md` のその AC の行）と、確かめた版を書く。確かめていない AC は、確かめていないと書く
```

会話全体の口調と言語の指示は、製品の `AGENTS.md` と `CLAUDE.md` に書く。PDH の導入では、Brief と原則を読む指示と、製品のファイルを変えるブランチの決まりを足す。

## Stop hook

インストーラーは `.claude/settings.json` と `.codex/hooks.json` の `hooks.Stop` に、`pdh/scripts/pdh-stop-hook.py` を呼ぶ項目を1つ足す。ファイルが無ければ作る。製品が入れている設定とほかの hook は残し、すでに項目があれば足さない。足すときは JSON 全体を元の字下げで書き直す。コメント入りなど JSON として読めないファイルには足せないので、導入を止めてパスを表示する。

hook は agent が返答を終えるときにベースのブランチを調べる。ベースは製品の `.ticket-config.yaml` または `.ticket-config.yml` の `default_branch` で、指定が無ければ `main`。次のどちらかに当たれば、PDH のコマンドを実行していない会話や、人の返事を待つ返答でも終了を止める。

- 製品の checkout とその repo の worktree のうち、ベースのブランチを checkout している作業ツリーに変更がある。追跡中のファイルの変更・削除、stage した変更、Git が無視しない新しいファイルを調べる。`tickets/` の下、ルートの `product-brief.md` と `.pdh-config.json` は除く。その作業ツリーで `.pdh-install.lock` が変わっている間は作業ツリーの変更では止めない。チケットの worktree で始めた会話でも元の checkout を調べる。
- ローカルのベースに upstream からたどれない commit がある。upstream が無ければすべての remote-tracking ref を使い、remote-tracking ref が1つも無ければ commit は調べない。作業ツリーと同じ除外パスだけを変えた commit、`tickets/done/<名前>/ticket.md` を足した close の squash、`.pdh-install.lock` を変えた commit、merge commit 自体では止めない。merge で入った未 push の commit は個別に調べる。

理由には作業ツリーの場所と変わったパス、未 push の commit の短い SHA と件名を表示する。パスと commit はそれぞれ20件まで表示し、超えた分は件数を示す。この会話の変更なら戻すか、チケットを作って合意のうえ `./ticket.sh start` で作ったブランチへ移すよう伝える。ほかの人や会話の変更は戻さず人に知らせ、commit は消さず push もせず人に知らせるよう伝える。最後にブランチの決まりの1行を表示する。

ベースのブランチと agent の番を理由に止める回数は合わせて3回までで、4回目は通す。両方に当たればベースのブランチの理由を表示する。Git の検査に失敗したか、合わせて5秒で終わらない場合は、ベースのブランチの理由では止めない。

ベースのブランチの理由で止めない場合、チケットの作業では `pdh.py status` を呼び、次の3つの場合に終了を止めて `status` の出力を agent に渡す。

- 次が agent の番である。同じ発言への返答で3回まで止める。
- worker の終了待ちである。回数は数えず、待ち始めてから2時間まで止める。
- 次が人間の番なのに、チケットの記録に人への依頼が無い（`status` の `asked: none`）。1回だけ止めて、`pdh.py request open` で人に聞かせる。依頼が開いているとき（`asked: open`）は止めない。人が答えたあとに記録することが残っているとき（初回合意・完了承認など）は、`status` が agent の番を返すので、上の「agent の番」として止める。

`current-ticket` のリンクが無い checkout で `status` が `tickets/` を探して見つけたチケット（`./ticket.sh start` の前のチケットと、元の checkout から見た start 済みのチケット）は、この会話が触ったチケットだけを調べる。触ったチケットとは、次のどれかに当たるチケットである。同じコマンドで代入した変数は値に置き換えて読む。here-document の本文に書かれたチケット指定は数えない。ファイルを読んだだけのチケットや、文に名前が出ただけのチケットは含めない。

- この会話の PDH のコマンドが指定したチケット。`./ticket.sh start` と `--ticket-dir` の引数のほか、`cd` の絶対パスや Codex の `workdir` で入った候補の worktree も含む。
- ファイルを書き込んだチケット。シェルのリダイレクトと `tee` の書き先、Claude Code の Write・Edit・MultiEdit・NotebookEdit、Codex の apply_patch で書いたもの。
- `./ticket.sh close` で閉じた、この会話のチケット。close は実行した場所によらず数える。

hook が調べる製品の checkout と、その repo で `git worktree list --porcelain` が挙げる worktree のいずれにも入っていない場所を、製品の外とみなす。比較には実パスを使う。書き先が絶対パスなら書き先の場所で判断する。それ以外のチケット指定・書き込み・PDH コマンドは、同じコマンドの中でそれより前に最後に `cd` した絶対パスで判断する。Codex の絶対パスの `workdir` は先頭の `cd` と同じに扱う。該当する `cd` が無ければ製品の中とみなす。製品の外で動いた部分は、触ったチケットにも実行した PDH コマンドにも数えない。`git worktree list` が失敗したか5秒で終わらなければ、場所による除外をせずに数える。

扱いは次のとおり。

- 見つけたチケットが1件で、この会話がほかのチケットだけを触っているときは止めない。合意の前で止まったままの別件のチケットや、この会話のチケットを閉じたあとに残ったチケットがこれに当たる。
- 見つけたチケットが2件以上で `status` が1つに決められないときは、触ったチケットが候補のうち1つだけなら、そのチケットを調べる。worktree で調べたときは、依頼の記録もその worktree で読む。ほかのチケットだけを触っているときは止めない。
- この会話が触ったチケットが1つも無いときは、見つけたチケットが1件ならそれを調べる。2件以上なら、会話ごとに1回だけ止めて `status` の候補を渡し、`status` の `next:` のとおりに作業中のチケットを指定して示すか、チケットの作業でなければそのまま終えるよう伝える。その会話では、触ったチケットができるまで、決められない終了をそのあとも通す。

リンクが指すチケットは、この会話が何を触ったかによらず調べる。

次の場合はチケットの判定で止めない。

- この会話が PDH のコマンドを実行していない。hook の入力の `transcript_path` が指す記録から、`pdh.py` を含むコマンドか `./ticket.sh start`・`./ticket.sh close` の実行を探す。here-document の本文にこれらの表記がある場合は、`<<` の位置で場所を判定する。上記の決め方で製品の外で動いた部分を除き、実際の close は場所によらず数える。記録が無いか読めないときは、実行したものとして扱う。
- 最後の返答に `<request id="Q5" action="open">` や `<request id="Q5" action="update">` があり、`</request>` までの本文が空でなく、その番号の記録の最後の見出しが `open` か `updated` である。同じ返答に同じ番号の `action="close"`・`action="cancel"` があれば返事待ちに数えない。記録の `closed`・`cancelled` も返事待ちに数えない。更新前の `action` の無い `<request>` と `<request-close>` も引き続き読める。コードの中のタグは数えない。記録に無い番号だけのときは、1回止めて `pdh.py request open` を求め、そのあとは `<request>` が無い返答と同じに扱う。調べるチケットが無いときは返答のタグだけで判断する。
- 調べるチケットが無い。
- hook か `status` が失敗した、または `status` が20秒で終わらなかった。

次の場合はベースのブランチとチケットのどちらの判定でも止めない。

- subagent の中か、`pdh.py worker` が起こした worker の中である（環境変数 `PDH_WORKER` がある）。
- Claude Code が hook の入力の `background_tasks` 配列に、`type` が `subagent` で `status` が `running` の項目を渡した。subagent が終わると、Claude Code は終わりの知らせで agent を続けさせる。

「同じ発言への返答」は、入力の `stop_hook_active` が真であるか、前に止めてから10分以内であることで判定する。

エンジンごとの違いは次のとおり。

- Claude Code は、フォルダを信頼した会話と `claude -p` で hook を実行する。
- Codex CLI は、信頼した project の、信頼した hook だけを実行する。hook の信頼は `~/.codex/config.toml` に `.codex/hooks.json` のパスごとに記録され、項目の中身が変わると、もう一度信頼するまで実行しない。`codex exec` はこのとき何も表示せずに飛ばす（codex-cli 0.166.0 で確認）。
  - チケットの worktree で別に信頼する必要は無い。Codex は worktree でも元の checkout の `.codex/hooks.json` を読む（codex-cli 0.166.0 で確認）。

Codex を PM にするときは、次の手順で信頼する。

1. 製品のルートで初めて Codex を起動したときに project を信頼する。
2. Codex の `/hooks` を開き、PDH の Stop hook を信頼する。
3. 導入・更新の出力に `note` で始まる `.codex/hooks.json: PDH の hook の項目を足すか書き換える。` の案内が出たら、適用後に `/hooks` で信頼し直す。

外すには、2つのファイルからこの項目を消す。インストーラーは次の更新でもう一度足す。止めたままにするには、項目を残して `command` の先頭に `: ` を足す（`: sh -c '…'` は何も実行しない）。

## 要約のあとの hook

インストーラーは、新規導入と更新で、製品の `.claude/settings.json` の `hooks.SessionStart` に `matcher` が `compact` の項目を1つ足す。どの `matcher` でも、`command` に `pdh/scripts/pdh-compact-hook.sh` を含む項目があれば、その項目を使う。

Claude Code で手で `/compact` を打ったあとと、自動で要約されたあとに、hook が次の文を会話に入れる。

> PDH: 会話が要約された。Claude Code が要約のあとに付け直すスキルには合計の上限があり、PDH のスキルが付け直されないことがある。この会話で PDH のチケットを進めていて、PDH のスキルの本文が今の会話に無ければ、続ける前に pdh/skills/pdh/SKILL.md を読み直し、python3 pdh/scripts/pdh.py status を実行する。

製品の submodule の中で動いたときは、入れ子の submodule でも親の作業ツリーをたどり、製品のルートにある hook を使う。

環境変数 `PDH_WORKER` が空でない worker や読み手の会話と、checkout に `pdh/scripts/pdh-compact-hook.sh` が無い場合は、何も出さずに終わる。

Codex CLI にこの hook は登録しない。新しい項目は利用者が信頼するまで実行されず、信頼の記録には `~/.codex/config.toml` への書き込みが必要になるため。

外すには `hooks.SessionStart` から該当する項目を消す。消した項目は次の更新でまた足される。止めたままにするには、項目を残して `command` の先頭に `: ` を足す。

## `CLAUDE.md` と `AGENTS.md`

インストーラーは、新しく入れるときも更新するときも、製品のルートの `CLAUDE.md` と `AGENTS.md` に次の2行を足す。

> 作業の前に、製品のルートにある product-brief.md（Brief）と pdh/PRINCIPLES.md（PDH 原則）を読む。
>
> 製品のファイルは `./ticket.sh start` で作ったブランチでだけ変える。ベースのブランチ（例: main）で変えて commit してよいのは、`tickets/` の下、合意の前の `product-brief.md`、PDH の設定（`.pdh-config.json`）、PDH の導入・更新の作業で変えるファイル、git が無視するファイル（例: `./tmp/` の下）だけ。git で自分でブランチを作らない。

各行はすでにあれば足さない。ファイルが無ければ作る。製品が書いた行はそのまま残す。

シンボリックリンクはリンクのまま残し、製品のリポジトリ内を指す場合はたどった先に書く。両方が同じファイルを指すときは各行を1回だけ足す。製品のリポジトリ内でリンク先が無ければ、2行を書いたファイルを作る。

リンク先が製品のリポジトリの外にあるか、ディレクトリなど通常のファイル以外を指す場合、ブランチの決まりが無ければ `note` に表示する。Brief と PDH 原則を読む行が無ければ導入を止める。リンク先に未コミットの変更がある場合や、PDH が配布するファイルと書き込み先が重なる場合も導入は止まる。製品のリポジトリ内で Git が無視しているリンク先には、ファイルを Git に登録せず、案内を足す。

以前の版は次の3つを製品に足していた。更新のとき、インストーラーはこの3つを消す。ほかの行は変えない。以前の案内だけが入っていた `CLAUDE.md` と `AGENTS.md` には、新しい案内の2行が残る。

- 製品のルートの `pdh-flow.md`
- `CLAUDE.md` の取り込みの行（`@pdh-flow.md`）
- `AGENTS.md` に埋め込んだ同じ文。`<!-- pdh-workflow -->` と `<!-- /pdh-workflow -->` の印で囲んである

製品が書き換えていたものは消さずに残し、次のように表示する。

- `pdh-flow.md` を書き換えていた場合、`retain	pdh-flow.md` を1度表示する。ファイルと取り込みの行は製品のものとして残り、以後のインストーラーは触らない。
- 印の中の文を書き換えていた場合、更新のたびに `note	AGENTS.md: …` を表示する。PDH はこの部分を読まない。要らなければ印ごと消す。

stage 版から更新するときは、`CLAUDE.md` の取り込みの行（`@PDH-AGENTS.md`）と `PDH-AGENTS.md` も消す。stage 版の `scripts/gen-agents-md.sh` で作った `AGENTS.md` では、現在の `CLAUDE.md` と `.claude/rules/*.md` を stage 版の手順で展開した結果を、最初の空行より後の本文と比べる。本文がバイト単位で一致すれば、製品の見出しを残し、案内を足した `CLAUDE.md` から `AGENTS.md` を作り直す。 製品のルールからブランチの決まりがすでに展開されている場合、インストーラーはその行を重複させない。同じ生成器を手で回すと、`CLAUDE.md` と製品のルールの両方から展開される。

本文が一致せず、生成器が未改変の場合は、`PDH-AGENTS.md` の展開結果を `AGENTS.md` から探す。展開結果が改行で終わらなければ、生成器と同じように改行を1つ足して探す。行の頭から始まり、そのままの形で1回だけあれば、その箇所を消し、ほかの行はそのまま残す。`CLAUDE.md` の取り込みの行を先に消していても、`PDH-AGENTS.md` が残っていれば同じように処理する。案内のうち足りない行をファイルの末尾に足す。この場合は `AGENTS.md:` の note は出ない。

生成器が未改変で、本文が一致せず、手順書をそのままの形で1回だけ見つけられない場合は、インストーラーが消す旧い取り込みの行（配布時のままの `pdh-flow.md` を取り込む行など）が残っていると、ファイルを書き換える前に導入を止める。`bash scripts/gen-agents-md.sh` で作り直すと、手で書き足した行など、`AGENTS.md` にしか無い行が消える。`git diff AGENTS.md` で消えた行を確かめてからコミットし、PDH を入れたあとで残したい行を `AGENTS.md` に書き戻す。

旧い取り込みの行がすでに無く、生成器が未改変で、製品内のファイルだけで展開した結果が本文と違い、手順書をそのままの形で1回だけ見つけられない場合は、案内のうち足りない行をファイルの末尾に足す。`AGENTS.md:` の note は出さない。

旧い取り込みの行がすでに無い製品で、生成器を書き換えていて本文が一致しない場合や、製品の外にあるファイルを取り込む場合は、同じように案内を追記し、`AGENTS.md:` の note を1行出す。`bash scripts/gen-agents-md.sh` で作り直すと、手で書き足した行など、`AGENTS.md` にしか無い行が消える。コミットの前に `git diff AGENTS.md` で消える行を確かめる。

手順書を取り除いて導入を終えたら、導入時の変更と書き戻した行をコミットする。そのあとの `install.py --check` では変更の予定が空になり、`PDH already up to date` が表示される。

## start の直後に表示する状態

`.ticket-config.yaml` に `post_start_command` が無ければ、インストーラーは次の行を足す。

```yaml
post_start_command: "python3 pdh/scripts/pdh.py status || true"
```

`./ticket.sh start` は、worktree を新しく作ったときに、その worktree のルートでこの行を実行する。[`status`](scripts/README.md#今のステップと誰の番かを調べる) の出力が `Active ticket paths:` の前に出て、今のステップと誰の番かが分かる。人の返事つきの `first-agreement` が無いまま start すると、次のように出る。

```text
pdh-status: ticket=<名前> step=PDH-agree-scope waiting=human next=ask-human
missing: 初回合意の記録が無い（AC への人間の返事）
```

あとに `next:`・`asked:`・`needs:`・`note:` の行が続く。これは知らせるだけで、start は止めない。`ticket.sh` は worktree を作った後にこの行を実行し、失敗しても start を続ける。`|| true` を付けているのは、人間の番（終了コード 10）のときに `ticket.sh` が準備の失敗として警告しないようにするためである。既にある worktree に戻る start と、`--no-worktree`・`--no-post-start` を付けた start では実行されない。

製品が `post_start_command` を書いている場合、インストーラーは書き換えず、更新のたびに `note	.ticket-config.yaml keeps the project's post_start_command; …` を表示する。状態を表示するには、製品の行の末尾に `; python3 pdh/scripts/pdh.py status || true` を足す。表示しないままにするには、`post_start_command: ""` と書く。空の値には note も出ない。

## 既知の移行手順

新しいチケットは `pdh` を使う。stage 版のチケットを確かめる検査（`scripts/check-pdh-ticket.sh`）は更新で無くなるので、進行中の旧チケットは更新の前に完了する。製品の `scripts/test-all.sh` や CI がこの検査を呼んでいる場合は、その行を外す。当時の配置表・手順・試験は [固定した stage 版](https://github.com/masuidrive/pdh/tree/5bd6cf936e4f69bc8dd18fc443d7074ee3f7dd41) にある。`ticket.sh` が読む設定は `.ticket-config.yaml` の1つだけになる。stage 版の GitHub coding-bot を導入した製品は、更新前に[製品から GitHub coding-bot を外す](#製品から-github-coding-bot-を外す)の手順に従う。

PDHの次の更新も `pdh-update` を使う。インストーラーは実行のたびに、製品の `ticket.sh` を配布元の版の写し（`integration/ticket.sh`）で置き換える。上流からは取得しない。製品が `ticket.sh selfupdate` などで入れた別の版（新しい版も、以前の PDH が改変したものも）は、commit 済みなら写しに戻る。未コミットの変更があれば導入を止める。別の `ticket.sh` を入れるときは、環境変数 `PDH_TICKET_SH` にそのパスを渡してインストーラーを実行する。ベースブランチ上の `ticket.sh close` は `pre_close_command` を実行しないため、AC または初回合意の記録がある検収対象のチケットを全体試験の記録なしで閉じると、`pdh/checks/closed-with-acceptance.sh` が後のチケットの `pdh.py next` と `./ticket.sh close` で知らせる。後のチケットはそのまま進められる。最終的なcloseは対象の版への人の承認を得てから実行する。

worktree で作業中のチケットは、更新を取り込んだあと、その worktree で `python3 pdh/scripts/pdh.py relabel` を1回実行して前の版の印を書き換え、commit する。PDH の更新はベースのブランチで行って commit し、作業中のチケットの枝には `git merge <ベースのブランチ>` で取り込む。チケットの枝で PDH を更新して commit すると、初回合意のあとに `status`・`next`・`ready` が止まる。

更新した共通ファイルの記録は `.pdh-install.lock` に置く。製品が独自に編集した共有ファイルや未コミットの設定を自動で置き換えられない場合は、表示されたパスの差分を調べてから再実行する。仕事用worktreeへ複製する認証ファイルはGitの管理外に置く。

## 製品から GitHub coding-bot を外す

PDH の配布物から GitHub coding-bot を外した。インストーラーは製品の `.github/` を書き換えないため、製品側の `.github/coding-bot/` と bot の workflow は更新後も残る。この版の `pdh.py status` は完了承認として完全な commit SHA を求め、旧 bot が書く `pr-merge` は承認の記録として通さない。旧 bot を使っている製品は、PDH を更新する前に bot を外すか、外部の bot へ移行する。

以前の `PDH_STOP_HOOK=off` はこの版から効かないため、人の番で Stop hook に止められずに run を終えるには `pdh.py request open` で依頼を記録してから終えるか、`claude -p` に `--settings '{"disableAllHooks":true}'` を付ける。

旧 bot を外すときは、次のファイルを削除できる。

- `.github/workflows/` の `coding-bot.yml`、`coding-bot-ci-autofix.yml`、`coding-bot-finalize.yml`
- `.github/coding-bot/` の実行用ファイル `run-action.sh`、`engines/`、`run-in-container.sh`、`enter-branch-worktree.sh`、`trigger-source.sh`、`pr-instruction-scope.py`、`ci-autofix-*.sh`、`pdh-hooks.sh`
- 同じディレクトリのプロンプト `_issue.md`、`_pr.md`、`_instruction.md`、`_pdh.md`、`_ci-autofix.md`、`system*.md`

次の項目は製品の workflow や skill から使われていることがある。削除する前に製品のルートで `rg '\.github/coding-bot/'` を実行して参照を探す。`.github/` などの隠しディレクトリも調べるには `--hidden` を付ける。変数と secret は名前で探す。製品が使い続けるものは製品側の置き場所へ移し、呼び出し元も直す。

- Codex ログインの更新に使う `coding-bot-codex-auth.yml`、`coding-bot-codex-siwc-login.yml`、`codex-*`、`siwc-*`
- Issue 本文を検査する `issue-body-check.sh` と `coding-bot-issue-body.yml`
- 開発コンテナ用の `smoke-local.sh`、`devcontainer-prebuild.yml`、`update-tools.sh`、`.devcontainer/`
- 通知スクリプトの `notify-devbot.sh` と製品が追加したもの
- 製品の skill が参照する `_github-issue.md`
- リポジトリの変数と secret のうち、名前が `CODING_BOT_` で始まるもの

`.github/ISSUE_TEMPLATE/` や `ci.yml` のコメントに旧 bot の文書名が書かれていれば、その参照も直す。削除後は製品の軽量チェックと workflow の構文検査（例として `actionlint`）を実行し、削除したファイルへの参照が残っていないことを確かめる。

## プロジェクト固有のチェックが旧配置を前提にしているとき

インストーラーは製品独自の lint や CI の対象を自動で変更しない。導入先の軽量チェックを実行し、旧配置への参照や配布物まで対象に含めたことが原因で失敗した場合は、次の文を更新中のエージェントに渡す。

> 今回の PDH 移行で失敗した製品チェックを、更新前の同じチェックと比較して直してください。Git でスキルを列挙している場合、`pdh/skills/{pdh,pdh-update,pdh-file-issue}/SKILL.md` の原本と、`.claude/skills/`・`.agents/skills/` にある6つのリンクを検査し、それぞれが正しい原本を開けることを確かめてください。削除された stage 版の skill・agent・スクリプトを前提にした検査や呼び出しは、対象が無くなったので外してください。製品独自のルールは維持してください。GitHub coding-bot を使い続ける製品では、その入口（`.github/coding-bot/` と workflow）も維持してください。製品の文言だけを検査するルールが配布文書にも反応した場合は、そのルールに限って `pdh/**` を対象から外してください。配布物への修正は配布元で行います。変更後に元の製品チェックを再実行し、使い捨てのコピーでリンク切れと製品側の規約違反を今も検出できることを確認してください。直した箇所と実行結果を報告してください。
