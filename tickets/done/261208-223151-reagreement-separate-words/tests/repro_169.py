"""Print status/next at the turns that show the re-agreement form, and at the initial agreement for contrast.

usage: python3 -B probe_reagree.py <root with pdh/scripts and tests/gate>
"""
import sys, unittest
from pathlib import Path
ROOT = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0, str(ROOT / "tests/gate"))
import test_pdh_status as t

class Probe(t.Fixture):
    def show(self, label):
        for command in ("status", "next"):
            r = self.pdh(command)
            lines = [l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(("goal: ", "note: "))]
            print(f"===== {label}: {command} (rc={r.returncode})")
            print("\n".join(lines))

    def test_1_changed_scope(self):
        self.build()
        self.write(f"{t.WORK}/scope.md", "- 別の条件\n")
        self.commit("Change the scope without asking")
        self.show("1 scope changed after the agreement")

    def test_2_changed_brief(self):
        self.build()
        self.write("product-brief.md", "# Brief\n\n変えた説明\n")
        self.commit("Change the brief without asking")
        self.show("2 brief changed after the agreement")

    def test_3_open_range_after_reagreement(self):
        self.build("product", "suite", "approval")
        criteria = ("一覧に名前などを表示する", "詳細に日付などを表示する")
        self.write(f"{t.WORK}/scope.md", "".join(f"- {ac}\n" for ac in criteria))
        self.write(f"{t.WORK}/progress.md", "".join(f"- ac-check | {ac} | 画面 | 表示できる\n" for ac in criteria), append=True)
        revision = self.commit("Revise the scope with open AC ranges")
        self.write(f"{t.WORK}/progress.md",
                   f"- re-agreement | {self.agreed} | {revision} | 範囲変更 | 維持 | 改訂 | Q2=1 改訂\n", append=True)
        self.commit("Record the re-agreement")
        self.show("3 open AC range after a re-agreement")

    def test_4_initial_agreement(self):
        self.build("agreement")
        self.show("4 initial agreement (for contrast)")

unittest.main(argv=["probe"], verbosity=0)
