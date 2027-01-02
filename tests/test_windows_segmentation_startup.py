"""Fresh Windows CPU startup and offline sizing for local Omnipose weights."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace, ModuleType
import sys

import numpy as np
import pytest

from bactomate.runtime_environment import configure_windows_cpu_threads
from bactomate.gui.omnipose_pretrained_cache import ensure_bacterial_size_fallback
from bactomate.modules.segmentation_runtime import configure_inference, evaluate_omnipose_plane


@pytest.mark.parametrize('platform', ['win32', 'darwin', 'linux'])
def test_cpu_environment_is_set_before_heavy_imports_and_only_on_windows(platform):
    environment = {'OTHER_SETTING': 'keep'}
    configure_windows_cpu_threads(platform=platform, environ=environment)
    expected = {'OTHER_SETTING': 'keep'}
    if platform == 'win32':
        expected.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    assert environment == expected


def test_explicit_native_thread_settings_are_preserved():
    environment = {'OMP_NUM_THREADS': '4', 'MKL_NUM_THREADS': '2'}
    configure_windows_cpu_threads(platform='win32', environ=environment)
    assert environment == {'OMP_NUM_THREADS': '4', 'MKL_NUM_THREADS': '2'}


def test_local_size_parameters_match_the_existing_404_fallback(tmp_path):
    path = ensure_bacterial_size_fallback(tmp_path)
    parameters = np.load(path, allow_pickle=True).item()
    assert parameters.keys() == {'A', 'smean', 'diam_mean', 'ymean'}
    np.testing.assert_array_equal(parameters['A'], np.zeros(256))
    np.testing.assert_array_equal(parameters['smean'], np.zeros(256))
    assert parameters['diam_mean'] == 30. and parameters['ymean'] == 0.
    assert not list(tmp_path.glob('*.tmp'))


def test_existing_size_estimator_is_never_replaced(tmp_path):
    path = tmp_path/'size_bact_phase_omnitorch_0.npy'
    np.save(path, {'A': np.arange(256), 'diam_mean': 19.})
    original = path.read_bytes()
    assert ensure_bacterial_size_fallback(tmp_path) == path
    assert path.read_bytes() == original


def test_concurrent_local_size_preparation_publishes_only_complete_files(tmp_path):
    with ThreadPoolExecutor(max_workers=4) as executor:
        paths = list(executor.map(lambda _: ensure_bacterial_size_fallback(tmp_path), range(8)))
    assert len(set(paths)) == 1
    assert np.load(paths[0], allow_pickle=True).item()['diam_mean'] == 30.
    assert sorted(p.name for p in tmp_path.iterdir()) == [paths[0].name]


def test_local_model_load_has_sizing_metadata_before_the_backend_can_download(tmp_path, monkeypatch):
    from bactomate.gui import omnipose_utils
    models = ModuleType('cellpose_omni.models')
    models.MODEL_DIR = tmp_path/'upstream-cache'
    result = SimpleNamespace(gpu=True)
    def load(**kwargs):
        path = models.MODEL_DIR/'size_bact_phase_omnitorch_0.npy'
        assert path.is_file(), 'A missing size file would trigger an upstream network request'
        assert np.load(path, allow_pickle=True).item()['diam_mean'] == 30.
        assert kwargs['gpu'] is False and kwargs['omni'] is True
        assert str(kwargs['device']) == 'cpu'
        return result
    models.Cellpose = load
    package = ModuleType('cellpose_omni');package.models = models
    monkeypatch.setitem(sys.modules, 'cellpose_omni', package)
    monkeypatch.setitem(sys.modules, 'cellpose_omni.models', models)
    monkeypatch.setattr(omnipose_utils, 'bootstrap_cellpose_omni_for_bactomate', lambda: None)
    monkeypatch.setattr(omnipose_utils, 'prepare_builtin_pretrained_loader_path', lambda path, name: str(path))
    assert omnipose_utils.load_cellpose_segmentation_model(
        gpu=False, loader_path=tmp_path/'bact_phase_omnitorch_0', model_type='bact_phase_omni') is result


def cpu_runtime(monkeypatch, threads=1):
    calls = []
    fake = SimpleNamespace(
        backends=SimpleNamespace(cudnn=SimpleNamespace(benchmark=True, deterministic=False, allow_tf32=True),
                                 cuda=SimpleNamespace(matmul=SimpleNamespace(allow_tf32=True))),
        get_num_threads=lambda: threads, set_num_threads=lambda n: calls.append(n))
    monkeypatch.setitem(sys.modules, 'torch', fake)
    return fake, calls


def test_ready_cpu_pool_is_not_rebuilt_inside_the_inference_worker(monkeypatch):
    _, calls = cpu_runtime(monkeypatch)
    model = SimpleNamespace(device='cpu', mkldnn=True)
    configure_inference(model);configure_inference(model)
    assert not calls
    assert model.mkldnn is False


def test_inference_logs_runtime_entry_and_elapsed_time_without_changing_parameters(monkeypatch, caplog):
    from bactomate.modules import segmentation_runtime
    _, calls = cpu_runtime(monkeypatch, threads=4)
    class Model:
        device = 'cpu'
        mkldnn = True
        def eval(self, image, **kwargs):
            assert kwargs['diameter'] == 33. and kwargs['tile'] and kwargs['batch_size'] == 1
            return np.zeros(image.shape, np.uint16), None
    with caplog.at_level('INFO', logger='bactomate'):
        mask = evaluate_omnipose_plane(Model(), np.ones((24, 32)), diameter=33.)
    assert mask.shape == (24, 32) and calls == [1]
    assert '[segmentation stage] preparing runtime' in caplog.text
    assert segmentation_runtime.last_segmentation_result()['elapsed_seconds'] >= 0


def test_native_cpu_thread_startup_in_a_fresh_process():
    import importlib.util
    import os
    import subprocess
    if importlib.util.find_spec('torch') is None:
        pytest.skip('Native CPU startup needs the optional PyTorch wheel')
    code = r"""
import sys, threading
import bactomate
import numpy as np
import torch
from bactomate.modules.segmentation_runtime import evaluate_omnipose_plane
if sys.platform == 'win32':
    assert torch.get_num_threads() == 1, torch.get_num_threads()
completed = []
errors = []
class Model:
    device = 'cpu'
    mkldnn = True
    def eval(self, image, **kwargs):
        plane = torch.from_numpy(image)[None, None]
        signal = torch.nn.functional.conv2d(plane, torch.ones((1, 1, 3, 3)), padding=1)
        return (signal[0, 0].numpy() > 0).astype(np.uint16), None
def work():
    try:
        for _ in range(3):
            result = evaluate_omnipose_plane(Model(), np.ones((32, 40)), diameter=30.)
            assert result.shape == (32, 40) and result.min() == 1
            completed.append(True)
    except BaseException as exc:
        errors.append(repr(exc))
thread = threading.Thread(target=work)
thread.start()
thread.join()
assert not errors, errors
assert len(completed) == 3
"""
    environment = dict(os.environ)
    environment.pop('OMP_NUM_THREADS', None)
    environment.pop('MKL_NUM_THREADS', None)
    result = subprocess.run([sys.executable, '-c', code], env=environment,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
