"""Read-only reports are often piped into head; that must not look like a crash."""
import signal
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = (("knowledge_registry.py", "--json"), ("knowledge_coverage.py", "--json"),
           ("course_audit.py", "courses/vi-vn-grade-1-math"), ("verify_links.py",))


@unittest.skipUnless(hasattr(signal, "SIGPIPE"), "this system has no SIGPIPE")
class ClosedPipeTests(unittest.TestCase):
    def test_reader_that_closes_early_leaves_no_traceback(self):
        for name, *arguments in REPORTS:
            with self.subTest(name=name):
                child = subprocess.Popen([sys.executable, "-B", str(ROOT / "tools" / name), *arguments],
                                         cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                child.stdout.close()
                errors = child.stderr.read().decode()
                child.stderr.close()
                self.assertNotEqual(child.wait(timeout=20), 0, "an unread report must not count as a pass")
                self.assertEqual(errors, "")


if __name__ == "__main__":
    unittest.main()
