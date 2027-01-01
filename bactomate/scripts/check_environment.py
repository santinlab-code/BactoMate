#!/usr/bin/env python3
"""
Check that BactoMate's required and optional dependencies are available.
Run from CLI: python -m bactomate.scripts.check_environment
Or from GUI: Help → Check environment

This checks the **current process** (the one running the GUI). When running from
the .app, conversion, batch, analyze, and U-Net run in this same process, so
the result applies to those features.
"""
from __future__ import annotations

import sys
import json


def _running_from_app_bundle() -> bool:
    """True when app root is inside a .app bundle."""
    try:
        from bactomate.gui.paths import get_app_root
        root = get_app_root()
        return "Contents/Resources" in str(root) or (root.parent / "MacOS").is_dir()
    except Exception:
        return False


def check_environment() -> str:
    """Check imports in this process and return a multi-line report (OK or missing/error per component)."""
    lines = ["BactoMate environment check", "=" * 40]
    from bactomate.modules.segmentation_runtime import environment_snapshot, baseline_issues
    lines.append(json.dumps(environment_snapshot(), indent=2))
    issues = baseline_issues()
    lines.append('Segmentation baseline: ' + ('matches' if not issues else '; '.join(issues)))
    lines.append('For a Mac/Windows reference comparison, uncheck Use GPU on both computers.')
    lines.append("(Checking this process — the one running the GUI.)")
    lines.append("")
    all_ok = True

    # Core (required for GUI and basic use)
    deps = [
        ("numpy", "NumPy"),
        ("tifffile", "tifffile"),
        ("pandas", "pandas"),
        ("openpyxl", "openpyxl (Excel)"),
        ("skimage", "scikit-image"),
        ("PyQt6", "PyQt6"),
    ]
    for module, label in deps:
        try:
            __import__(module)
            lines.append(f"  OK   {label}")
        except ImportError as e:
            lines.append(f"  MISS {label}: {e}")
            all_ok = False

    # Microscopy: BioIO (primary) and legacy readers
    optional = [
        ("bioio", "BioIO (microscopy import)"),
        ("nd2", "ND2 (Nikon)"),
        ("PIL", "Pillow (image labels)"),
    ]
    for module, label in optional:
        try:
            __import__(module)
            lines.append(f"  OK   {label}")
        except ImportError as e:
            lines.append(f"  ---  {label} (optional, not available: {e})")
        except Exception as e:
            lines.append(f"  FAIL {label}: {type(e).__name__}: {e}")

    # BioIO plugins (optional; report which formats are available)
    try:
        from bactomate.modules.bioio_reader import is_available as bioio_available
        if bioio_available():
            try:
                from bactomate.modules.bioio_reader import get_available_plugins
                plugins = get_available_plugins()
                if plugins:
                    lines.append(f"  OK   BioIO plugins: {', '.join(plugins)}")
                else:
                    lines.append("  OK   BioIO (plugins: install bioio-ome-tiff, bioio-czi, bioio-lif, bioio-nd2 as needed)")
            except Exception:
                lines.append("  OK   BioIO (plugin list skipped)")
        else:
            lines.append("  ---  BioIO not available")
    except Exception:
        lines.append("  ---  BioIO check skipped")

    lines.append("")
    # Clarify what the check means and how scripts run
    if _running_from_app_bundle():
        lines.append("From .app: conversion, batch, analyze, U-Net run in this same process (in-process),")
        lines.append("so the results above apply to those features.")
    else:
        lines.append("From dev/source: scripts may run in a subprocess using the same Python as this process.")
    lines.append("")

    if all_ok:
        lines.append("Result: All required dependencies are available in this process.")
    else:
        lines.append("Result: Some required dependencies are missing. Install with: pip install -r requirements.txt")
    return "\n".join(lines)


def _check_microscopy_import() -> None:
    import bioio  # noqa: F401
    import bioio_czi, bioio_lif, bioio_nd2, bioio_ome_tiff  # noqa: F401, E401


def _check_spotiflow() -> None:
    from spotiflow.model import Spotiflow  # noqa: F401


