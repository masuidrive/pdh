#!/usr/bin/env bash
# このチケットの AC に当たる試験を回し、JUnit XML を書く。使い方: bash run-junit.sh <JUnit の出力先>
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../.."
python3 -B "$here/junit.py" "$1" \
  tests.test_install_minimal.InstallerTest.test_update_from_before_suite_tree_check_warns_once \
  tests.test_install_minimal.InstallerTest.test_update_from_before_suite_tree_check_without_suite_helper \
  tests.test_install_minimal.InstallerTest.test_fresh_check_is_read_only_and_reapply_is_a_no_op \
  tests.test_install_minimal.InstallerTest.test_preserves_an_existing_suite_and_shows_the_same_helper_line_on_update \
  tests.test_install_minimal.InstallerTest.test_update_takes_the_former_entry_out_and_keeps_the_projects_text \
  "$here/verify-update.py"
