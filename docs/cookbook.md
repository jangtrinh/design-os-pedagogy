# Agent Teacher cookbook

Prompts for an AI agent that can read this repository, and commands to run from its root. Install the two packages in `requirements.txt` first for anything in `tools/`.

## Look something up

> Find what this library says about worked examples in primary school. Name each record you used and its review status.

```bash
.venv/bin/python -B tools/knowledge_coverage.py --stage S2
.venv/bin/python -B tools/knowledge_coverage.py --axis AX-04 --capability CAP-02
```

The report counts records by stage, axis and capability. It shows review status and never grants it.

## Draft a course

> Follow 90-agent-runtime/prompts/course-design-assistant.md to draft a six-week fractions unit for ages 10 to 11. Use docs/templates/course-blueprint.yaml as the output. List what an expert still has to check.

The agent writes the draft. This repository has no program that generates or validates a general course.

## Check the Grade 1 maths course

> Audit the Grade 1 maths course and explain what the audit does not check.

```bash
.venv/bin/python -B tools/course_audit.py courses/vi-vn-grade-1-math
.venv/bin/python -B tools/render_course.py courses/vi-vn-grade-1-math
```

The first command recomputes the answer keys. The second previews the teacher pages; add `--write` to update them. See [Course audit](course-audit.md).

## Rehearse a teaching move

```bash
python3 run_rehearsal.py --port 0
```

Open the address it prints. The app has three fraction cases in Vietnamese. See [Rehearsal contract](rehearsal-contract.md).

## Add a record to the library

> Write a module on wait time for stage S2 that meets the contract printed by the dry run. Keep it unreviewed.

```bash
.venv/bin/python -B tools/pedagogy_pipeline.py "Wait time" --stage S2 --archetype methods --dry-run
.venv/bin/python -B tools/pedagogy_pipeline.py "Wait time" --stage S2 --archetype methods --input /path/to/module.md
```

The second command prints a draft folder. Read it, then apply it with `--apply`. See [Publication](publication.md).

## Check the repository

```bash
python3 scripts/self_check.py
.venv/bin/python -B -m unittest discover -s tests
.venv/bin/python -B tools/knowledge_registry.py
.venv/bin/python -B tools/verify_links.py
```
