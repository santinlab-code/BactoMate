"""Installation and startup must not depend on today's PyPI, the network or the folder name."""
from __future__ import annotations

import errno
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
# The ready-to-run Windows folder has its own Python and launcher; these tests also run there.
PORTABLE = (ROOT / "runtime" / "Python311").is_dir()
LOCKS = ("windows", "macos", "linux")
BATCH_FILES = [p for p in [*ROOT.glob("*.bat"), *(ROOT / "setup").rglob("*.bat"), *(ROOT / "build").rglob("*.bat")]]


def load(relative: str):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def locked(name: str) -> dict[str, str]:
    lines = (ROOT / "setup" / "locks" / f"{name}.txt").read_text(encoding="utf-8").splitlines()
    return dict(line.split("==", 1) for line in lines if line and not line.startswith("#"))


@pytest.mark.parametrize("platform_name", LOCKS)
def test_every_requirement_is_locked_to_an_allowed_version(platform_name):
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    versions = locked(platform_name)
    marker_env = {"sys_platform": {"windows": "win32", "macos": "darwin", "linux": "linux"}[platform_name],
                  "platform_system": {"windows": "Windows", "macos": "Darwin", "linux": "Linux"}[platform_name]}
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        requirement = Requirement(line)
        if requirement.marker and not requirement.marker.evaluate(marker_env):
            continue
        name = canonicalize_name(requirement.name)
        assert name in versions, f"{name} is not locked for {platform_name}"
        assert requirement.specifier.contains(versions[name], prereleases=True), (name, versions[name])


def test_locks_give_mac_and_windows_the_same_scientific_versions():
    mac, windows = locked("macos"), locked("windows")
    for name in ("numpy", "scipy", "scikit-image", "torch", "torchvision", "omnipose", "cellpose-omni", "cellpose",
                 "trackastra", "motile", "spotiflow", "tensorflow", "transformers", "xsdata", "bioio", "pandas"):
        assert mac[name] == windows[name], name


