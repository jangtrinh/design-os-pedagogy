# Changelog (`design-os-pedagogy`)

All notable changes to `design-os-pedagogy` are documented in this file.

## [Unreleased]

### Added
- CI runs the self-check, the test suite, the registry, the link audit and the course audit on Python 3.10 and 3.14.
- `verify_links.py` reports a page under `docs/` that links outside the published site and prints the address to use. It also checks this repository's own GitHub links against the local files.
- `self_check.py` checks that the plugin manifests share one description, that guides name only programs that exist, and that both copies of `llms.txt` agree.

### Changed
- The plugin manifests, the skill, the cookbook, `llms.txt` and `CONTRIBUTING.md` describe what the repository contains: the library, the fraction rehearsal and the Grade 1 maths course.
- `README.vi.md` covers everything the English README does.
- The course audit requires ten one-point questions in each sample exam. A printed sum or comparison must use the question kind that recomputes it.
- `run_rehearsal.py` keeps sessions inside the project only in `.data`. Folders outside the project work as before.

### Fixed
- Eleven links on the published documentation pages work without JavaScript.
- The registry, coverage and course reports fail when the library has no records.
- The library and course tools name `requirements.txt` when a package is missing, and `render_course.py` reports a wrong folder without a traceback.

## [1.0.0] - 2026-10-14

### Added
- Standardized **AI-Ready Repository Delivery Package** (`.claude-plugin`, `.codex-plugin`, `.agents/plugins`, `.factory-plugin`).
- Added `/doctor` diagnostic command (`commands/doctor.md`, `prompts/doctor.md`) and offline `scripts/self_check.py`.
- Added 12-Section Editorial `README.md`, `PRIVACY.md`, `docs/cookbook.md`, and 13-engine `DESIGN:OS` ecosystem cross-links.
