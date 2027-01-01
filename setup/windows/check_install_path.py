"""Stop early when the install folder is too long for Windows' 260-character path limit.

TensorFlow contains files whose path is up to 166 characters below the project folder. A
GitHub ZIP extracted in Downloads repeats the long branch name twice and goes over the limit,
which otherwise appears after minutes of downloads as an obscure pip "No such file" error.
"""
from __future__ import annotations

import sys

WINDOWS_MAX_PATH = 259  # 260 including the terminating NUL
LONGEST_LOCKED_FILE = 166  # venv\\Lib\\site-packages\\tensorflow\\include\\... in setup/locks/windows.txt
MAX_ROOT_LENGTH = WINDOWS_MAX_PATH - LONGEST_LOCKED_FILE - 1 - 2  # separator, small margin


def long_paths_enabled() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as key:
            return winreg.QueryValueEx(key, "LongPathsEnabled")[0] == 1
    except (ImportError, OSError):
        return False


def problem(root: str, long_paths: bool) -> str | None:
    root = root.rstrip("\\/")
    if long_paths or len(root) <= MAX_ROOT_LENGTH:
        return None
    return (
        f"[BREAK] The BactoMate folder path is too long for Windows ({len(root)} characters, maximum {MAX_ROOT_LENGTH}):\n"
        f"  {root}\n"
        "  Fix: move the folder that contains main.py to a short location, for example C:\\BactoMate\n"
        "  (or your user folder), then run install_windows.bat from there."
    )


if __name__ == "__main__":
    message = problem(sys.argv[1], long_paths_enabled())
    if message:
        print(message)
        raise SystemExit(1)
