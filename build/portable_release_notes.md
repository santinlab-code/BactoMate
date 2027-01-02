**Modified version of [BactoMate](https://github.com/Molinfect/BactoMate), not an official release of
its authors.** Please cite the original article: Hallenga et al. 2026, bioRxiv,
[10.64898/2026.08.06.743177](https://doi.org/10.64898/2026.08.06.743177).
[Credits and licences](https://github.com/santinlab-code/BactoMate/blob/BactoMate_Custom_New-Analyses/docs/CREDITS_AND_LICENCES.md).

Ready-to-run Bactomate_custom, built from commit `@COMMIT@` of `BactoMate_Custom_New-Analyses`.
No Python installation is needed.

| Computer | File | Start |
| --- | --- | --- |
| Windows 10/11, 64-bit | `Bactomate_custom-win64.zip` | Right-click the ZIP > Properties > Unblock, extract it, then open `Bactomate_custom.bat` |
| Mac with Apple Silicon (M1 or later), macOS 14.4+ | `Bactomate_custom-macOS.dmg` | Drag Bactomate_custom to Applications, open it, then System Settings > Privacy & Security > Open Anyway |

Each package contains a "READ ME FIRST" file with the details. Windows and macOS show a security
warning the first time because this laboratory version has no commercial signature.

**If you installed BactoMate on Windows before January 2027, redo the segmentations made with it:**
that installation could contain an old engine that misses most bacteria
([details](https://github.com/santinlab-code/BactoMate/blob/BactoMate_Custom_New-Analyses/docs/RELEASE_NOTES.md)).

Cellpose-SAM, Spotiflow, Trackastra and the Omnipose model `bact_phase_affinity` are downloaded
the first time you use them; the Omnipose phase and fluorescence models are included.

The Windows package computes on the CPU. For an NVIDIA graphics card, install from source.

**Feedback:** please send the version shown in Help > About, what you did, and the latest log file.
