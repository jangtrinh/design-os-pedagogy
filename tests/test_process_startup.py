"""Verify bounded startup and database preservation using actual child processes."""
import hashlib
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import test_rehearsal_process as server_tests

ROOT = Path(__file__).resolve().parents[1]


class StartupBoundaryTests(unittest.TestCase):
    def test_partial_stdout_cannot_extend_the_original_startup_deadline(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary)
            (fixture / "run_rehearsal.py").write_text(
                "import sys, time\n"
                "sys.stdout.write('Starting rehearsal without a newline')\n"
                "sys.stdout.flush()\n"
                "time.sleep(30)\n", encoding="utf-8")
            case = server_tests.RehearsalProcessTests(
                "test_restart_preserves_committed_session_and_idempotency")
            children = []
            original_popen = subprocess.Popen

            def record_child(*args, **kwargs):
                child = original_popen(*args, **kwargs)
                children.append(child)
                return child

            started = time.monotonic()
            try:
                with patch.object(server_tests, "ROOT", fixture), patch.object(
                        server_tests.subprocess, "Popen", side_effect=record_child):
                    with self.assertRaisesRegex(AssertionError, "did not announce"):
                        case.launch(fixture / "data")
            finally:
                case.doCleanups()
            self.assertLess(time.monotonic() - started, 15)
            self.assertEqual(len(children), 1)
            self.assertIsNotNone(children[0].poll())
            self.assertTrue(children[0].stdout.closed)
            self.assertTrue(children[0].stderr.closed)

    def test_corrupt_database_is_preserved_and_reported_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "rehearsal.sqlite3"
            target.write_bytes(b"This is not a SQLite database.\n")
            before = hashlib.sha256(target.read_bytes()).hexdigest()
            result = subprocess.run(
                [sys.executable, "-B", str(ROOT / "run_rehearsal.py"),
                 "--port", "0", "--data-dir", temporary], cwd=ROOT,
                text=True, capture_output=True, timeout=12)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Cannot start rehearsal", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), before)

    def test_port_held_by_another_program_is_refused_before_any_file_is_written(self):
        for address in ("127.0.0.1", "0.0.0.0"):
            with self.subTest(address=address), socket.socket() as holder, \
                    tempfile.TemporaryDirectory() as temporary:
                holder.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                holder.bind((address, 0))
                holder.listen()
                port = holder.getsockname()[1]
                data = Path(temporary) / "sessions"
                child = subprocess.Popen(
                    [sys.executable, "-B", str(ROOT / "run_rehearsal.py"),
                     "--port", str(port), "--data-dir", str(data)], cwd=ROOT,
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    output, errors = child.communicate(timeout=6)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.communicate()
                    self.fail(f"Started on a port already held by {address}")
                self.assertEqual(child.returncode, 1)
                self.assertEqual(output, "")
                self.assertIn(f"port {port} is already in use", errors)
                self.assertIn("--port 0", errors)
                self.assertFalse(data.exists())

    def test_sessions_inside_the_project_are_kept_only_in_its_private_folder(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary) / "project"
            shutil.copytree(ROOT / "rehearsal", project / "rehearsal", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copyfile(ROOT / "run_rehearsal.py", project / "run_rehearsal.py")
            for name in ("docs", "10-foundations", ".data"):
                (project / name).mkdir()
            (project / "link").symlink_to(project / "docs")
            before = sorted(project.rglob("*"))
            (Path(temporary) / "outside").mkdir()

            def start(folder):
                child = subprocess.Popen([sys.executable, "-B", str(project / "run_rehearsal.py"), "--port", "0",
                                          "--data-dir", str(folder)], cwd=project, text=True,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                timer = threading.Timer(10, child.kill)
                timer.start()
                try:
                    line = child.stdout.readline()
                    if line:
                        child.terminate()
                    return line, child.communicate()[1], child.returncode
                finally:
                    timer.cancel()

            folders = [Path(temporary) / "PROJECT/docs/x"] if (Path(temporary) / "PROJECT").exists() else []
            for folder in (*folders, "docs/sessions", "DOCS/sessions", "10-foundations/x", "10-FOUNDATIONS/x", "new", ".",
                           "docs/../docs/x", "link/x", ".database"):
                with self.subTest(folder=folder):
                    line, errors, code = start(folder)
                    self.assertEqual((line, code), ("", 2), errors)
                    self.assertIn(".data", errors)
                    self.assertEqual(sorted(project.rglob("*")), before)
            for folder in (Path(temporary) / "outside", Path(temporary) / "outside/new", ".data/pilot"):
                with self.subTest(folder=folder):
                    line, errors, _ = start(folder)
                    self.assertIn("http://127.0.0.1:", line, errors)
                    self.assertTrue((project / folder / "rehearsal.sqlite3").is_file())


if __name__ == "__main__":
    unittest.main()
