# Credits and licences

Checked **2 January 2027**. This page is information, not legal advice.

## Original work

BactoMate was created by its authors, in the
[Molinfect/BactoMate](https://github.com/Molinfect/BactoMate) repository, under the MIT licence.
Bactomate_custom is a modified version of BactoMate 2.9.5 (commit `2dfd181`), made by SantinLab.
It is not an official release and is not endorsed by the authors. We thank them for this important work.
Their copyright notice is kept in [LICENSE](../LICENSE). What was changed is listed in the
[change summary](../MODIFICATIONS_BACTOMATE_EN.md).

Please cite:

Hallenga, L., Fornoff, S., Pesch, M., Kohlheyer, D., Ahmad, S., Hör, J., Erhardt, M., Popp, P. F.
(2026). *BactoMate: an integrated platform for reproducible bacterial microscopy analysis*.
bioRxiv, [10.64898/2026.08.06.743177](https://doi.org/10.64898/2026.08.06.743177).

The preprint itself is marked "no reuse": its text and figures must not be copied.

## Main components

Also cite the segmentation, foci or tracking method that you used.

| Component | Licence stated in the package |
| --- | --- |
| BactoMate and the custom changes | MIT |
| PyQt6 (interface) | GPL v3 |
| bioio-czi, aicspylibczi (Zeiss CZI files), readlif (Leica LIF files) | GPL v3 |
| Qt libraries (PyQt6-Qt6) | LGPL v3 |
| Omnipose 1.1.4 | Omnipose NonCommercial License, University of Washington: **noncommercial use only** |
| cellpose-omni, Cellpose, Trackastra, Spotiflow | BSD |

Downloaded models can have their own conditions: check them before any commercial use.

## Why there is no ready-made app

An app file would contain all these components. The GPL (PyQt6 and the CZI and LIF readers) does
not allow added restrictions, and the Omnipose licence adds one (noncommercial use), so
distributing them together is questionable. Bactomate_custom is a research tool for the lab and
its colleagues, and is shared as source code only.
Installing from source is different: each user obtains the components from their own publishers.
