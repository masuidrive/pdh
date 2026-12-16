"""AC「検査の特例」: pr-merge は SHA でない承認の値の1つとして扱われ、案内にも relabel にも特例が残らない。

配布元の tests/gate の Fixture（使い捨てのチケットの repo を作り、候補版の pdh.py を呼ぶ）を借りる。
test-ticket-local.sh が tools/test-shared-gate.sh と同じ一時ディレクトリを組み、その tests/gate に写して回す。
"""

import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_pdh_status as gate  # noqa: E402

MERGE = "pr-" + "merge"


class ApprovalWithoutMergeException(gate.Fixture):
    def test_merge_value_stops_like_any_value_that_is_not_a_revision(self):
        self.build("approval")
        guide = self.pdh("next").stdout
        self.assertNotIn(MERGE, guide)
        self.assertNotIn("GitHub の bot", guide)
        self.write(f"{gate.WORK}/progress.md", f"- approval | {MERGE} | https://example.invalid/pull/1\n", append=True)
        self.commit("Record the approval as the former bot did")
        output = self.expect("PDH-close-ticket", "agent", gate.AGENT, "完全な commit SHA")
        self.assertIn(f"今の値: {MERGE}", output)
        self.assertNotIn("と記録されている。版の照合はしていない", output)
        self.assertNotIn("./ticket.sh close", output)

    def test_relabel_keeps_the_former_merge_label(self):
        sys.path.insert(0, str(ROOT / "pdh" / "scripts"))
        import pdh_relabel
        former = "- 完了承認 | PR の Merge で受ける | Merge\n"
        self.assertEqual(pdh_relabel.progress(former), "- approval | PR の Merge で受ける | Merge\n")


if __name__ == "__main__":
    import unittest
    unittest.main()
