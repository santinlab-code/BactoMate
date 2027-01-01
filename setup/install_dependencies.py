"""Install the locked BactoMate dependencies into the current virtual environment.

Shared by the macOS and Windows installers and by CI, so every machine gets the same
versions. Requirements are resolved against setup/locks/<platform>.txt: a package released
tomorrow can no longer change or break an installation made from this branch.

Run with the venv's own Python:
    python setup/install_dependencies.py
"""
from __future__ import annotations

import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOCKS = {"win32": "windows.txt", "darwin": "macos.txt", "linux": "linux.txt"}


def lock_file(platform_name: str = sys.platform) -> Path:
    return ROOT / "setup" / "locks" / LOCKS.get(platform_name, "linux.txt")


def locked_version(name: str, lock: Path) -> str:
    for line in lock.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{name}=="):
            return line.split("==", 1)[1].split(";", 1)[0].strip()
    raise SystemExit(f"{name} is missing from {lock}")


def pip(*args: str, env: dict[str, str] | None = None) -> None:
    command = [sys.executable, "-m", "pip", *args]
    print("+ pip " + " ".join(args), flush=True)
    result = subprocess.run(command, cwd=ROOT, env=env, check=False)
    if result.returncode:
        raise SystemExit(result.returncode)


def main() -> int:
    if sys.version_info[:2] != (3, 11):
        print(f"Python 3.11 is required, found {platform.python_version()}.", file=sys.stderr)
        return 1
    if sys.prefix == sys.base_prefix:
        print("Run this with the BactoMate venv's Python, not the system Python.", file=sys.stderr)
        return 1
    lock = lock_file()
    constraint = ("-c", str(lock))
    print(f"Installing the versions locked in {lock}", flush=True)
    pip("install", "setuptools", "wheel", "torch", "torchvision", "torchaudio", *constraint)
    # sam2 is published as source only, and its isolated build downloads a second, newest
    # PyTorch just to try an optional CUDA extension. Use the PyTorch installed above instead.
    env = dict(os.environ, SAM2_BUILD_CUDA="0")
    pip("install", "--no-deps", "--no-build-isolation",
        f"sam2=={locked_version('sam2', lock)}", env=env)
    pip("install", "--only-binary", "numpy,scipy,scikit-image,dbscan",
        "-r", str(ROOT / "requirements.txt"), *constraint)
    # omnipose 1.1.4 (2026) and cellpose-omni 0.9.1 (2023) both install a cellpose_omni/
    # folder, and the last one written wins. With the 2023 files most bacteria are missed and
    # the affinity model does not load, so always write omnipose's files last.
    pip("install", "--force-reinstall", "--no-deps",
        f"omnipose=={locked_version('omnipose', lock)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
