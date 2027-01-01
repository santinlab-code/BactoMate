"""
BactoMate – batch processing and analysis GUI for microscopy (Omnipose, tracking).
"""
__version__ = "2.9.5"

# Run before GUI patches import Omnipose/PyTorch, also in CLI subprocesses.
from bactomate.runtime_environment import configure_windows_cpu_threads as _configure_threads
from bactomate.runtime_environment import skip_omnipose_standalone_gui as _skip_omnipose_gui
_configure_threads()
_skip_omnipose_gui()
