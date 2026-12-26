#!/usr/bin/env python3
"""Public corpus API and CLI; unresolved references remain visible errors."""
from __future__ import annotations
import argparse
import json
import signal
import sys
from pathlib import Path

try:
    if __package__ in (None, ""):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from knowledge.frontmatter import parse_frontmatter
        from knowledge.registry import build_registry, validate_document
    else:
        from .knowledge.frontmatter import parse_frontmatter
        from .knowledge.registry import build_registry, validate_document
except ModuleNotFoundError as error:
    if __name__ != "__main__" or error.name not in ("yaml", "markdown_it"):
        raise
    print(f"Registry dependency unavailable: {error}. Install requirements.txt.", file=sys.stderr)
    raise SystemExit(2) from None

__all__ = ["parse_frontmatter", "validate_document", "build_registry"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="Print full registry and diagnostics")
    args = parser.parse_args()
    result = build_registry(args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result["stats"], sort_keys=True))
        for label in ("errors", "warnings"):
            for item in result[label]:
                print(f"{label[:-1].upper()}: {item}")
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # `| head` ends the report quietly
    raise SystemExit(main())
