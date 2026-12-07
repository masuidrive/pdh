"""AC2: この版の PDH を install.py で使い捨ての製品に入れ、製品のルートで `bash pdh/checks/verify-checklist.sh` を打つ。

配布元は環境変数 REVISION（既定は HEAD）の版の clone。install.py は codex を PATH から外し、OPENAI_API_KEY を外して動かす。
引数を渡したときは、直す前の版（OLD_REVISION、既定は main 6375771）の checks/verify-checklist.sh と出力・終了コードを比べる。
一時ディレクトリはチケットの tmp/ の下に作り、消さずに残す（tmp/ は Git の無視対象）。
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(subprocess.run(["git", "-C", str(HERE), "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=True).stdout.strip())
REVISION = os.environ.get("REVISION", "HEAD")
OLD_REVISION = os.environ.get("OLD_REVISION", "6375771")
TMP = HERE.parent / "tmp"
CHECKLISTS = {
    "missing": None,
    "unchecked": "- [ ] 結果を確かめる。\n",
    "no-basis": "- [x] 結果を確かめた。\n",
    "decided": "- [x] 結果を確かめた。\n  basis: 表示に対象の名前がある。\n",
}


def run(command, cwd, env=None, check=False):
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=check)


def git(cwd, *args):
    return run(["git", *args], cwd, check=True).stdout


class ProductTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TMP.mkdir(exist_ok=True)
        base = Path(tempfile.mkdtemp(prefix="c2-", dir=TMP))
        source = base / "src"
        run(["git", "clone", "-q", "--no-checkout", str(REPO), str(source)], REPO, check=True)
        git(source, "checkout", "-q", git(REPO, "rev-parse", REVISION).strip())
        product = base / "product"
        product.mkdir()
        git(product, "init", "-q")
        git(product, "config", "user.name", "PDH Test")
        git(product, "config", "user.email", "pdh@example.invalid")
        git(product, "config", "commit.gpgsign", "false")
        (product / "README.md").write_text("# Product\n", encoding="utf-8")
        git(product, "add", "README.md")
        git(product, "commit", "-qm", "Product")
        env = {key: value for key, value in os.environ.items() if key != "OPENAI_API_KEY"}
        env["PATH"] = os.pathsep.join(d for d in env.get("PATH", "").split(os.pathsep)
                                      if d and not os.access(os.path.join(d, "codex"), os.X_OK))
        run([sys.executable, "-B", str(source / "install.py"), "--target", str(product)], base, env=env, check=True)
        for name, text in CHECKLISTS.items():
            ticket = product / "tickets" / name
            ticket.mkdir(parents=True)
            if text is not None:
                (ticket / "checklist.md").write_text(text, encoding="utf-8")
        git(product, "add", "--", "tickets")
        git(product, "commit", "-qm", "Tickets")
        old = base / "old-verify-checklist.sh"
        old.write_text(git(REPO, "show", f"{OLD_REVISION}:checks/verify-checklist.sh"), encoding="utf-8")
        cls.product, cls.old = product, old
        cls.head = git(product, "rev-parse", "HEAD").strip()

    def invoke(self, script, *args, phase=None):
        env = {key: value for key, value in os.environ.items() if key != "PDH_PHASE"}
        if phase is not None:
            env["PDH_PHASE"] = phase
        result = run(["bash", str(script), *args], self.product, env=env)
        return result.returncode, result.stdout, result.stderr

    def test_no_arguments_prints_usage(self):
        self.assertEqual(self.invoke("pdh/checks/verify-checklist.sh"),
                         (2, "", "Usage: bash pdh/checks/verify-checklist.sh TICKET_DIR\n"))

    def test_no_arguments_has_the_shape_of_ticket_name(self):
        code, out, err = self.invoke("pdh/checks/ticket-name.sh")
        self.assertEqual((code, out), (2, ""))
        self.assertRegex(err, r"^Usage: bash pdh/checks/ticket-name\.sh [^\n]+\n$")

    def test_no_arguments_in_the_test_phase_does_nothing(self):
        self.assertEqual(self.invoke("pdh/checks/verify-checklist.sh", phase="test"), (0, "", ""))

    def test_arguments_behave_as_before(self):
        for name in CHECKLISTS:
            for args in ((f"tickets/{name}",), (f"tickets/{name}", self.head)):
                for phase in (None, "ready"):
                    with self.subTest(ticket=name, args=len(args), phase=phase):
                        new = self.invoke("pdh/checks/verify-checklist.sh", *args, phase=phase)
                        self.assertEqual(new, self.invoke(self.old, *args, phase=phase))
                        self.assertEqual(new[0], 0 if name == "decided" else 1, new)


if __name__ == "__main__":
    unittest.main()
