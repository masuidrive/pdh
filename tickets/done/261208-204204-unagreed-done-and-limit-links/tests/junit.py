"""unittest の試験を回し、JUnit XML を書く（この repo に pytest が無いので、pdh_coverage.py collect に渡すため）。

使い方: python3 junit.py <JUnit の出力先> <試験の名前か .py のパス>...
試験の名前は unittest の名前（例 tests.test_install_minimal）。.py のパスはそのファイルを読み込む。
"""
import importlib.util
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET


class Recorder(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = {}

    def mark(self, test, kind, text=""):
        # 一度落ちた試験は、あとの subTest が通っても落ちたままにする。
        if self.outcomes.get(test.id(), ("pass",))[0] in ("failure", "error"):
            return
        self.outcomes[test.id()] = (kind, text, test)

    def addSuccess(self, test):
        super().addSuccess(test)
        self.mark(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.mark(test, "failure", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self.mark(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.mark(test, "skipped", reason)

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            failed = issubclass(err[0], test.failureException)
            self.mark(test, "failure" if failed else "error", self._exc_info_to_string(err, test))

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.mark(test, "failure", "expected failure is not accepted as evidence")

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.mark(test, "failure", "unexpected success")


def load(spec):
    loader = unittest.defaultTestLoader
    if spec.endswith(".py"):
        path = Path(spec).resolve()
        module_spec = importlib.util.spec_from_file_location(path.stem, path)
        module = importlib.util.module_from_spec(module_spec)
        sys.modules[path.stem] = module
        module_spec.loader.exec_module(module)
        return loader.loadTestsFromModule(module)
    return loader.loadTestsFromName(spec)


def main(report, *specs):
    sys.path.insert(0, str(Path.cwd()))
    suite = unittest.TestSuite(load(spec) for spec in specs)
    result = unittest.TextTestRunner(resultclass=Recorder, verbosity=2).run(suite)
    root = ET.Element("testsuite", name="unittest", tests=str(len(result.outcomes)))
    for kind, text, test in result.outcomes.values():
        cls = type(test)
        case = ET.SubElement(root, "testcase", classname=f"{cls.__module__}.{cls.__name__}",
                             name=getattr(test, "_testMethodName", test.id()))
        if kind != "pass":
            ET.SubElement(case, kind, message=text.splitlines()[-1] if text else kind).text = text
    ET.ElementTree(root).write(report, encoding="utf-8", xml_declaration=True)
    return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
