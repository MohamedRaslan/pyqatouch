#!/usr/bin/env python3
"""Fail the build if anything that is only for our own testing ships.

The fake server is the test double, the demo command is a guided tour, and the
integration tests need a real instance. None of them belong in what somebody
installs. This reads the built wheel and sdist and refuses the forbidden paths
by name, so it cannot come back by convention or by accident.

    ./scripts/check_artifacts.py dist/*.whl dist/*.tar.gz
"""

from __future__ import annotations

import sys
import tarfile
import zipfile

FORBIDDEN = ("pyqatouch/fake", "pyqatouch/demo.py", "pyqatouch/demo/", "integration/")
ALLOWED_EXTRA = (".dist-info/",)


def names_of(path: str) -> list[str]:
    if path.endswith(".whl") or path.endswith(".zip"):
        with zipfile.ZipFile(path) as archive:
            return archive.namelist()
    with tarfile.open(path) as archive:
        return [member.name for member in archive.getmembers()]


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: check_artifacts.py <wheel or sdist> [...]", file=sys.stderr)
        return 2
    problems = []
    for path in argv:
        names = names_of(path)
        for name in names:
            if any(token in name for token in FORBIDDEN):
                problems.append(f"{path}: ships {name}")
        print(f"{path}: {len(names)} entries")
    if problems:
        print("\nforbidden in a published artifact:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    print("no fake, demo or integration code in the artifacts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
