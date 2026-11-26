"""Set native CPU defaults before Windows imports PyTorch or its math runtime."""
import os
import sys


def configure_windows_cpu_threads(*, platform=None, environ=None):
    """Keep explicit user settings; normal Windows launches start with one CPU thread."""
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    if platform == 'win32':
        environ.setdefault('OMP_NUM_THREADS', '1')
        environ.setdefault('MKL_NUM_THREADS', '1')
