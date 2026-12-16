"""A listed file that exists but cannot be read is not a missing file (KCI-SIM-06).

check_artifact reports A_MISSING_FILE only when a listed path does not exist (FileNotFoundError). Any other
OSError while reading a listed file (permission denied, an I/O error) is reported as A_FILE_UNREADABLE, so an
environment problem is never presented as a gap in the closed-world inventory."""
import errno
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from conformance import artifact_rules
from conformance.schema_check import MANIFEST_SCHEMA, RECORD_SCHEMA, load_validator

ROOT = Path(__file__).resolve().parent.parent.parent
VALID_TREE = ROOT / "examples/artifact/valid/02-record-with-supporting-file"
SUPPORTING = "records/scripts/s1-basic.json"
RECORD = "records/scenario-001.json"


class UnreadableFileTests(unittest.TestCase):
    def setUp(self):
        self.records = load_validator(ROOT, RECORD_SCHEMA)
        self.manifests = load_validator(ROOT, MANIFEST_SCHEMA)
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.tree = Path(self.tmp) / "tree"
        shutil.copytree(VALID_TREE, self.tree)

    def check(self):
        return artifact_rules.check_artifact(str(self.tree), self.manifests, self.records)[0]

    def check_with_read_error(self, failing_rel, error):
        real = artifact_rules.read_regular

        def read_regular(root, rel):
            if rel == failing_rel:
                raise error
            return real(root, rel)

        with mock.patch.object(artifact_rules, "read_regular", side_effect=read_regular):
            return self.check()

    def test_permission_denied_on_a_supporting_file_is_unreadable_not_missing(self):
        error = PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        self.assertEqual(self.check_with_read_error(SUPPORTING, error), ["A_FILE_UNREADABLE"])

    def test_permission_denied_on_a_record_is_reported_once(self):
        error = PermissionError(errno.EACCES, os.strerror(errno.EACCES))
        self.assertEqual(self.check_with_read_error(RECORD, error), ["A_FILE_UNREADABLE"])

    def test_io_error_is_unreadable_not_missing(self):
        error = OSError(errno.EIO, os.strerror(errno.EIO))
        self.assertEqual(self.check_with_read_error(SUPPORTING, error), ["A_FILE_UNREADABLE"])

    def test_absent_file_is_still_missing(self):
        (self.tree / SUPPORTING).unlink()
        self.assertEqual(self.check(), ["A_MISSING_FILE"])

    def test_absent_directory_is_still_missing(self):
        shutil.rmtree(self.tree / "records/scripts")
        self.assertEqual(self.check(), ["A_MISSING_FILE"])

    @unittest.skipUnless(hasattr(os, "geteuid") and os.geteuid() != 0,
                         "needs a POSIX user without the right to read every file (not root)")
    def test_file_without_read_permission_on_disk(self):
        path = self.tree / SUPPORTING
        path.chmod(0)
        self.addCleanup(path.chmod, 0o644)
        self.assertEqual(self.check(), ["A_FILE_UNREADABLE"])


if __name__ == "__main__":
    unittest.main()
