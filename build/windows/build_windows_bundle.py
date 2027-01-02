"""
Build a portable Windows folder bundle at dist/Bactomate_custom/.

Analogous to build/macos/build_app_bundle.sh on macOS: copies project source, the project
venv, and the Python 3.11 runtime that created the venv so the bundle runs without
a separate Python install on target PCs.

Run on Windows after setup\\install_windows.bat:
    python build\\windows\\build_windows_bundle.py

Optional zip: build\\windows\\create_windows_zip.bat
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from build.public_packaging import (
    PUBLIC_DEV_ROOT_FILES,
    PUBLIC_SKIP_DIR_NAMES,
    copytree_ignore_public,
    ensure_empty_logs_dir,
)


def _project_root() -> Path:
    return _ROOT


def _query_base_prefix(venv_python: Path) -> Path:
    out = subprocess.check_output(
        [str(venv_python), "-c", "import sys; print(sys.base_prefix)"],
        text=True,
    ).strip()
    return Path(out).resolve()


def _should_skip_dir(name: str) -> bool:
    return name in PUBLIC_SKIP_DIR_NAMES or name == "__pycache__"


def _copy_project_tree(src: Path, dst: Path) -> None:
    root = src
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if _should_skip_dir(item.name) or item.name.endswith(".pyc"):
            continue
        if item.name == "venv" or item.name.startswith("venv.") or item.suffix == ".lnk":
            continue
        if item.is_file() and item.name in PUBLIC_DEV_ROOT_FILES:
            continue
        target = dst / item.name
        if item.is_dir():
            shutil.copytree(
                item,
                target,
                ignore=lambda dir_path, names: copytree_ignore_public(
                    dir_path, names, root=root
                ),
            )
        else:
            shutil.copy2(item, target)


def _copy_python_runtime(base_prefix: Path, runtime_dir: Path) -> None:
    if (base_prefix / "conda-meta").is_dir():
        raise SystemExit(
            "Error: venv was created from Conda Python. Rebuild with python.org 3.11:\n"
            "  rmdir /s /q venv\n"
            "  setup\\windows\\install.bat"
        )
    if runtime_dir.exists():
        shutil.rmtree(runtime_dir)
    runtime_dir.parent.mkdir(parents=True, exist_ok=True)
    print(f"Copying Python runtime from {base_prefix} ...")
    shutil.copytree(
        base_prefix,
        runtime_dir,
        ignore=shutil.ignore_patterns(
            "__pycache__",
            "*.pyc",
            "Doc",
            "include",
            "libs",
            "tcl",
            "Tools",
        ),
    )


# Needed only to compile extensions. The TensorFlow headers also have the longest paths,
# which Windows Explorer cannot extract into an ordinary Downloads folder.
_VENV_SKIP_DIRS = ("Lib/site-packages/tensorflow/include", "Lib/site-packages/torch/include", "share", "Include")
# These install from source and would replace the bundled environment.
_SOURCE_INSTALL_FILES = ("install_windows.bat", "setup/install_windows.bat", "setup/windows/install.bat",
                         "INSTALL.txt", "launch_gui.sh")
MAX_RELATIVE_PATH = 150


def _copy_venv(venv: Path, target: Path) -> None:
    skipped = {venv / relative for relative in _VENV_SKIP_DIRS}

    def ignore(directory: str, names: list[str]) -> set[str]:
        folder = Path(directory)
        import_libraries = "torch" in folder.parts or "tensorflow" in folder.parts
        return {name for name in names if folder / name in skipped
                or (import_libraries and name.endswith((".lib", ".pdb")))}

    shutil.copytree(venv, target, ignore=ignore)


def _copy_msvc_runtime(runtime_dir: Path) -> None:
    """Include Microsoft's redistributable C++ DLLs: a new PC may not have them installed."""
    roots = [Path(os.environ[name]) for name in ("ProgramFiles", "ProgramFiles(x86)") if name in os.environ]
    folders = [folder for root in roots
               for folder in root.glob("Microsoft Visual Studio/*/*/VC/Redist/MSVC/*/x64/Microsoft.VC*.CRT")]
    if folders:
        crt = max(folders, key=lambda f: tuple(int(n) for n in re.findall(r"\d+", f.parents[1].name)))
        files = [*crt.glob("*.dll"), *crt.parent.glob("Microsoft.VC*.OpenMP/vcomp140.dll")]
    else:
        system = Path(os.environ["SystemRoot"]) / "System32"
        files = [f for pattern in ("msvcp140*.dll", "vcruntime140*.dll", "concrt140.dll", "vcomp140.dll")
                 for f in system.glob(pattern)]
    names = {f.name.lower() for f in files}
    missing = {"msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll", "vcomp140.dll"} - names
    if missing:
        raise SystemExit(f"Error: Microsoft C++ runtime files not found: {', '.join(sorted(missing))}")
    for file in files:
        shutil.copy2(file, runtime_dir / file.name)
    print(f"Included {len(files)} Microsoft C++ runtime files from {files[0].parent}")


