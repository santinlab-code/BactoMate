"""Make the libraries of Bactomate_custom.app independent of the Mac that built it.

Python.org libraries refer to each other by absolute paths such as
/Library/Frameworks/Python.framework/Versions/3.11/lib/libssl.3.dylib. They work on the build
Mac and fail on a Mac without Python. Paths are rewritten relative to each file; any other
reference outside the app and macOS is an error, as with Homebrew Python.

Usage: make_portable.py Bactomate_custom.app /Library/Frameworks/Python.framework/Versions/3.11
"""
from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MACHO_MAGIC = {b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"}
SYSTEM = ("/usr/lib/", "/System/")


def is_macho(path: Path) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as handle:
        header = handle.read(8)
    if header[:4] == b"\xca\xfe\xba\xbe" and int.from_bytes(header[4:8], "big") > 30:
        return False  # Java classes share this signature; no library has 30 architectures.
    return header[:4] in MACHO_MAGIC


def references(path: Path) -> set[str]:
    """Libraries loaded by a file, without its own name (LC_ID_DYLIB), which is not loaded."""
    def lines(option: str) -> list[str]:
        return subprocess.run(["otool", option, str(path)], capture_output=True, text=True, check=True).stdout.splitlines()

    own = {line.strip() for line in lines("-D") if not line.rstrip().endswith(":")}
    return {line.split(" (compatibility")[0].strip() for line in lines("-L") if " (compatibility" in line} - own


def make_portable(app: Path, python_prefix: str) -> list[str]:
    framework = app / "Contents" / "Frameworks" / "Python.framework" / "Versions" / Path(python_prefix).name
    prefix = python_prefix.rstrip("/") + "/"
    files = [Path(folder) / name for folder, _, names in os.walk(app / "Contents") for name in names]
    files = [path for path in files if is_macho(path)]

    def process(path: Path) -> list[str]:
        problems = []
        for reference in sorted(references(path)):
            if not reference.startswith("/") or reference.startswith(SYSTEM):
                continue
            target = framework / reference[len(prefix):] if reference.startswith(prefix) else None
            if target is None or not target.exists():
                problems.append(f"{path.relative_to(app)} needs {reference}")
                continue
            relative = "@loader_path/" + os.path.relpath(target, path.parent)
            subprocess.run(["install_name_tool", "-change", reference, relative, str(path)],
                           check=True, capture_output=True, text=True)
        return problems

    with ThreadPoolExecutor(8) as pool:
        problems = [problem for found in pool.map(process, files) for problem in found]
    print(f"Checked {len(files)} native files.")
    return problems


def main() -> int:
    problems = make_portable(Path(sys.argv[1]).resolve(), sys.argv[2])
    if problems:
        print("Error: these files need libraries that other Macs do not have:", file=sys.stderr)
        print("\n".join(problems[:20]), file=sys.stderr)
        print("Use Python 3.11 from python.org (not Homebrew), reinstall, then rebuild.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
