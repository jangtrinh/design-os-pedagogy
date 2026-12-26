"""A tool that cannot do its job says why; it neither passes nor prints a traceback."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COURSE = str(ROOT / "courses/vi-vn-grade-1-math")


def run(*arguments):
    result = subprocess.run([sys.executable, "-B", *arguments], cwd=ROOT, text=True, capture_output=True, timeout=20)
    return result.returncode, result.stdout + result.stderr


class ToolMessageTests(unittest.TestCase):
    def test_missing_package_is_named_with_the_file_that_installs_it(self):
        for name, *arguments in (("knowledge_registry.py",), ("knowledge_coverage.py",), ("course_audit.py", COURSE),
                                 ("render_course.py", COURSE), ("verify_links.py",), ("pedagogy_pipeline.py",)):
            with self.subTest(name=name):
                code, output = run("-S", "-E", str(ROOT / "tools" / name), *arguments)
                self.assertEqual(code, 2, output)
                self.assertIn("Install requirements.txt", output)
                self.assertNotIn("Traceback", output)

    def test_program_that_imports_a_tool_still_gets_the_original_error(self):
        for name in ("knowledge_registry", "knowledge_coverage", "course_audit", "render_course"):
            with self.subTest(name=name):
                code, output = run("-S", "-c", f"import tools.{name}")
                self.assertEqual(code, 1, output)
                self.assertIn("ModuleNotFoundError", output)

    def test_library_without_records_is_an_error_in_every_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / "00-system").mkdir()
            shutil.copyfile(ROOT / "00-system/metadata-schema.yaml",
                            Path(temporary) / "00-system/metadata-schema.yaml")
            for name, *arguments in (("knowledge_registry.py",), ("knowledge_coverage.py",),
                                     ("course_audit.py", COURSE)):
                with self.subTest(name=name):
                    code, output = run(str(ROOT / "tools" / name), *arguments, "--root", temporary)
                    self.assertEqual(code, 1, output)
                    self.assertIn("no records found", output)

    def test_wrong_course_folder_is_reported_without_a_traceback(self):
        for name in ("course_audit.py", "render_course.py"):
            with self.subTest(name=name):
                code, output = run(str(ROOT / "tools" / name), str(ROOT / "courses/absent"))
                self.assertEqual(code, 1, output)
                self.assertIn("INPUT: Course folder must exist", output)
                self.assertNotIn("Traceback", output)


if __name__ == "__main__":
    unittest.main()
