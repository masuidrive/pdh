"""Keep the default report prompt in INSTALL.md in sync with the distributed file."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReportPromptTest(unittest.TestCase):
    def test_install_documents_the_default_report_prompt_verbatim(self):
        install = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        section = install.split("## 完了承認の報告を設定する\n", 1)[1].split("\n## ", 1)[0]
        documented = section.split("```text\n", 1)[1].split("```", 1)[0]
        distributed = (ROOT / "scripts/report-prompt.txt").read_text(encoding="utf-8")
        self.assertEqual(documented, distributed)
