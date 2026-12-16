---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "gate の worker の試験の後始末は、process group に終わった process だけが残るときに macOS が返す PermissionError で止まらない（GitHub issue 211）"
created_at: "2026-12-13T16:21:59Z"
started_at: 2026-12-13T16:37:45Z # Do not modify manually
closed_at: 2026-12-13T17:11:03Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# gate の worker の試験の後始末は、process group に終わった process だけが残るときに macOS が返す PermissionError で止まらない

GitHub issue 211（本文は監督が書いたもので、依頼者の言葉ではない）: 全体試験（`bash scripts/test-all.sh`）の gate の試験 `tests/gate/test_pdh_status.py` の `NextTest.test_unreceived_suite_of_an_earlier_version_does_not_hold_the_readers` が、試験の中身ではなく後始末（`stop_workers`）の `os.killpg` で `PermissionError: [Errno 1] Operation not permitted` を出して ERROR になり、全体試験が失敗で終わることがある。12/14、GitHub issue 207 のチケットのあとの入れ替えの全体試験（macOS）の1回目で1回起きた。後始末は GitHub issue 208 のチケットで入った形（`pid.txt` の PID に SIGKILL、続けて同じ番号の process group に SIGKILL）で、`ProcessLookupError` だけを捕まえている。同じ後始末は `tests/gate/test_pdh_worker.py` の `WorkerTest` にもある。

12/14 に監督が起票し、すぐ直すと決めた（依頼者が 12/08 に決めた「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」に当たる。監督の選択で、依頼者の答えではない）。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」で、直す形はコードを減らすものを優先し、試験の数や全体試験の時間を増やさない。GitHub issue 208 の AC（後始末が `child-pid.txt` によらず supervisor とその子孫を止める）は壊さない。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。

[完了条件](scope.md)
