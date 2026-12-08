"""2つ目の AC の例ごとに、起こし方と記録の有無を表にして、AC に書いた期待と照らす。

gate-junit.sh <report> <このファイルの絶対パス> で回す。test_pdh の使い捨ての製品を使う。
表は標準出力に `launch-table:` で始まる行で出す。
"""
import sys
import unittest

import test_pdh
from test_pdh import PRINT_SHELL

LINUX = sys.platform.startswith("linux")
OPTIONS = ("-E", "-T", "-C", "-f", "-O extglob", "-l", "--posix", "+B")
# (先頭の行, 手で打つ起こし方, 打つファイル, AC が言う記録の有無)。
# None は AC が例に挙げていない（表に出すだけ）。
CASES = (
    *((f"#!/bin/bash {option}", ("/bin/bash",), "scripts/test-all.sh", False) for option in OPTIONS),
    ("#!/usr/bin/env -S LC_ALL=C bash -eu", ("bash", "-e"), "scripts/test-all.sh", False),
    ("#!/usr/bin/env -S LC_ALL=C bash -eu", ("bash", "-eu"), "scripts/test-all.sh", True),
    ("#!/bin/bash -m", ("/bin/bash",), "scripts/test-all.sh", True),
    ("#!/bin/bash", ("bash",), "scripts/test-all.sh", False),  # PATH の先頭は別のファイルの bash
    ("#!/bin/sh", ("bash",), "scripts/test-all.sh", False),
    ("#!/bin/sh", ("sh",), "scripts/test-all.sh", True),
    ("#!/usr/bin/env bash", ("bash", "-e"), "scripts/test-all.sh", False),
    ("#!/usr/bin/env bash", ("bash",), "scripts/test-all.sh", True),
    ("#!/usr/bin/env bash", ("bash",), "test-all.sh", True),  # scripts/ の中で打つ
    ("#!/bin/bash -e -u", ("/bin/bash", "-e", "-u"), "scripts/test-all.sh", False if LINUX else True),
)


class LaunchTable(unittest.TestCase):
    def test_records_follow_the_ac_examples(self):
        fixture = test_pdh.GateTest()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        environment = fixture.suite_launch_environment()
        records = fixture.repo / ".git/pdh-suite"
        for number, (shebang, command, script, expected) in enumerate(CASES):
            with self.subTest(shebang=shebang, command=command, script=script):
                fixture.configure_launch_suite(shebang, PRINT_SHELL + f"# table case {number}\n")
                row = []
                for launcher, path in (((), f"./{script}"), (command, script)):
                    for saved in records.glob("*.txt"):
                        saved.unlink()
                    runs = fixture.suite_runs()
                    result = fixture.run_launch_suite(launcher, path, environment)
                    kept = len(list(records.glob("*.txt")))
                    row.append((" ".join([*launcher, path]), result.returncode, fixture.suite_runs() - runs, kept))
                print(f"launch-table: {sys.platform} | {shebang} | "
                      + " | ".join(f"{name}: rc={rc} body={body} record={kept}" for name, rc, body, kept in row))
                direct, manual = row
                # ./ が本体まで進んで通れば記録が残る。本体はどの回も1回だけ動く。
                if direct[1] == 0:
                    self.assertEqual((direct[2], direct[3]), (1, 1))
                self.assertEqual(manual[2], 1)
                if expected is not None:
                    self.assertEqual(manual[3], int(expected))
