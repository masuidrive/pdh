"""The ticket.sh that PDH ships, the tests' choice of ticket.sh, and the script that replaces the copy."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COPY = ROOT / "integration/ticket.sh"
RECORD = ROOT / "integration/ticket.sh.upstream"
# Stands in for curl: logs each call, serves the commit and ticket.sh from FAKE_CURL_DIR, or fails without it.
FAKE_CURL = r"""#!/usr/bin/env bash
printf '%s\n' "$*" >> "$FAKE_CURL_LOG"
[[ -n ${FAKE_CURL_DIR:-} ]] || exit 7
url= out=/dev/stdout
while (($#)); do
  case $1 in
    -o) out=$2; shift ;;
    https://*) url=$1 ;;
  esac
  shift
done
case $url in
  https://api.github.com/*) cat "$FAKE_CURL_DIR/commit" > "$out" ;;
  https://raw.githubusercontent.com/*) cat "$FAKE_CURL_DIR/ticket.sh" > "$out" ;;
  *) exit 22 ;;
esac
"""


def record(path):
    fields = {}
    for line in path.read_text().splitlines():
        if line and not line.startswith("#"):
            key, value = line.split(": ", 1)
            fields[key] = value
    return fields


class BundledTicketTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name)
        self.log = self.work / "curl.log"
        (self.work / "bin").mkdir()
        curl = self.work / "bin/curl"
        curl.write_text(FAKE_CURL)
        curl.chmod(0o755)

    def run_script(self, script, *args, **extra):
        env = {key: value for key, value in os.environ.items() if key != "PDH_TICKET_SH"}
        env.update(PATH=f"{self.work / 'bin'}{os.pathsep}{os.environ['PATH']}", FAKE_CURL_LOG=str(self.log), **extra)
        # From the scratch directory, so that a stray relative write cannot land in this checkout.
        return subprocess.run(["bash", str(script), *args], cwd=self.work, capture_output=True, text=True, env=env)

    def test_tests_use_the_copy_and_fetch_nothing_without_pdh_ticket_sh(self):
        result = self.run_script(ROOT / "tools/ticket-sh.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, f"{COPY}\n")
        self.assertFalse(self.log.exists(), "tools/ticket-sh.sh reached for the network")

    def test_tests_use_the_file_named_in_pdh_ticket_sh(self):
        own = self.work / "own-ticket.sh"
        own.write_text("#!/usr/bin/env bash\n")
        result = self.run_script(ROOT / "tools/ticket-sh.sh", PDH_TICKET_SH=str(own))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, f"{own}\n")
        missing = self.run_script(ROOT / "tools/ticket-sh.sh", PDH_TICKET_SH=str(self.work / "missing"))
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("PDH_TICKET_SH", missing.stderr)
        self.assertFalse(self.log.exists())

    def test_copy_is_the_unchanged_upstream_file_of_the_recorded_commit(self):
        fields = record(RECORD)
        self.assertEqual(sorted(fields), ["commit", "repository", "sha256"])
        self.assertEqual(fields["repository"], "masuidrive/ticket.sh")
        self.assertRegex(fields["commit"], r"^[0-9a-f]{40}$")
        # Only tools/update-ticket-sh.sh writes the copy, and it records the copy's digest with the commit.
        self.assertEqual(hashlib.sha256(COPY.read_bytes()).hexdigest(), fields["sha256"],
                         "integration/ticket.sh differs from the upstream file; replace it with tools/update-ticket-sh.sh")
        mode = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--stage", "--", "integration/ticket.sh"],
                              capture_output=True, text=True, check=True).stdout.split()[:1]
        self.assertEqual(mode, ["100755"])

    def test_update_rewrites_the_copy_and_the_record_and_commits_nothing(self):
        checkout = self.work / "pdh"
        (checkout / "tools").mkdir(parents=True)
        shutil.copy2(ROOT / "tools/update-ticket-sh.sh", checkout / "tools")
        shutil.copytree(ROOT / "integration", checkout / "integration")
        for args in (["init", "--initial-branch=main"], ["add", "-A"],
                     ["-c", "user.name=PDH test", "-c", "user.email=pdh@example.invalid", "commit", "-m", "copy"]):
            subprocess.run(["git", "-C", str(checkout), *args], check=True, capture_output=True)
        served = self.work / "served"
        served.mkdir()
        commit = "0123456789abcdef0123456789abcdef01234567"
        (served / "commit").write_text(commit)
        newer = COPY.read_bytes() + b"# a later upstream line\n"
        (served / "ticket.sh").write_bytes(newer)

        result = self.run_script(checkout / "tools/update-ticket-sh.sh", "v9", FAKE_CURL_DIR=str(served))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.log.read_text().splitlines()
        self.assertEqual(len(calls), 2, calls)
        self.assertIn("https://api.github.com/repos/masuidrive/ticket.sh/commits/v9", calls[0])
        self.assertIn(f"https://raw.githubusercontent.com/masuidrive/ticket.sh/{commit}/ticket.sh", calls[1])
        copy = checkout / "integration/ticket.sh"
        self.assertEqual(copy.read_bytes(), newer)
        self.assertTrue(os.access(copy, os.X_OK))
        self.assertEqual(record(checkout / "integration/ticket.sh.upstream"),
                         {"repository": "masuidrive/ticket.sh", "commit": commit,
                          "sha256": hashlib.sha256(newer).hexdigest()})
        status = subprocess.run(["git", "-C", str(checkout), "status", "--short"],
                                capture_output=True, text=True, check=True).stdout
        self.assertEqual(sorted(status.splitlines()),
                         [" M integration/ticket.sh", " M integration/ticket.sh.upstream"])

        # A file that is not ticket.sh leaves both files as they were.
        (served / "ticket.sh").write_text("<!DOCTYPE html>\n")
        refused = self.run_script(checkout / "tools/update-ticket-sh.sh", FAKE_CURL_DIR=str(served))
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("is not the script PDH runs", refused.stderr)
        self.assertEqual(copy.read_bytes(), newer)


if __name__ == "__main__":
    unittest.main()
