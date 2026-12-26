"""The offline self-check must fail on a damaged installation, not only on a missing README."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
COPIED = (".claude-plugin", ".codex-plugin", ".factory-plugin", ".agents", "commands", "prompts", "scripts",
          "skills", "tools", "rehearsal", "courses", "bin", "docs/images/cover.png", "docs/cookbook.md",
          "docs/llms.txt", "README.md", "README.vi.md", "LICENSE", "PRIVACY.md", "SECURITY.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md",
          "CHANGELOG.md", "llms.txt", "requirements.txt", "run_rehearsal.py")


class SelfCheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in COPIED:
            source, target = ROOT / name, self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copyfile(source, target)

    def check(self):
        return subprocess.run([sys.executable, "-B", str(self.root / "scripts/self_check.py")],
                              text=True, capture_output=True, timeout=10)

    def rejects(self, *expected):
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout)
        for text in expected:
            self.assertIn(text, result.stderr)

    def edit(self, name, **changes):
        path = self.root / name
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(changes)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_complete_copy_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_each_plugin_manifest_is_required(self):
        for name in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".factory-plugin/plugin.json"):
            with self.subTest(name=name):
                content = (self.root / name).read_bytes()
                (self.root / name).unlink()
                self.rejects(name)
                (self.root / name).write_text("{}", encoding="utf-8")
                self.rejects(name, "name", "version")
                (self.root / name).write_bytes(content)

    def test_different_versions_are_reported_with_both_values(self):
        claude = ".claude-plugin/plugin.json"
        version = json.loads((self.root / claude).read_text(encoding="utf-8"))["version"]
        self.edit(".codex-plugin/plugin.json", version="9.9.9")
        self.rejects("versions differ", ".codex-plugin/plugin.json=9.9.9", f"{claude}={version}")

    def test_file_named_by_a_manifest_must_exist(self):
        (self.root / "docs/images/cover.png").unlink()
        self.rejects(".codex-plugin/plugin.json", "docs/images/cover.png")

    def test_path_in_a_manifest_must_stay_inside_the_repository(self):
        for path in ("", "/", "../"):
            with self.subTest(path=path):
                self.edit(".codex-plugin/plugin.json", skills=path)
                self.rejects(".codex-plugin/plugin.json")

    def test_empty_or_unnamed_skill_is_rejected(self):
        skill = self.root / "skills/design-os-pedagogy/SKILL.md"
        for content in ("", "# No front matter\n", "---\nname: other\ndescription: x\n---\n# Body\n",
                        "---\nname: design-os-pedagogy\ndescription: \"\"\n---\n# Body\n"):
            with self.subTest(content=content):
                skill.write_text(content, encoding="utf-8")
                self.rejects("skills/design-os-pedagogy/SKILL.md")

    def test_skill_with_windows_newlines_or_trailing_spaces_is_accepted(self):
        skill = self.root / "skills/design-os-pedagogy/SKILL.md"
        skill.write_bytes(b"---\r\nname: design-os-pedagogy \r\ndescription: x\r\n---\r\n# Body\r\n")
        self.assertEqual(self.check().returncode, 0, self.check().stderr)

    def test_manifests_that_describe_the_plugin_differently_are_reported(self):
        self.edit(".factory-plugin/plugin.json", description="Something else.")
        self.rejects("plugin descriptions differ", ".factory-plugin/plugin.json")
        self.edit(".factory-plugin/plugin.json", description=json.loads(
            (self.root / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["description"])
        self.edit(".claude-plugin/marketplace.json", metadata={"description": "Something else."})
        self.rejects("plugin descriptions differ", ".claude-plugin/marketplace.json")

    def test_guide_that_names_a_missing_command_is_reported(self):
        for name in ("CONTRIBUTING.md", "README.md", "README.vi.md", "docs/cookbook.md", "commands/doctor.md",
                     "prompts/doctor.md", "llms.txt", "skills/design-os-pedagogy/SKILL.md"):
            with self.subTest(name=name):
                content = (self.root / name).read_bytes()
                (self.root / name).write_bytes(content + b"\nRun `python3 tools/absent.py --all`.\n")
                self.rejects(f"{name} names a missing file: tools/absent.py")
                (self.root / name).write_bytes(content + b"\nRun `python3 ./tools/absent.py`.\n")
                self.rejects(f"{name} names a missing file: tools/absent.py")
                (self.root / name).write_bytes(content)

    def test_contributor_guide_lists_every_check_that_ci_runs(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        guide = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        commands = [step["run"].removeprefix("python ") for step in workflow["jobs"]["checks"]["steps"]
                    if step.get("run", "").startswith("python -B ")]
        self.assertEqual(len(commands), 5)
        for command in commands:
            with self.subTest(command=command):
                self.assertIn(f".venv/bin/python {command}\n", guide)

    def test_vietnamese_readme_states_every_number_of_the_english_one(self):
        english, vietnamese = (set(re.findall(r"(?<![\w.])\d[\d.]*\d", re.sub(
            r"\]\([^)]*\)|<[^>]*>", "", (ROOT / name).read_text(encoding="utf-8")))) for name in ("README.md", "README.vi.md"))
        self.assertGreater(len(english), 10)
        self.assertEqual(english - vietnamese, set())

    def test_published_index_for_agents_must_equal_the_one_in_the_repository(self):
        (self.root / "docs/llms.txt").write_text("Old copy\n", encoding="utf-8")
        self.rejects("docs/llms.txt differs from llms.txt")

    def test_missing_program_is_reported(self):
        for name in ("run_rehearsal.py", "rehearsal/data/fractions.vi.json", "tools/course_audit.py"):
            with self.subTest(name=name):
                content = (self.root / name).read_bytes()
                (self.root / name).unlink()
                self.rejects(name)
                (self.root / name).write_bytes(content)


if __name__ == "__main__":
    unittest.main()
