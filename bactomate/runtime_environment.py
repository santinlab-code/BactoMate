"""Process-wide defaults applied before PyTorch or Omnipose is imported."""
import os
import sys


def configure_windows_cpu_threads(*, platform=None, environ=None):
    """Keep explicit user settings; normal Windows launches start with one CPU thread."""
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    if platform == 'win32':
        environ.setdefault('OMP_NUM_THREADS', '1')
        environ.setdefault('MKL_NUM_THREADS', '1')


def skip_omnipose_standalone_gui(modules=None):
    """Importing cellpose_omni also imports its own GUI, which BactoMate never opens.

    That import downloads five sample images from GitHub without a timeout, so a first
    launch on an offline or filtered computer crashed or waited forever. A None entry makes
    Python raise ImportError, which cellpose_omni already handles as "GUI not installed".
    """
    modules = sys.modules if modules is None else modules
    modules.setdefault('cellpose_omni.gui', None)