def _check_ilp_tracking() -> None:
    """Solve two cells over three frames: importing motile does not reveal an API mismatch."""
    import networkx as nx
    from trackastra.tracking import ilp
    graph = nx.DiGraph()
    for t in range(3):
        for cell in range(2):
            graph.add_node(2 * t + cell, time=t, label=cell + 1, coords=(10. * cell, float(t)), weight=.9)
    for t in range(2):
        for a in range(2):
            for b in range(2):
                graph.add_edge(2 * t + a, 2 * (t + 1) + b, weight=.9 if a == b else .1)
    edges = ilp.track_ilp(graph, ilp_config='gt').number_of_edges()
    if edges != 4:
        raise RuntimeError(f'expected 4 links, got {edges}')


def _check_trackastra_sam2() -> None:
    import trackastra_pretrained_feats  # noqa: F401


def _check_cellpose_sam() -> None:
    from cellpose.models import CellposeModel  # noqa: F401


def _check_unet() -> None:
    import tensorflow  # noqa: F401


FEATURE_CHECKS = (
    ('Microscopy import (BioIO: ND2, CZI, LIF, OME-TIFF)', _check_microscopy_import),
    ('Spotiflow foci detection', _check_spotiflow),
    ('Trackastra ILP tracking', _check_ilp_tracking),
    ('Trackastra SAM2 features', _check_trackastra_sam2),
    ('Cellpose-SAM segmentation', _check_cellpose_sam),
    ('U-Net (TensorFlow)', _check_unet),
)


def check_features(checks=FEATURE_CHECKS) -> bool:
    """Exercise the features whose dependencies load only when used. No model is downloaded."""
    ok = True
    for label, check in checks:
        try:
            check()
            print(f'  OK   {label}', flush=True)
        except Exception as exc:
            ok = False
            print(f'  FAIL {label}: {type(exc).__name__}: {exc}', flush=True)
    return ok


def segmentation_smoke_test() -> None:
    """Segment nine drawn bacteria with the actual CPU model, including fractional rescaling.

    Checking the cell count matters: a wrong engine returns masks of the right size that
    miss most cells.
    """
    from bactomate.modules.segmentation_runtime import evaluate_omnipose_plane, baseline_issues
    issues = baseline_issues()
    if issues:
        raise RuntimeError('; '.join(issues))
    from bactomate.gui.omnipose_pretrained_cache import ensure_builtin_in_bactomate_cache
    from bactomate.gui.omnipose_utils import load_cellpose_segmentation_model
    import numpy as np
    checkpoint = ensure_builtin_in_bactomate_cache('bact_phase_omni')
    model = load_cellpose_segmentation_model(gpu=False, loader_path=checkpoint, model_type='bact_phase_omni')
    y, x = np.indices((192, 192))
    image = np.full((192, 192), 2000.)
    for cell in range(9):
        dy, dx, angle = y - 32 - 64 * (cell // 3), x - 32 - 64 * (cell % 3), .5 * cell
        along = dx * np.cos(angle) + dy * np.sin(angle)
        across = dy * np.cos(angle) - dx * np.sin(angle)
        distance = np.hypot(np.maximum(abs(along) - 14, 0), across)
        image -= 1100 / (1 + np.exp((distance - 5) / .8))
    image = image.astype(np.float32)
    for diameter in (30., 33.):
        mask = evaluate_omnipose_plane(model, image, diameter=diameter)
        if mask.shape != image.shape:
            raise RuntimeError('Segmentation smoke test changed the image dimensions.')
        cells = np.count_nonzero(np.unique(mask))
        if cells != 9:
            raise RuntimeError(f'Segmentation found {cells} of 9 bacteria at diameter {diameter:g}.')
    print('Segmentation smoke test OK (CPU, 9 of 9 bacteria at diameters 30 and 33).')


def main() -> int:
    if '--segmentation-smoke-test' in sys.argv:
        try:
            segmentation_smoke_test()
            return 0
        except Exception as exc:
            print(f'Segmentation smoke test FAILED: {exc}', file=sys.stderr)
            return 1
    if '--features' in sys.argv:
        return 0 if check_features() else 1
    if '--segmentation-only' in sys.argv:
        from bactomate.modules.segmentation_runtime import environment_snapshot, baseline_issues
        print(json.dumps(environment_snapshot(), indent=2))
        issues = baseline_issues()
        for issue in issues:
            print(issue)
        return 1 if issues else 0
    report = check_environment()
    print(report)
    return 0 if "All required" in report else 1


if __name__ == "__main__":
    sys.exit(main())
