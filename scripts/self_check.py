#!/usr/bin/env python3
"""self_check.py — Deterministic offline self-check for design-os-pedagogy."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

NAME = "design-os-pedagogy"

PLUGIN_JSON = (
    ".claude-plugin/plugin.json",
    ".codex-plugin/plugin.json",
    ".factory-plugin/plugin.json",
)

REQUIRED_JSON = (
    *PLUGIN_JSON,
    ".claude-plugin/marketplace.json",
    ".agents/plugins/marketplace.json",
    ".factory-plugin/marketplace.json",
)

GUIDES = (
    "README.md",
    "README.vi.md",
    "CONTRIBUTING.md",
    "llms.txt",
    "docs/cookbook.md",
    "commands/doctor.md",
    "prompts/doctor.md",
    f"skills/{NAME}/SKILL.md",
)

REQUIRED_FILES = (
    "README.md",
    "README.vi.md",
    "LICENSE",
    "PRIVACY.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "CHANGELOG.md",
    "llms.txt",
    "docs/llms.txt",
    "docs/cookbook.md",
    "commands/doctor.md",
    "prompts/doctor.md",
    "requirements.txt",
    "run_rehearsal.py",
    "rehearsal/data/fractions.vi.json",
    "rehearsal/static/index.html",
    "tools/knowledge_registry.py",
    "tools/knowledge_coverage.py",
    "tools/course_audit.py",
    "tools/render_course.py",
    "tools/verify_links.py",
    "tools/pedagogy_pipeline.py",
)


def plugin_issues(manifests: dict[str, dict]) -> list[str]:
    """Check what the hosts read: name, version, and the files a manifest points to."""
    issues = []
    for rel, data in manifests.items():
        missing = [key for key in ("name", "version", "description") if not data.get(key)]
        if missing:
            issues.append(f"{rel} has no {', '.join(missing)}")
        interface = data.get("interface")
        paths = [data.get("skills"), interface.get("logo") if isinstance(interface, dict) else None]
        for path in (path for path in paths if isinstance(path, str)):
            target = (ROOT / path).resolve()
            if target == ROOT or not target.is_relative_to(ROOT) or not target.exists():
                issues.append(f"{rel} points to a path that is missing or outside the repository: {path!r}")
    versions = {rel: data["version"] for rel, data in manifests.items() if data.get("version")}
    if len(set(map(str, versions.values()))) > 1:
        issues.append("plugin versions differ: " + ", ".join(f"{rel}={v}" for rel, v in versions.items()))
    return issues


def description_issues(manifests: dict[str, dict]) -> list[str]:
    """Every host shows one of these texts, so they must make the same promise."""
    texts = {}
    for rel, data in manifests.items():
        metadata = data.get("metadata")
        text = data.get("description") or (metadata.get("description") if isinstance(metadata, dict) else None)
        if text:
            texts.setdefault(str(text), []).append(rel)
    if len(texts) < 2:
        return []
    return ["plugin descriptions differ: " + " / ".join(", ".join(group) for group in texts.values())]


def guide_issues() -> list[str]:
    """A guide may only name programs that exist, and both copies of the agent index must agree."""
    issues, texts = [], {}
    for rel in (*GUIDES, "docs/llms.txt"):
        path = ROOT / rel
        texts[rel] = path.read_text(encoding="utf-8") if path.is_file() else ""
    for rel in GUIDES:
        for name in sorted(set(re.findall(r"(?<![\w/.-])(?:\./)?((?:[\w-]+/)*[\w-]+\.py)\b", texts[rel]))):
            if not any((ROOT / folder / name).is_file() for folder in ("", "tools", "scripts")):
                issues.append(f"{rel} names a missing file: {name}")
    if texts["docs/llms.txt"] != texts["llms.txt"]:
        issues.append("docs/llms.txt differs from llms.txt")
    return issues


def skill_issues(path: Path) -> list[str]:
    rel = path.relative_to(ROOT).as_posix()
    header = re.match(r"---\n(.*?)\n---\n\s*\S", path.read_text(encoding="utf-8"), re.DOTALL)
    if not header:
        return [f"{rel} is empty or has no front matter"]
    fields = {key: value.strip().strip("\"'") for key, value in
              re.findall(r"(?m)^(name|description):(.*)$", header.group(1))}
    issues = [f"{rel} has no {key}" for key in ("name", "description") if not fields.get(key)]
    if fields.get("name") and fields["name"] != path.parent.name:
        issues.append(f"{rel} is named {fields['name']}, but its folder is {path.parent.name}")
    return issues


def main() -> int:
    issues: list[str] = []
    manifests: dict[str, dict] = {}
    for rel in REQUIRED_JSON:
        p = ROOT / rel
        if not p.is_file():
            issues.append(f"missing JSON manifest: {rel}")
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                issues.append(f"manifest is not a JSON object: {rel}")
            else:
                manifests[rel] = data
        except Exception as exc:
            issues.append(f"invalid JSON in {rel}: {exc}")
    issues.extend(plugin_issues({rel: data for rel, data in manifests.items() if rel in PLUGIN_JSON}))
    issues.extend(description_issues(manifests))
    issues.extend(guide_issues())

    for rel in REQUIRED_FILES:
        p = ROOT / rel
        if not p.is_file() or p.stat().st_size == 0:
            issues.append(f"missing or empty required file: {rel}")

    skills = list((ROOT / "skills").glob("*/SKILL.md")) if (ROOT / "skills").is_dir() else []
    if not skills:
        issues.append("missing skills/<slug>/SKILL.md")
    for skill in skills:
        issues.extend(skill_issues(skill))

    if issues:
        for item in issues:
            print(f"FAIL: {item}", file=sys.stderr)
        return 1

    print(f"ok: {NAME} self-check passed ({len(REQUIRED_JSON)} manifests, "
          f"{len(REQUIRED_FILES)} files, {len(skills)} skill)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
