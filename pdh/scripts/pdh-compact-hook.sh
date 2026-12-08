#!/bin/sh

[ -n "${PDH_WORKER:-}" ] && exit 0

printf '%s\n' 'PDH: 会話が要約された。Claude Code が要約のあとに付け直すスキルには合計の上限があり、PDH のスキルが付け直されないことがある。この会話で PDH のチケットを進めていて、PDH のスキルの本文が今の会話に無ければ、続ける前に pdh/skills/pdh/SKILL.md を読み直し、python3 pdh/scripts/pdh.py status を実行する。'
