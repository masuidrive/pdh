#!/usr/bin/env bash
# issue 231 の場面: 完了承認の依頼を開いた commit に docs/known-limits.md の変更を amend でまとめ、閉じてから status と next を見る。
# GATE_SCRIPTS_REVISION に commit を渡すと、その版の scripts/ で回す（直す前の版は 8bd2577a）。
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
root=$(git -C "$here" rev-parse --show-toplevel)
cd "$root"
mkdir -p tmp
stage=$(mktemp -d "$root/tmp/stale-approval-amend.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/pdh" "$stage/tests/gate" "$stage/tmp"
cp -R scripts checks skills "$stage/pdh/"
cp tests/gate/test_pdh*.py "$stage/tests/gate/"
if [[ -n ${GATE_SCRIPTS_REVISION:-} ]]; then
    git archive "$GATE_SCRIPTS_REVISION" scripts | tar -x -C "$stage/pdh"
fi
cd "$stage"
export TMPDIR="$stage/tmp"
PYTHONPATH="$stage/tests/gate" python3 -B - <<'PY'
import unittest

from test_pdh_status import AGENT, HUMAN, NAME, Fixture


class StaleApprovalAmendTicketTest(Fixture):
    def test_answer_after_amending_known_limits_into_the_opening_commit(self):
        self.build("approval")
        code, lines, output = self.request("open", "この候補版で閉じてよいですか。")
        self.assertEqual(code, 0, output)
        self.assertIn("id=Q1 state=open to=human for=approval", lines[0])

        self.write("docs/known-limits.md", "\n- 依頼のあとに足した制約\n", append=True)
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "--no-edit")
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith(f"[{NAME}] 依頼 Q1 を開く:"))
        self.assertIn("docs/known-limits.md", self.git("show", "--name-only", "--format=", "HEAD").splitlines())

        code, _, output = self.request("close", "Q1", "Q1=1 閉じてよい")
        self.assertEqual(code, 0, output)
        for command in ("next", "status"):
            result = self.pdh(command)
            output = result.stdout + result.stderr
            first = output.splitlines()[0]
            self.assertNotIn("reason=answered", first, output)
            self.assertEqual(result.returncode, HUMAN, output)
            self.assertIn("step=PDH-close-ticket", first, output)
            self.assertIn("waiting=human", first, output)
            self.assertRegex(output, r"(?m)^needs: .*request open")
            self.assertNotIn("人の返事（Q1", output)
            if command == "status":
                self.assertIn("\nasked: none\n", output)


unittest.main()
PY
