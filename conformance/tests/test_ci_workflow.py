"""The conformance workflow runs on every pull request and push to main and keeps its report (KCI-SIM-04).

A path filter on the workflow left commits that touch no filtered path, including the head of main, with no
conformance run, and the report was only printed to the job log. These tests read the workflow file as text
(standard library only): they show the workflow is set up to run and upload, not that a run passed.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "conformance.yml"
SHA_PIN = re.compile(r"^\s*-?\s*uses: ([\w.-]+/[\w.-]+)@([0-9a-f]{40}) # v\d+(\.\d+)*\s*$")


def _block(text, key):
    """The lines indented under a top-level `key:` line, up to the next top-level key."""
    m = re.search(rf"^{re.escape(key)}:[^\n]*\n((?:(?:[ \t]+[^\n]*|)\n)*)", text, re.MULTILINE)
    return m.group(1) if m else ""


class Triggers(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.on = _block(self.text, "on")

    def test_runs_on_pull_requests_pushes_to_main_and_dispatch(self):
        self.assertRegex(self.on, r"(?m)^  pull_request:")
        self.assertRegex(self.on, r"(?m)^  push:\n    branches: \[main\]")
        self.assertRegex(self.on, r"(?m)^  workflow_dispatch:")

    def test_no_path_filter(self):
        # A path-filtered check stays pending on a pull request that touches no filtered path.
        self.assertNotRegex(self.on, r"(?m)^\s+paths(-ignore)?:")


class Report(unittest.TestCase):
    def setUp(self):
        self.text = WORKFLOW.read_text(encoding="utf-8")

    def test_the_report_is_written_to_a_file(self):
        m = re.search(r"run: python -m conformance --out (\S+)", self.text)
        self.assertIsNotNone(m, "the report step must write the report with --out")

    def test_the_report_file_is_uploaded_even_when_the_run_fails(self):
        m = re.search(r"run: python -m conformance --out (\S+)", self.text)
        self.assertIsNotNone(m)
        steps = re.split(r"(?m)^      - ", self.text)
        upload = [s for s in steps if "actions/upload-artifact@" in s]
        self.assertEqual(len(upload), 1, "exactly one upload step")
        step = upload[0]
        self.assertRegex(step, rf"(?m)^\s+path: {re.escape(m.group(1))}\s*$")
        self.assertRegex(step, r"(?m)^\s+if: \$\{\{ !cancelled\(\) \}\}\s*$")
        self.assertRegex(step, r"(?m)^\s+if-no-files-found: error\s*$")

    def test_every_action_is_pinned_to_a_commit_sha(self):
        uses = [ln for ln in self.text.splitlines() if re.match(r"^\s*-?\s*uses:", ln)]
        self.assertTrue(uses)
        for line in uses:
            with self.subTest(line=line.strip()):
                self.assertRegex(line, SHA_PIN)


if __name__ == "__main__":
    unittest.main()
