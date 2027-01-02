# Bactomate_custom — roadmap

Updated **2 January 2027**. Items are ordered by expected benefit, not by date.
What is already delivered is in the [release notes](RELEASE_NOTES.md).

## To decide

| Topic | Current state | Options and trade-offs |
| --- | --- | --- |
| CPU speed on Windows | Segmentation uses one CPU thread, chosen in November while investigating a stall on one Windows PC. With the correct engine, a synthetic 1024² image took 15.0 s with one thread and 5.5 s with four (Linux), with identical masks. | Use several threads by default (faster, but the original stall must be retested on that PC), add an opt-in setting (safest), or keep one thread. |
| NVIDIA cards not used by Omnipose | omnipose 1.1.4 swaps two arguments, so it asks for an invalid CUDA device and falls back to the CPU even when **Use GPU** is ticked (read in the code, not yet run on an NVIDIA computer). Unticking the box is fixed. | Pass the CUDA device explicitly: faster, but the masks must first be compared with the CPU on a real NVIDIA computer. |
| Ready-to-run packages | They contain PyQt6 and the CZI and LIF readers (GPL v3), and Omnipose (noncommercial only), see [credits and licences](CREDITS_AND_LICENCES.md). | Get legal advice, replace PyQt6 with PySide6 (LGPL, a large change to test everywhere) and leave out the CZI and LIF readers, or distribute source only. |
| Cellpose 4.3 | See below. | Stay on 4.2 (current choice) or offer `cpsam_v2` as an additional model. |
| Model files from other people | Some paths open `.pth` files with `weights_only=False`, which can run code contained in the file. Only open models from people you trust. | Restrict loading to weights. Very old or unusual custom checkpoints could stop loading. |

## Cellpose 4

The article *Cellpose4: improved generalization for biological segmentation*
(Pachitariu, Rariden and Stringer, Nature Methods, 22 December 2026,
[10.1038/s41592-026-03283-8](https://doi.org/10.1038/s41592-026-03283-8)) describes
models based on Segment Anything (Cellpose-SAM) and DINOv3.

- BactoMate already includes Cellpose 4: version **4.2.1.1**, with the `cpsam` model
  (menu entry Cellpose-SAM). Omnipose remains the bacterial reference.
- Not included: `cpsam_v2` (fewer spurious masks in low-contrast regions, according to
  its authors) and the DINOv3 models `cpdino`/`cpdino-vitb`, which need an extra package
  installed from GitHub. Cellpose training data are licensed CC-BY-NC.
- Cellpose **4.3**, released the same day, changes mask reconstruction and normalization
  code. The version is therefore locked below 4.3, so that results do not change silently.
- Before adding a model: compare it with Omnipose and `cpsam` on annotated images of our
  own bacteria, on macOS and Windows.

## Next

1. **Test on real computers:** Windows with and without an NVIDIA GPU, macOS on Apple
   Silicon, with real ND2 files. CI has no GPU and uses drawn bacteria.
2. **Feedback:** testers report problems in
   [GitHub Issues](https://github.com/santinlab-code/BactoMate/issues), with the build shown in
   Help → About, what they did and the latest log.

## Later

- Reject `.pth` files that do not match the selected Omnipose network with an explicit error.
- Split the largest interface files (Segmentation is about 6,000 lines) to make changes safer.
- Update the dependency locks deliberately (`setup/locks/update_locks.sh`), a few times a
  year, with the full tests on both systems.
