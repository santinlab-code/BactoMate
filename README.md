> [!IMPORTANT]
> **This is a modified version of BactoMate. The original BactoMate was created by**
> **L. Hallenga, S. Fornoff, M. Pesch, D. Kohlheyer, S. Ahmad, J. Hör, M. Erhardt and P. F. Popp.**
>
> We warmly thank them for this important work, and for sharing it openly: without it, this
> version would not exist.
>
> - **Original application: [github.com/Molinfect/BactoMate](https://github.com/Molinfect/BactoMate)**
> - **Original article, to cite: [Hallenga et al. 2026, bioRxiv](https://doi.org/10.64898/2026.08.06.743177)**
>
> The changes were made by SantinLab (CNRS, Toulouse) for its own needs. This is not an official
> release, and the BactoMate authors are not responsible for it. Report problems with this version
> [here](https://github.com/santinlab-code/BactoMate/issues), not to them.

# Bactomate_custom

Bactomate_custom is a bacterial microscopy workflow for conversion, segmentation,
filtering and manual curation, fluorescence/foci measurements, tracking and figures.
This repository documents the laboratory customizations built on BactoMate 2.9.5.

**Active custom branch: [`BactoMate_Custom_New-Analyses`](https://github.com/santinlab-code/BactoMate/tree/BactoMate_Custom_New-Analyses).**
The former `BactoMate_Custom_V1` and `BactoMate_Custom_Analyses` branches were
removed from GitHub. Use this active branch for installation and further work.
The package may still report version `2.9.5`; record the Git commit to identify
this custom build. Documentation updated on **2 January 2027**; see the branch commit for the custom revision.

## Install this custom version

Bactomate_custom runs on Python, from its source code. There is no ready-made app, and the apps
of the original BactoMate project do not contain these custom features.

You need an Internet connection, about 10 GB of free space and 10 to 30 minutes, once.

| Computer | Needed |
| --- | --- |
| Mac | Apple Silicon (M1 or later), macOS 14.4 or later |
| Windows | Windows 10 or 11, 64-bit, and the [Microsoft VC++ runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) |
| Both | **Python 3.11** from [python.org](https://www.python.org/downloads/release/python-3119/) (not Conda, not another version) |

**1. Get the code.** [Download the ZIP](https://github.com/santinlab-code/BactoMate/archive/refs/heads/BactoMate_Custom_New-Analyses.zip),
extract it, rename the folder that contains `main.py` to `BactoMate_custom`, and put it in its
final place: your home folder on a Mac, `C:\BactoMate_custom` on Windows. Or, with Git:

```bash
git clone --branch BactoMate_Custom_New-Analyses --single-branch \
  https://github.com/santinlab-code/BactoMate.git BactoMate_custom
```

**2. Install, then start.**

### macOS

In Terminal:

```bash
cd ~/BactoMate_custom
chmod +x setup/macos/*.sh launch_gui.sh
./setup/macos/install.sh
./launch_gui.sh
```

Next times, only:

```bash
cd ~/BactoMate_custom
./launch_gui.sh
```

### Windows

Double-click `install_windows.bat`, wait for "Install complete", then open `launch_windows.bat` or
the `Bactomate_custom` shortcut on the desktop. See the
[Windows guide](docs/INSTALL_AND_LAUNCH_windows.md) if something blocks.

**Installations made before January 2027 must be redone:** they could contain an old
segmentation engine that misses most bacteria ([details](docs/RELEASE_NOTES.md)).

### Update, move, or get help

- **Update:** download the new ZIP into a new folder and install again. With Git, run
  `git pull --ff-only`, then the installer. Keep your images and results outside this folder.
- **Move:** do not move or rename the folder after installing. If you did, run the installer again.
- **Help:** open an [Issue](https://github.com/santinlab-code/BactoMate/issues) with the version
  shown in Help > About, what you did and the latest file of the `Logs` folder.
  More detail in [setup](setup/README.md).

## Current workflow

1. **File conversion:** export each ND2 XY and channel, preserving calibration.
2. **Segmentation → Filtering → Analyze:** detect cells/foci, curate each XY,
   save filtered results and measure the retained objects.
3. **Analysis:** results load automatically after Analyze. Assign conditions and
   replicates, then use the simple controls or Figure guide to draw figures.
4. **Tracking:** link time-lapse cell identities before making a kymograph.

Detached image windows keep their LUT controls on the right, support mouse zoom
and pan, and offer recentering and position sliders. Filtering supports object
selection, reversible exclusion and manual annotation. Analysis opens each figure
in its own window and exports PDF/SVG, tables and Python/R/MATLAB reproduction code.
The Figure guide includes length-envelope demographs and mean fluorescence on a
normalized cell, with black/white backgrounds and curved-cell coordinates for
fluorescence and foci. Earlier layouts and all 13 figure types remain available.
Automatic result PNG previews are disabled. Omnipose previews and exports now use
the same native-resolution tiled calculation; see the Mac/Windows comparison guide
before comparing historical and newly processed masks.

## Documentation

| Start here | Purpose |
| --- | --- |
| [Documentation index](docs/README.md) | All current guides |
| [User manual](docs/BACTOMATE_USER_MANUAL.md) / [PDF](docs/BactoMate.pdf) | Complete workflow and control reference |
| [Testing guide — English](GUIDE_TEST_BACTOMATE_EN.md) / [French](GUIDE_TEST_BACTOMATE_FR.md) | Installation and acceptance checks |
| [Custom changes — English](MODIFICATIONS_BACTOMATE_EN.md) / [French](MODIFICATIONS_BACTOMATE_FR.md) | Consolidated changes since the upstream baseline |
| [Simple Analysis](docs/NEW_ANALYSIS.md) / [Figure guide](docs/FIGURE_GUIDE.md) | Conditions, replicates, length-envelope demographs, fluorescence maps, maxima and kymographs |
| [Mac/Windows comparison](docs/MAC_WINDOWS_REPRODUCIBILITY.md) | Shared versions, CPU reference and corrected segmentation failures |
| [Release notes](docs/RELEASE_NOTES.md) | Custom development milestones and validation limits |

## Scientific interpretation and attribution

Cell area uses mask pixels and calibration; length and width are equivalent-ellipse
axes. Display LUTs never change the source fluorescence measurements. Segmentation
labels do not establish tracking identity or pole age. Replicate means are shown
explicitly; cell counts are not automatically biological replicates.

This work builds on [upstream BactoMate](https://github.com/Molinfect/BactoMate),
[Omnipose](https://omnipose.readthedocs.io/), [Cellpose](https://cellpose.readthedocs.io/)
and [Trackastra](https://github.com/weigertlab/trackastra). The figure workflow is
inspired by [MicrobeJ](https://pmc.ncbi.nlm.nih.gov/articles/PMC5010025/); it does not
run the Fiji plugin. See [docs/PAPER_DATA.md](docs/PAPER_DATA.md) for data access.

**If you use this version, cite the original BactoMate article**, and state that you used
Bactomate_custom with its commit (Help > About):

Hallenga, L., Fornoff, S., Pesch, M., Kohlheyer, D., Ahmad, S., Hör, J., Erhardt, M., Popp, P. F.
(2026). *BactoMate: an integrated platform for reproducible bacterial microscopy analysis*.
bioRxiv, [10.64898/2026.08.06.743177](https://doi.org/10.64898/2026.08.06.743177).

License: MIT, as the original; see [LICENSE](LICENSE). The components it installs have their own
licences, and Omnipose is for noncommercial use only: see
[credits and licences](docs/CREDITS_AND_LICENCES.md).