def _compile_bytecode(dist: Path) -> None:
    """ZIP dates invalidate ordinary .pyc files, making the first start very slow."""
    python = dist / "runtime" / "Python311" / "python.exe"
    # Some packages ship templates that are not valid Python: failures there are harmless.
    subprocess.run([str(python), "-m", "compileall", "-q", "-f", "-j", "0", "--invalidation-mode", "checked-hash",
                    str(dist / "venv" / "Lib"), str(dist / "runtime" / "Python311" / "Lib"), str(dist / "bactomate")],
                   stdout=subprocess.DEVNULL, check=False)


def _check_path_lengths(dist: Path) -> None:
    longest = max((p.relative_to(dist).as_posix() for p in dist.rglob("*")), key=len)
    print(f"Longest path in the bundle: {len(longest)} characters ({longest})")
    if len(longest) > MAX_RELATIVE_PATH:
        raise SystemExit(f"Error: paths above {MAX_RELATIVE_PATH} characters cannot be extracted in usual folders.")


def _rewrite_pyvenv_cfg(pyvenv_cfg: Path, runtime_dir: Path) -> None:
    runtime = runtime_dir.resolve()
    text = pyvenv_cfg.read_text(encoding="utf-8")
    text = re.sub(
        r"^home = .*$",
        lambda _: f"home = {runtime}",
        text,
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^executable = .*$",
        lambda _: f"executable = {runtime}\\python.exe",
        text,
        flags=re.MULTILINE,
    )
    pyvenv_cfg.write_text(text, encoding="utf-8")


def _write_bundle_launcher(dist: Path) -> None:
    launcher = dist / "Bactomate_custom.bat"
    shutil.copy2(_project_root() / "setup" / "windows" / "launch_bundle.bat", launcher)


def main() -> int:
    if sys.platform != "win32":
        print("Error: build_windows_bundle.py must run on Windows.", file=sys.stderr)
        return 1

    root = _project_root()
    venv_python = root / "venv" / "Scripts" / "python.exe"
    if not venv_python.is_file():
        print("Error: venv not found. Run setup\\windows\\install.bat first.", file=sys.stderr)
        return 1

    dist = root / "dist" / "Bactomate_custom"
    runtime_dir = dist / "runtime" / "Python311"

    if dist.exists():
        print(f"Removing existing {dist} ...")
        shutil.rmtree(dist)

    print("Copying project files ...")
    _copy_project_tree(root, dist)
    ensure_empty_logs_dir(dist / "Logs")

    base_prefix = _query_base_prefix(venv_python)
    _copy_python_runtime(base_prefix, runtime_dir)

    print("Copying virtual environment ...")
    _copy_venv(root / "venv", dist / "venv")
    _copy_msvc_runtime(runtime_dir)
    for name in _SOURCE_INSTALL_FILES:
        (dist / name).unlink(missing_ok=True)

    pyvenv_cfg = dist / "venv" / "pyvenv.cfg"
    if not pyvenv_cfg.is_file():
        print(f"Error: missing {pyvenv_cfg}", file=sys.stderr)
        return 1
    _rewrite_pyvenv_cfg(pyvenv_cfg, runtime_dir)

    _write_bundle_launcher(dist)
    shutil.copy2(root / "setup" / "windows" / "launch_bundle.bat", dist / "launch_windows.bat")
    shutil.copy2(root / "build" / "windows" / "READ_ME_FIRST.txt", dist / "READ ME FIRST.txt")
    _compile_bytecode(dist)

    print("Verifying bundle (--version) ...")
    subprocess.run(
        ["cmd", "/d", "/c", "Bactomate_custom.bat", "--version"],
        cwd=dist, input="\n", text=True, check=True,
    )
    print("Verifying bundle (--smoke-test) ...")
    subprocess.run(
        ["cmd", "/d", "/c", "launch_windows.bat", "--smoke-test"],
        cwd=dist, input="\n", text=True, check=True,
    )
    ensure_empty_logs_dir(dist / "Logs")
    _check_path_lengths(dist)

    print()
    print(f"Created: {dist}")
    print("Launch: double-click Bactomate_custom.bat or launch_windows.bat inside the folder.")
    print("Zip for distribution: build\\windows\\create_windows_zip.bat")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
