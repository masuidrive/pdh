## 利用場面の試験計画

- [x] 配置 (a): `tests/test_install_minimal.py` の一時の製品（`.pdh-install.lock` が無い stage 版の製品）に、stage 版と違う中身の `.claude/skills/pdh-update/SKILL.md` と、`.agents/skills/pdh-update` → `../../.claude/skills/pdh-update` の link を置いて commit し、作業ツリーを空にしてから、利用者と同じく `install.py --target <製品> --check`、続けて `install.py --target <製品>` を打つ。入れ替えの結果を commit して、もう一度 `--check` を打つ。照合: `--check` が終了値0で `.claude/skills/pdh-update` を変える行（`update` か `delete`）を出す、入れ替えのあと `os.readlink` が2つとも `../../pdh/skills/pdh-update`、`pdh/skills/pdh-update/SKILL.md` が release の中身と同じ、2回目の `--check` の stdout が「PDH already up to date」で始まる。失敗の兆し: 「cannot replace the skill directory with a link while it contains project changes」か「Two updates would write」で止まる、どちらかのパスが元のディレクトリや元の link のまま残る
  basis: test_stage_update_skill_claude_directory_and_agents_link が bcdb61a7 で通った（evidence.md の AC 1 の行）
- [x] 配置 (b): 同じ形の一時の製品に、`.agents/skills/pdh-update/SKILL.md` をディレクトリで置き（`.claude/skills/pdh-update` は無い）commit して、配置 (a) と同じ3回の操作をする。照合: 配置 (a) と同じ（`.claude/skills/pdh-update` は新しく作られ、2つとも `../../pdh/skills/pdh-update` への link）。失敗の兆し: 配置 (a) と同じ
  basis: test_stage_update_skill_agents_directory が bcdb61a7 で通った（evidence.md の AC 1 の行）
- [x] AC 2: 配置 (a) と (b) のディレクトリに、(1) commit したファイルの書き換え（commit しない）、(2) Git が追っていないファイル、(3) `.gitignore` に入れたファイル、をそれぞれ1つだけ置いた製品で、`--check` と入れ替えを打つ。照合: どちらも終了値1、stderr の1行にディレクトリのパスと「commit or remove its uncommitted files before the installer deletes this former PDH path」、打つ前と後で `git status --porcelain --ignored` の出力と置いたファイルの中身が同じ、`pdh/` が作られない。失敗の兆し: 終了値0、別の文言で止まる、ファイルが消えるか変わる
  basis: test_stage_update_skill_refuses_dirty_directories の6ケースが bcdb61a7 で通った（evidence.md の AC 2 の行）
- [x] AC 3: 新しい方式で入れた製品（`.pdh-install.lock` がある、既存の `install_former` の形）で、`.claude/skills/pdh-update/` を lock の記録と違う中身のディレクトリにして commit し、`--check` と入れ替えを打つ。照合: 終了値1で「cannot replace the skill directory with a link while it contains project changes」の行、ファイルが変わらない。失敗の兆し: stage 版と同じ扱いでディレクトリが消える
  basis: test_locked_update_skill_refuses_a_custom_directory が bcdb61a7 で通った（evidence.md の AC 3 の行）
- [x] AC 4: 上の4行の試験を、チケットの `tests/test-ticket-local.sh` から、`git archive 1a1aabb7d7fbc5372e18c119c006051e7efb6ac5` を一時ディレクトリに展開した直す前の版の `install.py` と、候補版の `install.py` の両方に対して、`claude`・`codex` を PATH から外し `OPENAI_API_KEY` を外して打つ。照合: 直す前の版では配置 (a)・(b) の試験が「contains project changes」で落ち、候補版では4つとも通る。失敗の兆し: 直す前の版で配置 (a) か (b) の試験が通る（試験が起きることを再現していない）
  basis: test-ticket-local.sh が終了値0。直す前の版では配置 (a)・(b) の試験が「contains project changes」で落ち、候補版で4試験が通った（evidence.md の AC 4 の行）
- [x] 仮定: `.pdh-install.lock` の有無で stage 版の製品と新しい方式の製品を見分けられる（新しい方式の install.py は入れ替えのたびに必ず lock を書き、stage 版は lock を書かない）。実装の前に install.py の `plan.add(INSTALL_LOCK, …)` の経路と、stage 版 5bd6cf9 の配布物に `.pdh-install.lock` が無いことを `git show`・`git ls-tree` で測る。違えば実装を止めて報告する
  basis: install.py を足した最初の commit dafe7f26 から `.pdh-install.lock` を書き（`git log -S`）、今の build_plan は 736行で lock を必ず plan に加える。stage 版 5bd6cf9 は dafe7f26 の祖先で、その木（410ファイル）に `pdh-install.lock` の文字列が無い（`git grep`）
- [x] 仮定: `git status --porcelain --ignored -z -- <ディレクトリ>` が、ディレクトリの下の Git が無視するファイルを返す（今の `retire_stage_distribution` が頼っている）。AC 2 の (3) の試験で観察する
  basis: AC 2 の (3) の local-generated.txt で git status --porcelain --ignored が「!! <パス>」を返し、installer が止まった（test_stage_update_skill_refuses_dirty_directories）
- [x] AC 5: 候補版で `git diff --name-only main...HEAD` を打つ。照合: `tickets/` の外は `install.py` と `tests/` の下だけ。失敗の兆し: ほかのファイル（`github-bot/` を含む）が出る
  basis: git diff --name-only main...HEAD で tickets/ の外は install.py と tests/test_install_minimal.py だけ（evidence.md の AC 5 の行）
- [x] AC 6: 候補版で `next` が起こす `bash scripts/test-all.sh` を待つ。照合: 終了値0、`tests/test_install_minimal.py` の既存の試験の関数が初回合意の版から変わっていない（足した関数を除き ast で比べる）。失敗の兆し: 既存の試験の失敗か書き換え
  basis: suite-2 が be09e5d2 で終了値0、既存の試験の関数は ast で変わっていない（evidence.md の AC 6 の行）
