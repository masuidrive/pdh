## 利用場面の試験計画
- [x] AC1: 製品の人が PDH を導入して commit した使い捨ての製品で、配布元から `github-bot/` の下（`.devcontainer`、`.github/workflows`、`.github/coding-bot/engines` の3ファイル）を `git rm -r` で消した版へ `install.py --target <製品>` で更新する。照合: 出力が3つの `delete` と lock の `update` だけで今と同じ行、`pdh/github-bot` がディスクに無く `pdh/` は残る、commit のあとの `--check` が「PDH already up to date」。失敗の印: `find pdh/github-bot -type d` が1つでも返す、出力に新しい種類の行が出る
  basis: 使い捨ての配布元と製品で直す前の main（7ffbfb85）と比べた（coverage の issue-scene-update）。直す前は6つのディレクトリが残り、この版は出力が同じ4行、`--check` が「PDH already up to date」、`pdh/github-bot` が無い。`test_snapshot_retirement_prunes_empty_github_bot_directories` が 5d2fcbc1（main を取り込んだ版）で pass
- [x] AC1: 同じ更新でディレクトリを消せない場面（消すファイルの入った親ディレクトリの rmdir が `OSError` を出すよう差し込む）。照合: 終了コード 0 で「PDH installation stopped」が出ず、ファイルは消え、そのディレクトリは残る。失敗の印: 更新が失敗と表示される、消したファイルが戻る
  basis: `test_install_succeeds_when_a_retired_assets_directory_cannot_be_removed` が 5d2fcbc1（main を取り込んだ版）で pass（`Path.rmdir` に `PermissionError` を差し込み、`main()` が 0、stderr は空、ファイルは消えディレクトリは残る）
- [x] AC2: 消すファイルと同じディレクトリに、配布物に残るファイル、`retain` になる書き換えたファイル、lock に無い製品のファイル、Git の無視するファイル、空のサブディレクトリがそれぞれある更新（`tests/test_install_minimal.py` の `test_snapshot_retirement_preserves_custom_content` と同じ並べ方を広げる）。照合: そのディレクトリと親が残り、残したものの中身が変わらない。もとから空だった `pdh/` の下の別のディレクトリと、`pdh/` の外で PDH が消すパスの親の空ディレクトリも残る。更新の前の `--check` のあと、どのディレクトリも残っている。失敗の印: 残すべきディレクトリが消える
  basis: `test_snapshot_retirement_preserves_custom_content` を広げて 5d2fcbc1（main を取り込んだ版）で pass（5種類の残るものがある5つのディレクトリ、もとから空の `pdh/already-empty`、`pdh/` の外の `scripts/checks/bin` が残り、更新の前の `--check` のあとも全部残る）
- [x] AC3: 消す予定のファイルが `pdh/` の下のディレクトリにあり、後の書き込みに失敗を差し込んだ更新（`test_apply_failure_restores_removed_assets_and_real_skill_directory` と同じ差し込み）。照合: 例外のあと消す予定のファイルが元の場所に元の中身で戻り、ディレクトリも残り、退避の場所が残らない。失敗の印: ファイルが戻らない、ディレクトリが無い
  basis: `test_apply_failure_restores_removed_assets_and_real_skill_directory` の消す予定のファイルを `pdh/obsolete/tools/old.sh` に移して 5d2fcbc1（main を取り込んだ版）で pass（ファイルが戻り、ディレクトリが残り、退避の場所が残らない）
- [-] 通常の試験: `bash scripts/test-all.sh` が通る
  basis: 全体試験は `pdh.py next` が最後の版で `scripts/test-all.sh` を回し、`suite-pass` の記録で確かめる（PDH-check-readiness）。この行では回さない
