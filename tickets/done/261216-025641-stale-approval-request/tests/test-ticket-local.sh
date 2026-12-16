#!/usr/bin/env bash
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd -P)
root=$(git -C "$here" rev-parse --show-toplevel)
cd "$root"
mkdir -p tmp
stage=$(mktemp -d "$root/tmp/stale-approval.XXXXXX")
mkdir -p "$stage/pdh" "$stage/tests/gate"
cp -R scripts checks skills "$stage/pdh/"
cp tests/gate/test_pdh*.py "$stage/tests/gate/"
if [[ -n ${GATE_SCRIPTS_REVISION:-} ]]; then
    git archive "$GATE_SCRIPTS_REVISION" scripts | tar -x -C "$stage/pdh"
fi
cd "$stage"
PYTHONPATH="$stage/tests/gate" python3 -B - <<'PY'
import subprocess
import unittest

from test_pdh_status import Fixture, HUMAN, WORK


class StaleApprovalTicketTest(Fixture):
    def test_close_as_withdrawal_after_refreshing_the_candidate(self):
        self.build("approval")
        self.asked("approval")
        self.write("app.txt", "new candidate\n")
        revised = self.commit("Change the product after opening the approval request")
        self.evidence((), revised)
        self.commit("Refresh the evidence")
        subprocess.run(["bash", "scripts/test-all.sh"], cwd=self.repo, check=True)
        self.write(f"{WORK}/suite-pass", self.git("rev-parse", "HEAD") + "\n")
        self.commit("Record the passing fixture suite")
        code, _, output = self.request("close", "Q1", "取り下げ。承認ではない")
        self.assertEqual(code, 0, output)

        result = self.pdh("next")
        output = result.stdout + result.stderr
        self.assertNotIn("reason=answered", output.splitlines()[0], output)
        self.assertEqual(result.returncode, HUMAN, output)
        self.assertIn("step=PDH-close-ticket", output.splitlines()[0], output)
        self.assertIn("waiting=human", output.splitlines()[0], output)
        self.assertRegex(output, r"(?m)^needs: .*request open")


unittest.main()
PY
