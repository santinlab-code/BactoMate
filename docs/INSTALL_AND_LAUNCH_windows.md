# Install and launch the custom branch on Windows

Current branch: **BactoMate_Custom_New-Analyses**. Updated 1 January 2027.
[Setup overview](../setup/README.md) · [Acceptance tests](../GUIDE_TEST_BACTOMATE_EN.md)

## Ready-to-run version

The simplest way needs no Python: download `BactoMate-Custom-win64.zip` from the
[release page](https://github.com/santinlab-code/BactoMate/releases/tag/custom-2027.01.01),
right-click it > Properties > Unblock, extract it and open `BactoMate.bat`. It computes on
the CPU. Install from source, as below, to use an NVIDIA graphics card.

## Install from this branch

An upstream `BactoMate-win64.zip` release may not contain the custom functions.
Use this branch's source ZIP/clone, or a portable build explicitly produced from
it. The automatic GitHub source archive is code, not a bundled Python application.

Requirements: Windows 10/11 x64, plain **Python 3.11 x64** from python.org with
its `py` launcher, and the [Microsoft VC++ Redistributable x64](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
Use a writable folder such as `C:\Users\<you>\BactoMate_custom`; avoid Program
Files and do not run as Administrator, which can interfere with drag-and-drop.
Conda/Store interpreters and other Python versions are not installer substitutes.
Keep the folder path short (at most 90 characters, for example `C:\BactoMate`): extracting
the GitHub ZIP in Downloads repeats the long branch name twice. The installer checks this.
Allow about 10 GB of free disk space and 10–30 minutes.

Clone/extract the entire active branch. In Command Prompt at the folder containing
`main.py`, run:

```bat
setup\windows\install.bat
launch_windows.bat
```

If Windows blocks scripts, unblock the downloaded ZIP in Properties and extract
again. Run the installer from an existing Command Prompt to retain failure output.
The installer verifies Python, creates a fresh `venv` (keeping an existing one
as `venv.previous`), installs the exact versions in `setup/locks/windows.txt`
and the editable package, applies patches/Spotiflow repairs, checks the result
and creates launcher assets. The common DBSCAN 0.0.12 wheel avoids the normal need for
C++ Build Tools. Internet access is needed for packages/models not yet installed.

## Verify and start later

```bat
venv\Scripts\python.exe main.py --version
venv\Scripts\python.exe main.py --smoke-test
launch_windows.bat
```

Alternatively activate `venv\Scripts\activate` and run `bactomate`. The version
remains 2.9.5; the custom build (commit and date) is shown by `--version` and Help → About. Keep the
project in its final location. Recreate its venv after a move or new ZIP extraction;
a copied venv can still point to the old code.

## Troubleshooting

| Symptom | Check or repair |
| --- | --- |
| No installer window / immediate close | Run from Command Prompt, confirm extracted source root and Python 3.11 x64 |
| DLL load failed / c10.dll / torch import failure | Install VC++ x64 runtime; confirm 64-bit Python; rebuild with the installer |
| "The segmentation engine in this environment is outdated" | Run the installer again. Redo segmentations made with that installation |
| "folder path is too long" | Move the folder containing `main.py` to `C:\BactoMate` and run the installer there |
| `venv.previous` already exists | Delete or rename that backup folder, then run the installer again |
| A feature is marked FAIL at the end of installation | The rest of BactoMate works; send `Logs\install_last.log` to the maintainer |
| dbscan wheel/build error | Use platform installer/constraints with Python 3.11 x64 rather than compiling an unpinned version |
| Drag-and-drop fails | Run normally, without Administrator privileges |
| CUDA unavailable | Check NVIDIA driver/device and installed PyTorch build; CPU remains supported |
| ILP tracking import failure | Run the installer again; the solver API must match Trackastra |

For incompatible Cellpose/Omnipose checkpoint loading:

```bat
venv\Scripts\python.exe setup\apply_all_patches.py
venv\Scripts\python.exe main.py --smoke-test
```

For `cannot import name 'unique_nonzero' from 'ncolor'`, Omnipose expects the 1.x
API; installing Cellpose again is not the remedy:

```bat
venv\Scripts\python.exe -m pip install "ncolor>=1.4.3,<2"
```

For Spotiflow `wandb.proto` errors or TensorFlow protobuf/tensorboard conflicts:

```bat
venv\Scripts\python.exe setup\windows\ensure_spotiflow_deps.py
venv\Scripts\python.exe main.py --smoke-test
```

The maintained constraints use a TensorFlow-safe dependency range. Avoid a blanket
upgrade to latest wandb/protobuf. If required, the existing repair range is:

```bat
venv\Scripts\python.exe -m pip install "wandb>=0.22.0,!=0.23.1,<0.28.0" "protobuf>=4.25.0,<5.0.0" "tensorboard>=2.12.0,<2.17.0"
```

Inspect `Logs` in the project; a non-writable project can fall back to
`%APPDATA%\BactoMate\Logs`. Preserve the relevant install/GUI log and exact steps.

## Manual recovery

Prefer the installer, which also handles platform-specific steps. In an explicitly
created Python 3.11 x64 environment, the core fallback is:

```bat
py -3.11 -m venv venv
venv\Scripts\python.exe -m pip install "pip>=24.2,<26"
venv\Scripts\python.exe setup\install_dependencies.py
venv\Scripts\python.exe -m pip install -e .
venv\Scripts\python.exe setup\apply_all_patches.py
venv\Scripts\python.exe setup\windows\ensure_spotiflow_deps.py
venv\Scripts\python.exe main.py --smoke-test
venv\Scripts\python.exe main.py
```

Do not create over an environment you need to preserve. For source updates use
a clean Git pull on the active branch or a new ZIP folder and its new venv.

## Custom portable bundles

Maintainers can build a Windows portable folder/ZIP from this branch on Windows;
see [packaging](../build/README.md). A delivered portable build includes its own
runtime. Extract the whole folder and launch its `BactoMate.bat`, keeping the
contents together. Do not run the source installer inside a portable distribution.
Test that its recorded commit matches the intended custom revision; a generic
upstream release filename is not evidence of that match.

## Segmentation update of 3 November 2026

Rerun the installer after updating source to apply the common pinned segmentation
baseline. An existing venv is backed up rather than reused. Keep/rename a leftover
venv.previous before another reinstall. CUDA installation no longer chooses an
unpinned latest torch release. The installer validates the baseline and runs
actual CPU segmentation at diameters 30/33, recording results and pip freeze in
Logs/install_last.log. For comparison, uncheck Use GPU on both machines, then
Re-detect. See [the comparison guide](MAC_WINDOWS_REPRODUCIBILITY.md).
