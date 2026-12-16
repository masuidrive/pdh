#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
root=$(git -C "$here" rev-parse --show-toplevel)
cd "$root"
mkdir -p tmp
stage=$(mktemp -d "$root/tmp/stale-agreement.XXXXXX")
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

from test_pdh_status import AGENT, CRITERION, Fixture, HUMAN, WORK


class StaleAgreementTicketTest(Fixture):
    def test_answer_after_revising_the_scope_and_ac_check(self):
        self.ticket(started="null")
        self.write(f"{WORK}/scope.md", f"- {CRITERION}\n")
        self.write(f"{WORK}/checklist.md", "## 利用場面の試験計画\n")
        progress = f"{WORK}/progress.md"
        self.write(progress, f"- ac-check | {CRITERION} | 一覧の画面 | 表示できる\n"
                   "- ac-read | 利用者が結果を見られる | 指摘なし | 直しなし\n")
        self.commit("File the ticket and record the AC checks")
        code, lines, output = self.request("open", "この AC で進めてよいですか。")
        self.assertEqual(code, AGENT, output)
        self.assertIn("id=Q1 state=open to=human for=human-agreement", lines[0])

        criterion = "利用者が一覧の件数を確認できる"
        self.write(f"{WORK}/scope.md", f"- {criterion}\n")
        previous = (self.repo / progress).read_text()
        self.write(progress, previous.replace(f"ac-check | {CRITERION}", f"ac-check | {criterion}"))
        self.commit("Revise the AC and its check")
        code, _, output = self.request("close", "Q1", "Q1=1 進める")
        self.assertEqual(code, AGENT, output)

        for command in ("next", "status"):
            result = self.pdh(command)
            output = result.stdout + result.stderr
            first = output.splitlines()[0]
            self.assertNotIn("reason=answered", first, output)
            self.assertEqual(result.returncode, HUMAN, output)
            self.assertIn("step=PDH-agree-scope", first, output)
            self.assertIn("waiting=human", first, output)
            self.assertRegex(output, r"(?m)^needs: .*request open")
            self.assertNotIn("人の返事（Q1", output)
            self.assertNotIn("合意なら `- first-agreement | 完全SHA | 人の明示回答` を", output)
            if command == "status":
                self.assertIn("\nasked: none\n", output)


unittest.main()
PY
