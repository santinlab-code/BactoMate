"""Identify the custom build: the package version stays at upstream 2.9.5."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

# Filled in by Git when GitHub creates a source ZIP (see .gitattributes).
ARCHIVE_COMMIT = "$Format:%h %cs$"


def build_id() -> str:
    """Return "<commit> <date>" from the source ZIP or Git checkout, else "unknown"."""
    if not ARCHIVE_COMMIT.startswith("$"):
        return ARCHIVE_COMMIT
    root = Path(__file__).resolve().parents[1]
    if not (root / ".git").exists():
        return "unknown"
    try:
        result = subprocess.run(
            ["git", "log", "-1", "--format=%h %cs"], cwd=root, capture_output=True, text=True, timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0,
        )
        return result.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"
