## 完了条件

- `docs/known-limits.md` の「確かめていないこと」に `skills/pdh/SKILL.md` の token 数の行が無く、「受け入れた制約」に、known-limits の行の形（何が起きるか / 影響 / 回避 / 再判断条件 / 対象の画面やコード / 見張り）で次の4つを書いた1行がある: 初回合意の版と候補版の `skills/pdh/SKILL.md` を実際の tokenizer で数えた token 数、数えた手段（`claude -p --output-format json` の usage の差）とモデルの名前、Claude Code が要約のあとにスキルを付け直すときの切り方（本文の文字数（UTF-16 の単位）を 4 で割った値が 5,000 を超えるスキルだけを、先頭から 20,000 文字（切った印を含む）に切る）と確かめた Claude Code の版、その版で候補版の `skills/pdh/SKILL.md` が切られずに付け直されること。
- Claude Code 2.1.334 で、使い捨ての project に候補版の `skills/pdh/SKILL.md` をスキルとして置き、1つの会話の中でそのスキルを呼んでから `/compact` を打つと、要約のあとに付け直されたそのスキルの本文（会話の transcript の `invoked_skills` の中身）は、SKILL.md の本文の最後の文までを含み、切った印（`[... skill content truncated for compaction`）を含まない。
- 候補版の `skills/pdh/SKILL.md` に「時間の予算があれば開始時刻と人に戻す時点も控える。」の文が無い。
- 候補版の `skills/pdh/SKILL.md` の中断の文は、中断するときに `progress.md` に書くものを最後に動いた場面だけにし、ほか（基点・残る条件・再開時の一手・出した依頼）は記録（`progress.md` の `first-agreement` の行、`checklist.md` の `- [ ]` の行）と `pdh.py status`・`pdh.py request show` で読むと書いている。候補版の `USAGE.md` の「チケットの中身」の `progress.md` の項は、記録するものに「中断時の次の一手」を挙げず、中断時に最後に動いた場面を挙げる。
- start 済みで、初回合意と `checklist.md` の行があり、初回合意からの製品の差分がまだ無く、`progress.md` に中断の記録（基点・残る条件・再開時の一手・依頼の番号）が無いチケットで、`python3 pdh/scripts/pdh.py status` は1行目に `step=PDH-implement-change waiting=agent` を、`missing:` の行に `初回合意 <初回合意の完全な SHA> からの製品の差分` を、`next:` の行に `pdh.py next --request <依頼ファイル>` を出す。そのチケットで `pdh.py request open` で人に宛てた依頼を1件開くと、`status` は1行目に `waiting=human` を、`missing:` の行にその依頼の番号と件名を出し、`python3 pdh/scripts/pdh.py request show` はその依頼の番号と件名を出す。
- 初回合意の版から候補版までの差分に、`github-bot/` の下のファイルが無い。
