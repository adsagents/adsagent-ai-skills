#!/usr/bin/env python3
"""Copy the shared skill references into every skill folder, or check the copies.

    sync_shared_references.py            rewrite missing or changed copies
    sync_shared_references.py --check    report them and exit 1; write nothing

Edit only the source files directly under skills/. Each skill keeps a real copy
because clients can install and read one skill folder on its own.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SHARED_REFERENCES = ("connection-routing.md", "data-boundary.md")


def stale_copies(root: Path = ROOT) -> list[tuple[Path, Path]]:
    """Return (source, copy) for each copy that is not a regular, identical file."""
    skills = root / "skills"
    folders = sorted(path.parent for path in skills.glob("*/SKILL.md"))
    if not folders:
        raise FileNotFoundError("no skills found under skills/")
    stale: list[tuple[Path, Path]] = []
    for name in SHARED_REFERENCES:
        source = skills / name
        expected = source.read_bytes()
        for folder in folders:
            copy = folder / name
            if copy.is_symlink() or not copy.is_file() or copy.read_bytes() != expected:
                stale.append((source, copy))
    return stale


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description="Sync the shared skill references.")
    parser.add_argument("--check", action="store_true",
                        help="report missing or changed copies without writing")
    args = parser.parse_args(argv)
    try:
        stale = stale_copies(root)
        for source, copy in stale:
            label = copy.relative_to(root).as_posix()
            if args.check:
                print(f"FAIL: {label} differs from skills/{source.name}", file=sys.stderr)
                continue
            if copy.is_symlink():
                copy.unlink()  # Writing through the link would change its target.
            copy.write_bytes(source.read_bytes())
            print(f"updated {label}")
    except OSError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    if args.check and stale:
        print("Run: python3 scripts/sync_shared_references.py", file=sys.stderr)
        return 1
    print("PASS: shared skill references match their sources")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
