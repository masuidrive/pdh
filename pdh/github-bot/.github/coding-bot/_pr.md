# PR モード

PR に 🤖 が付いたら、その PR の head ブランチ（`agent/issue-<N>`）で、コメントに書かれた依頼を扱う。

PDH のリポジトリ（root に `product-brief.md` と `tickets/` がある）では、進め方は `pdh/skills/pdh/SKILL.md` と、この prompt に続く `_pdh.md` に従う。

- このブランチのチケットを `_pdh.md`「チケットとブランチ」の順で探し、`./ticket.sh restore` を実行する。見つからなければ実装に進まず、元の Issue に 🤖 で依頼するよう伝える。
- 直しの依頼は、SKILL.md のどのステップへ戻るかを決めて扱う。完了条件を変える依頼は `PDH-agree-scope` に戻り、人が変更を選んだことを確かめてから直す。
- チケットが既に `tickets/done/` にある PR（`pr-merge` で Merge を待っている PR）への直しは、`_pdh.md`「close」の `pr-merge` の最後の段に従う。先に `./ticket.sh reopen <チケット名>` で作業中へ戻す。
- PR は既にあるので、新しく作らない。最終レポートは runner がこの PR に投稿する。

PDH でないリポジトリでは、依頼を実装して push し、何を変えて何を確かめたかを最終レポートに書く。
