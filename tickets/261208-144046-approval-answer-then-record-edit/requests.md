## Q1 open | human | 2026-12-08T14:49:17Z#human-agreement | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    
    ## 何が起きていて、何を決めてほしいか
    
    完了承認の返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に `checklist.md` か `ticket.md` を書き換えて commit すると、`pdh.py status` と `pdh.py next` が `waiting=human` に戻り、同じ承認を新しい番号で聞き直させます。直す範囲と完了条件（AC）に合意をお願いします。
    
    ## 依頼者が言葉で決めた向き（写し）
    
    - GitHub issue 165 の本文:「本来は、記録だけを commit したあとも status は `waiting=agent`（返事を記録に反映する番）のままで、承認を聞き直させないはずです。製品か、承認の依頼に書いた内容が変わったときだけ、聞き直しに戻るべきです。」
    - 会話の Q373:「ある条件のときだけ起きるもの、毎回のチケットで起きるもの は直して。なるべく並行して」。12/08 の Q466=1 で GitHub issue 165〜168 を並行して進めることになった。
    - 依頼者の決まり「coding botは触らなくていい」。`github-bot/` は変えない。
    
    ## PM が解釈して足したこと
    
    - 「承認の依頼に書いた内容」は、完了承認の依頼の本文の材料（製品、`scope.md`・`evidence.md`・`suite-pass`、known-limits、チケットの試験）と読みました。返事のあとに変えても聞き直さないのは、依頼の材料に入らない `checklist.md`・`ticket.md` と、返事と承認を書く `requests.md`・`progress.md` だけにします。ほかのファイルが1つでも変われば、今までどおり聞き直します。
    - 初回合意の返事のあとの判定は変えません。
    
    ## このチケットが終わると
    
    coding agent に製品を作らせている人は、完了承認に一度答えれば済みます。agent が返事のあとに `checklist.md` か `ticket.md` を整えて commit しても、同じ承認をもう一度聞かれません。製品か、承認の依頼の材料が変わったときは、今までどおり聞き直されます。
    
    ## AC（全文）
    
    1. 完了承認の番で `pdh.py request open` が開いた人宛ての依頼への返事を `pdh.py request close` で記録したあと、`approval` の行を書く前に、返事を記録したあとに変わったファイル（commit していない変更を含む）がそのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` だけで、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、どちらも1行目に `waiting=agent` を返し、`missing:` でその返事を記録に反映していないと知らせる（`checklist.md` か `ticket.md` を書き換えて commit したあとも、完了承認を聞き直させない）
    2. 同じ返事を記録したあとに、そのチケットの `checklist.md`・`ticket.md`・`requests.md`・`progress.md` のほかのファイルが1つでも変わっていて（commit していない変更を含む）、`pdh.py status` と `pdh.py next` が完了承認の番（1行目の `step=PDH-close-ticket`）を返すときは、直す前と同じく、どちらも1行目に `waiting=human` を返し、`needs:` で `pdh.py request open` で番号を取って聞くよう案内する
    3. 1つ目の場面のあとに、`progress.md` に `approval` の行（完了承認の依頼が候補版として示した版の完全な commit SHA と人の返事）を書いて commit すると、`pdh.py status` と `pdh.py next` は1行目に `step=PDH-close-ticket` と `waiting=agent` と `next=./ticket.sh close` を返す
    
    ## 確かめたこと（main e520ae9 の scripts で作った使い捨ての repo）
    
    - 承認の返事を記録した直後は `waiting=agent`。`checklist.md` か `ticket.md` に1行足して commit すると、`status` も `next` も `waiting=human` に戻る（issue の再現。AC 1 は今は満たしていない）。
    - `evidence.md`・`suite-pass`・`docs/known-limits.md` を変えて commit したときも `waiting=human` に戻り、`request open` で聞くよう案内する（AC 2 は今も満たしている。直したあとも保つ）。
    - 返事のあとに `checklist.md` を commit し、依頼が示した候補版の SHA で `approval` の行を書くと、今も `status` と `next` は `next=./ticket.sh close` を返し、`pdh.py ready` も通る（AC 3 は今も満たしている）。
    - 確かめられなかった前提はありません。
    
    ## 今回やらないこと
    
    - 初回合意でも同じことが起きます。合意の返事を記録したあと、`first-agreement` の行の前に `ticket.md` を commit すると、合意を聞き直す番に戻ります（直す前の版で確かめた）。この issue を直すのに要らないので AC に入れず、起票の候補として監督に報告します。
    - 上の4つのほかのチケットの記録（`workers.json`・`coverage-results.json`・`decision.json`）が返事のあとに変わったときは、今までどおり聞き直します。
    - `github-bot/` は変えません。
    
    ## PM が決まりで選んだこと
    
    - AC の読み手の指摘のうち、`next` の1行目の形、完了承認の番にあるときという条件、出力で見える約束、commit していない変更の扱い、AC 3 に `next` を足すことは、AC を書き直して直しました。
    - 読み手が「依頼者が決めること」と挙げた点は、聞かずに AC のままにしました。返事のあとの `checklist.md` の変更（`[x]` を `[-]` にする編集を含む）を聞き直さずに通す点です。issue 165 の本文が、`checklist.md` の変更では聞き直させないのが本来と書いています。完了承認の依頼の材料は `evidence.md` の AC ごとの行で、`checklist.md` は入りません。`approval` の行を書いたあとの `checklist.md` の変更は、直す前の版でも照合が許しています。
    - 閉じる場面（`./ticket.sh close`）と GitHub の bot は AC に入れていません。今の版でも `ready` が通り、bot も同じ scripts を通るためです。
    - 合意の前の別案（`pdh.py next --alternatives`）は回していません。出力の形と終了コードの意味は変えず、DB のスキーマや外部が使う API・CLI の契約を変えないためです。
    
    ## 返し方
    
    - Q1=1 この AC で進める（推奨。issue 本文の「本来は」のとおりで、人が完了承認に答え直す手間と待ち時間を無くし、製品か依頼の材料が変わったときの聞き直しは保つため。Brief の費用の行「人が答えるのは、AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ」）
    - Q1=2 AC を直してほしい（直す所を書いてください。AC を直してから聞き直します）
    
    Q1=1 なら、記録してこのチケットを start し、実装に進みます。

## Q1 closed | human | 2026-12-08T14:51:21Z@397491b3eb10adaa22fe25ca416168a042783cef | PDH（GitHub issue 165）: 完了承認の返事のあとに checklist.md か ticket.md を commit しても承認を聞き直させない。完了条件（AC）に合意してください。
    Q500=1。監督の Claude が依頼者に代わって選んだ（依頼者の答えではない）。決めた決まり: 依頼者は会話の Q373 で、条件に当たると起きるバグを直すと決めた。Brief の費用の行（人が答えるのは AC の合意と完了の承認と、記録や Brief で答えが決まらない問いだけ）により、承認の材料が変わっていないのに聞き直させるのは費用になる。AC は Brief の許せない失敗『承認していない版で閉じられる』に触れない（製品と承認の依頼の材料が変われば今までどおり聞き直し、approval の行は候補版の SHA で照合し、checklist.md と ticket.md の変更は approval の行のあとなら直す前の版でも許している）。なお GitHub issue 165 の本文は監督が書いたもので、依頼者の言葉ではない。

