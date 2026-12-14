---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "SHELLOPTS を export した shell から worker を起こしても、spawn-worker.sh の nounset を worker の中の bash に渡さない（GitHub issue 215）"
created_at: "2026-12-13T23:55:13Z"
started_at: 2026-12-14T00:05:27Z # Do not modify manually
closed_at: 2026-12-14T00:21:58Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# SHELLOPTS を export した shell から worker を起こしても、spawn-worker.sh の nounset を worker の中の bash に渡さない

GitHub issue 215（本文は監督か PM が書いたもので、依頼者の言葉ではない）: `SHELLOPTS` を環境に export した shell から PDH の worker を起こすと、worker の CLI がその中で起こす bash に `nounset`（`set -u`）が付き、定義していない変数を読むコマンドが途中で落ちることがある見込み。

12/14 の依頼者の指示（監督から受け取った。そのまま）: 「両方ともコード量や副作用ないならなおして。」（両方は GitHub issue 212 と 215）。直す条件は、足すコードが少なく、ほかの振る舞いを変えないこと。依頼者の大きな目標は「pdhをsimpleにすることです。性能をおとさずに。」。依頼者の決まり「coding botは触らなくていい」により `github-bot/` は変えない。GitHub issue 213 のチケットの試験は壊さない。

起きる仕組み（直す前の版で確かめた。progress.md の `ac-check`）: bash は、起動時の環境に `SHELLOPTS` があると、それを export したままにし、そのあとの `set` の変更を子に渡す環境の値にも写す。`scripts/spawn-worker.sh` は自分のために `set -u` を打つので、呼び出し側が `SHELLOPTS` を export していると、worker の CLI が受け取る `SHELLOPTS` に `nounset` が足される。CLI の中の bash はそれを読み、`set -u` で動く。`SHELLOPTS` が export されていなければ起きない。

[完了条件](scope.md)