def test_omnipose_gui_and_its_download_are_not_imported():
    """In a fresh process: a download at startup crashes BactoMate on offline computers."""
    code = (
        "import socket, sys\n"
        "def refuse(*a, **k): raise OSError('network used during startup')\n"
        "socket.socket.connect = refuse\n"
        "import bactomate.gui.patches\n"
        "import cellpose_omni.models, cellpose_omni.__main__ as m\n"
        "assert m.GUI_ENABLED is False\n"
        "assert sys.modules['cellpose_omni.gui'] is None\n"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stderr


def test_sample_download_patch(tmp_path, monkeypatch):
    patches = load("setup/apply_all_patches.py")
    gui = tmp_path / "__init__.py"
    gui.write_text("for path in files:\n    if not path.is_file():\n        download_url_to_file(url, path)\n")
    monkeypatch.setattr(patches, "_find_in_syspath", lambda name: gui)
    assert patches.patch_cellpose_omni_gui_sample_download()
    once = gui.read_text()
    called = []
    exec(once, {"files": [tmp_path / "missing"], "url": "", "download_url_to_file": lambda *a: called.append(a)})
    assert not called
    assert patches.patch_cellpose_omni_gui_sample_download() and gui.read_text() == once


def test_builtin_checkpoint_is_cached_without_hard_links(tmp_path, monkeypatch):
    from bactomate.gui import omnipose_pretrained_cache as cache

    def no_hard_links(*_args):
        raise OSError(errno.EPERM, "hard links are not supported")

    monkeypatch.setattr("os.link", no_hard_links)
    destination = cache.ensure_bacterial_size_fallback(tmp_path)
    assert destination.is_file() and destination.stat().st_size > 0
    assert [p.name for p in tmp_path.iterdir()] == [destination.name]


def test_batch_files_use_crlf_and_survive_parentheses_in_the_folder_name():
    assert BATCH_FILES
    path_variable = re.compile(r"%(ROOT|PYEXE|WIN_DIR|RUNTIME_PY|USERPROFILE|INSTALL_LOG)%")
    for file in BATCH_FILES:
        raw = file.read_bytes()
        assert raw.count(b"\n") == raw.count(b"\r\n"), f"{file.name} needs CRLF line endings"
        depth = 0
        for number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
            code = re.sub(r"\^.", "", line.strip())
            if code.startswith("::"):
                continue
            unquoted = re.sub(r'"[^"]*"', '""', code)
            if depth and code.lower().startswith("echo"):
                assert not path_variable.search(unquoted), f"{file.name}:{number} unquoted path inside ( )"
            if code.startswith(")"):
                depth -= 1
            if unquoted.endswith("("):
                depth += 1
        assert depth == 0, file.name


def test_mac_scripts_do_not_paste_paths_into_python_code():
    """A folder such as "Anna's Mac" turned the pasted path into a Python syntax error."""
    for script in (ROOT / "setup" / "macos").glob("*.sh"):
        assert "'$PROJECT_ROOT" not in script.read_text(encoding="utf-8"), script.name


def test_root_launcher_is_the_strict_launcher():
    expected = (ROOT / "setup/windows" / ("launch_bundle.bat" if PORTABLE else "launch_strict.bat")).read_bytes()
    assert (ROOT / "launch_windows.bat").read_bytes() == expected
    if PORTABLE:
        assert (ROOT / "Bactomate_custom.bat").read_bytes() == expected


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows cmd.exe")
def test_launcher_reports_a_missing_venv_in_a_folder_with_parentheses(tmp_path):
    folder = tmp_path / "Bacto Mate (1)"
    folder.mkdir()
    shutil.copy2(ROOT / "launch_windows.bat", folder)
    result = subprocess.run(["cmd", "/d", "/c", "launch_windows.bat"], cwd=folder, input="\n",
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    if PORTABLE:
        assert "Bundled Python runtime not found" in result.stdout
    else:
        assert "venv not found" in result.stdout
        assert "install.bat first" in result.stdout


def test_install_path_length_limit():
    check = load("setup/windows/check_install_path.py")
    downloads = "C:\\Users\\prenom.nom\\Downloads\\" + "\\".join(["BactoMate-BactoMate_Custom_New-Analyses"] * 2)
    assert "too long" in check.problem(downloads, False)
    assert check.problem(downloads, True) is None
    assert check.problem("C:\\BactoMate", False) is None
    assert check.problem("C:\\Users\\prenom.nom\\Desktop\\BactoMate-BactoMate_Custom_New-Analyses", False) is None


def test_powershell_shortcut_paths_escape_apostrophes():
    assert load("setup/windows/create_launcher_assets.py")._ps_quote("C:\\O'Brien") == "C:\\O''Brien"


def test_intel_or_rosetta_python_is_refused_on_mac_only():
    verify = load("setup/macos/verify_python.py")
    assert verify.check_machine("Darwin", "arm64") is None
    assert "Apple Silicon" in verify.check_machine("Darwin", "x86_64")
    assert verify.check_machine("Linux", "x86_64") is None
    for old in ("13.6.1", "14.0", "14.3.1"):  # PyQt6 6.12 is built for macOS 14.4.
        assert "macOS 14.4" in verify.check_machine("Darwin", "arm64", old)
    for recent in ("14.4", "15", "15.3", "27.2"):
        assert verify.check_machine("Darwin", "arm64", recent) is None


def test_feature_check_reports_failures(capsys):
    from bactomate.scripts.check_environment import check_features

    def broken():
        raise AttributeError("module 'motile.costs' has no attribute")

    assert check_features([("good", lambda: None)])
    assert not check_features([("good", lambda: None), ("bad", broken)])
    assert "FAIL bad: AttributeError" in capsys.readouterr().out


def test_build_id_prefers_the_zip_commit(monkeypatch):
    from bactomate import build_info
    monkeypatch.setattr(build_info, "ARCHIVE_COMMIT", "abc1234 2027-01-01")
    assert build_info.build_id() == "abc1234 2027-01-01"


def test_source_zip_contains_its_commit(tmp_path):
    if not (ROOT / ".git").exists() or shutil.which("git") is None:
        pytest.skip("requires a Git checkout")
    committed = subprocess.run(["git", "ls-tree", "HEAD", "bactomate/build_info.py", ".gitattributes"], cwd=ROOT,
                               capture_output=True, text=True).stdout
    if committed.count("\n") != 2:
        pytest.skip("build_info.py is not committed yet")
    archive = tmp_path / "source.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), "HEAD"], cwd=ROOT, check=True)
    import zipfile
    with zipfile.ZipFile(archive) as contents:
        assert b"$Format" not in contents.read("bactomate/build_info.py")
        launcher = contents.read("launch_windows.bat")
        assert b"\r\n" in launcher and launcher.count(b"\n") == launcher.count(b"\r\n")


@pytest.mark.parametrize("layout", ["plain", "wrapped", "dataparallel"])
def test_model_weights_are_loaded_whatever_the_checkpoint_layout(tmp_path, layout):
    torch = pytest.importorskip("torch")
    import bactomate.gui.patches  # noqa: F401
    from bactomate.gui.omnipose_utils import load_cellpose_segmentation_model
    weights = torch.load(ROOT / "omnipose_pretrained/bact_phase_omnitorch_0", map_location="cpu", weights_only=True)
    saved = {"plain": weights, "wrapped": {"state_dict": weights, "nchan": 2, "nclasses": 3},
             "dataparallel": {f"module.{k}": v for k, v in weights.items()}}[layout]
    path = tmp_path / "my_model.pth"
    torch.save(saved, path)
    model = load_cellpose_segmentation_model(gpu=False, loader_path=path, pretrained_path=path)
    assert str(model.device) == str(model.cp.device) == "cpu" and not model.gpu and not model.cp.gpu
    assert {v.device.type for v in model.cp.net.state_dict().values()} == {"cpu"}
    network = {k.replace("module.", ""): v for k, v in model.cp.net.state_dict().items()}
    assert all(torch.equal(network[k], v) for k, v in weights.items() if k in network)


def test_use_gpu_unticked_means_cpu_even_when_a_gpu_works(monkeypatch):
    """omnipose 1.1.4 ignores gpu=False on a Mac; "meta" stands in for the GPU here."""
    torch = pytest.importorskip("torch")
    import bactomate.gui.patches  # noqa: F401
    from bactomate.gui.omnipose_utils import bootstrap_cellpose_omni_for_bactomate, load_cellpose_segmentation_model
    bootstrap_cellpose_omni_for_bactomate()
    from cellpose_omni import core
    monkeypatch.setattr(core, "get_device", lambda *args, **kwargs: (torch.device("meta"), True))
    path = ROOT / "omnipose_pretrained/bact_phase_omnitorch_0"
    model = load_cellpose_segmentation_model(gpu=False, loader_path=path, model_type="bact_phase_omni")
    assert model.cp.device.type == "cpu" and not model.cp.gpu


def test_custom_version_does_not_pose_as_the_original():
    bundle = (ROOT / "build/macos/build_app_bundle.sh").read_text(encoding="utf-8")
    window = (ROOT / "bactomate/gui/main_window.py").read_text(encoding="utf-8")
    assert "hu-berlin" not in bundle + window
    assert 'APP_NAME="Bactomate_custom"' in bundle and "setWindowTitle('Bactomate_custom')" in window
    assert "Hallenga et al." in window and "Not an official release" in window


def test_installed_engine_segments_bacteria():
    """Both omnipose and cellpose-omni install cellpose_omni/; the older one misses cells."""
    from bactomate.scripts.check_environment import segmentation_smoke_test
    segmentation_smoke_test()


def test_outdated_engine_is_detected_and_refused(tmp_path, monkeypatch):
    import numpy as np
    from bactomate.modules import segmentation_runtime as runtime
    package = tmp_path / "cellpose_omni"
    package.mkdir()
    (package / "__init__.py").touch()
    network = package / "resnet_torch.py"
    spec = importlib.util.spec_from_file_location("cellpose_omni", package / "__init__.py")
    monkeypatch.setattr(runtime.importlib.util, "find_spec", lambda name: spec)
    runtime.outdated_engine_issue.cache_clear()
    try:
        network.write_text("def __init__(self, kernel_size=2, scale_factor=2, dilation=1): ...")
        assert runtime.outdated_engine_issue() is None
        runtime.outdated_engine_issue.cache_clear()
        network.write_text("def __init__(self, kernel_size=2): ...")
        assert any("installer" in issue for issue in runtime.baseline_issues())
        with pytest.raises(RuntimeError, match="wrong masks"):
            runtime.evaluate_omnipose_plane(object(), np.ones((8, 8)))
    finally:
        runtime.outdated_engine_issue.cache_clear()
