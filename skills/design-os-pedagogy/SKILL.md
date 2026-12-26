---
name: design-os-pedagogy
description: "Use when looking up teaching methods or evidence by school stage, drafting a course or lesson, checking the Grade 1 Vietnamese maths course, running the local fraction teaching rehearsal, or adding a record to the DESIGN:OS Agent Teacher library."
---

# DESIGN:OS Agent Teacher (`design-os-pedagogy`)

Three things in one Python repository: a pedagogy knowledge library where every record carries its review status, a local app for rehearsing one teaching move on three authored fraction cases, and a Grade 1 Vietnamese maths course with an executable audit. Nothing in it calls a language model.

Paths below start at the repository root, two folders above this file.

## When to use

- "Find what the library says about worked examples in primary school, and which records are still unreviewed."
- "Draft a six-week fractions unit with the course design prompt and blueprint."
- "Audit the Grade 1 maths course and explain what the audit does not check."
- "Add this teaching routine to the library as an unreviewed draft."

## What to load when

| Task | Read | Run |
| :--- | :--- | :--- |
| Look something up | `00-navigation/MOC-Master.md`, then the records it links to | `tools/knowledge_coverage.py --stage S2` |
| Draft a course | `90-agent-runtime/prompts/course-design-assistant.md` and `docs/templates/course-blueprint.yaml` | Nothing. The blueprint has no validator |
| Check the Grade 1 course | `docs/course-audit.md` | `tools/course_audit.py courses/vi-vn-grade-1-math` |
| Rehearse a teaching move | `docs/rehearsal-contract.md` | `run_rehearsal.py --port 0` |
| Add a record | `docs/publication.md` and `00-system/pedagogical-authoring-spec.md` | `tools/pedagogy_pipeline.py "TOPIC" --stage S2 --archetype methods --dry-run` |
| Copy a ready prompt or command | `docs/cookbook.md` | |

The rehearsal and `scripts/self_check.py` need only Python 3.10 or later. The programs in `tools/` also need `requirements.txt`.

## How to work

1. Read the record itself, not only its title. State its `review_status` whenever you rely on it.
2. Treat `unreviewed` as unverified. Most records are, and none has had expert review.
3. Say what you could not check. A clean registry or a passing audit does not show that the teaching works.
4. Before you finish a change to this repository, run the commands listed in `CONTRIBUTING.md`.

## Not in this repository

- A tutor that teaches or grades learners. `90-agent-runtime` is a specification.
- A general course generator or validator. The audit supports one course profile.
- Clinical, medical or accredited grading decisions. Those need a qualified person.
