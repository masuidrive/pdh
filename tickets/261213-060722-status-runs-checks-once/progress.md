## 12/13 に今の main（2e511b3e）で測った、二重に起こす検査が status の時間に占める分

- 測った場面: GitHub issue 203 のチケットの `tests/compare-ready.py` と同じ木の組み方で、gate の試験の fixture に完了の承認を記録したあとの close の番のチケットを作り（`tests/gate/test_pdh_git_calls.py` の `build_close_ticket(1)`。coverage の検査が入る）、`pdh.py status` を打った。macOS。ほかの PM の作業と同時に走らせ、load average は 5.1〜6.0 だった。値は20回の中央値。
- 比べたもの: 今の main の `scripts/` と、試作（`scripts/pdh.py` の `run_ticket_checks` で、`quiet_ready` のときに `verify-checklist.sh` と `verify-coverage.sh` も飛ばす1行の変更）を交互に20回ずつ。
- `status` 1回: 今の main 1.737 秒（最小 1.699、最大 1.782）、試作 1.273 秒（最小 1.262、最大 1.322）。-0.46 秒（-27%）。`GIT_TRACE` で数えた git の process は 155 から 114（各版の20回で同数）。全40回で `step=PDH-close-ticket waiting=agent` を確かめ、20回の標準出力・標準エラー・終了コードは両方の版で1通りずつで、同じだった。
- 検査のスクリプトを1本ずつ打った時間: `verify-checklist.sh` 0.031 秒（git 3）、`verify-coverage.sh` 0.431 秒（git 38。bash から `pdh_coverage.py verify` を起こす）。差の 0.46 秒は、ほぼこの2本の1回分にあたる。
- `subprocess.Popen` の audit hook で数えると、今の main の `status`・`next`・`request open` は1回の呼び出しで `bash pdh/checks/verify-checklist.sh` と `bash pdh/checks/verify-coverage.sh` を2回ずつ起こし、試作は1回ずつだった。`check-headers.sh`・`ticket-name.sh` はどちらも1回。3つのコマンドの標準出力・標準エラー・終了コードは両方の版で同じだった。
- issue の本文の「約 0.3 秒」（12/12、issue 203 の直しの前、load average 5〜11）より大きい。直す価値は小さくないと見て、AC を作った。
- 測る道具は手元の作業場所に置いた（repo には入れていない）。evidence を取るときは、同じ形の測り方をチケットの `tests/` に置く。
