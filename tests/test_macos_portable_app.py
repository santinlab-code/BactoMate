"""The macOS app must not need the Python of the Mac that built it."""
from __future__ import annotations

import importlib.util
import os
import stat
import sys
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "build" / "macos" / "make_portable.py"
PREFIX = "/Library/Frameworks/Python.framework/Versions/3.11"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="uses shell stand-ins for Apple's tools")


def _load():
    spec = importlib.util.spec_from_file_location("make_portable", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tool(folder: Path, name: str, body: str) -> None:
    path = folder / name
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def _app(tmp_path: Path, monkeypatch, reference: str) -> tuple[Path, Path]:
    app = tmp_path / "Bactomate_custom.app"
    version = app / "Contents/Frameworks/Python.framework/Versions/3.11"
    (version / "lib/python3.11/lib-dynload").mkdir(parents=True)
    (version / "lib/libssl.3.dylib").write_bytes(b"\xcf\xfa\xed\xfe")
    (version / "lib/python3.11/lib-dynload/_ssl.so").write_bytes(b"\xcf\xfa\xed\xfe")
    tools, log = tmp_path / "tools", tmp_path / "changes.txt"
    tools.mkdir()
    # Every library first lists its own name, which must be ignored.
    _tool(tools, "otool", f'''
own={PREFIX}/lib/$(basename "$2")
echo "$2:"
if [ "$1" = -D ]; then case "$2" in *.dylib) echo "$own";; esac; exit; fi
case "$2" in *.dylib) echo "	$own (compatibility version 3.0.0, current version 3.0.0)";; esac
echo "	/usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)"
case "$2" in *_ssl.so) echo "	{reference} (compatibility version 3.0.0, current version 3.0.0)";; esac
''')
    _tool(tools, "install_name_tool", f'echo "$2 $3 $(basename "$4")" >> "{log}"\n')
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    return app, log


def test_python_libraries_are_found_inside_the_app(tmp_path, monkeypatch) -> None:
    app, log = _app(tmp_path, monkeypatch, f"{PREFIX}/lib/libssl.3.dylib")
    assert _load().make_portable(app, PREFIX) == []
    assert log.read_text() == f"{PREFIX}/lib/libssl.3.dylib @loader_path/../../libssl.3.dylib _ssl.so\n"


def test_libraries_of_the_build_mac_are_refused(tmp_path, monkeypatch) -> None:
    app, log = _app(tmp_path, monkeypatch, "/opt/homebrew/opt/openssl@3/lib/libssl.3.dylib")
    problems = _load().make_portable(app, PREFIX)
    assert len(problems) == 1 and "/opt/homebrew/opt/openssl@3" in problems[0]
    assert not log.exists()
