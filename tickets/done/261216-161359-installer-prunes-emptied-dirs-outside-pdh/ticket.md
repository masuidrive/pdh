---
priority: 2
base_branch: default  # Override base branch for start/close (default: use default_branch from config)
description: "PDH の更新で pdh/ の外のファイルを消すとき、中が空になったディレクトリも消す（GitHub issue 223）"
created_at: "2026-12-16T16:13:59Z"
started_at: 2026-12-16T16:21:14Z # Do not modify manually
closed_at: 2026-12-16T16:49:26Z # Do not modify manually
canceled_at: null # Do not modify manually
---

# PDH の更新で中が空になった pdh/ の外のディレクトリを消す

GitHub issue 223（本文は依頼者の側が書いたもの）: stage 版の配置から今の配置へ更新すると、`install.py` は stage 版の `scripts/checks/bin/pdh-stage-skill-sections.sh` を消す。そのディレクトリにほかのファイルが無ければ、`scripts/checks/bin` は空のまま製品に残る。`pdh/` の下の空のディレクトリは GitHub issue 219 のチケット（`tickets/done/261216-031125-installer-prunes-emptied-dirs/`）で消すようにしたが、そのチケットは合意どおり `pdh/` の外のディレクトリを消さない。issue は旧配置の `scripts/pdh-checks/…` も同じ道を通ると読んで、再現はしていないと書いている。

今の main で両方を再現した（progress.md の ac-check）。`install.py` の `Plan.apply` は、消したファイルの親を消す処理を `pdh/` の下の名前にだけ当てている。

依頼者の言葉は「バグチケは全部進めて」（監督が渡した）。監督の指示で、消すのは `install.py` が自分で消したファイルの親のうち、空になったディレクトリだけに限る（製品が置いたファイルやディレクトリは消さない）。足すコードは AC に要る最小にする。

[完了条件](scope.md)
