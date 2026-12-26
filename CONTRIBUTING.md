# Contributing to `design-os-pedagogy`

Thank you for contributing to **DESIGN:OS Agent Teacher**.

## Checks before a pull request

Run these from the repository root. CI runs the same commands.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python -B scripts/self_check.py
.venv/bin/python -B -m unittest discover -s tests
.venv/bin/python -B tools/knowledge_registry.py
.venv/bin/python -B tools/verify_links.py
.venv/bin/python -B tools/course_audit.py courses/vi-vn-grade-1-math
```

`knowledge_registry.py` prints warnings for older records. Errors must be zero.

## Guidelines

1. **No telemetry.** Do not add network calls, analytics or unpinned dependencies.
2. **Honest review status.** New records stay `unreviewed`. A person other than the author has to review a record before its status changes.
3. **Describe only what exists.** The plugin manifests share one description, and `scripts/self_check.py` fails when they differ or when a guide names a missing program.
4. **Short skill file.** Keep `skills/design-os-pedagogy/SKILL.md` under 150 lines. Put recipes in `docs/cookbook.md`.
5. **Conventional commits.** Use the `feat:`, `fix:`, `docs:` or `chore:` prefix.
