import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class UsageTest(unittest.TestCase):
    def test_deferred_evidence_in_scenarios_and_results(self):
        usage = (ROOT / "USAGE.md").read_text(encoding="utf-8")
        section = usage.split("## シナリオと実行結果\n", 1)[1].split("\n## ", 1)[0]
        for phrase in ("取り直すたびに費用か人の時間", "`deferred:`", "後にかかる費用や時間を書く",
                       "PDH-check-readiness で今の版の証拠に書き換え", "完了承認には進めない"):
            self.assertIn(phrase, section)
