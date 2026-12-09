import subprocess
import sys
import threading

import pytest

from signal_lab.config import Settings
from signal_lab.domain.errors import AppError
from signal_lab.providers.pipeline import TrainingPipeline


def test_timeout_kills_training_process(monkeypatch, tmp_path):
    original = subprocess.Popen
    processes = []

    def sleeping_worker(*args, **kwargs):
        process = original([sys.executable, "-c", "import time; time.sleep(30)"], **kwargs)
        processes.append(process)
        return process

    clock = iter([0, 100])
    monkeypatch.setattr("signal_lab.providers.pipeline.subprocess.Popen", sleeping_worker)
    monkeypatch.setattr("signal_lab.providers.pipeline.time.monotonic", lambda: next(clock, 100))
    with pytest.raises(AppError) as caught:
        TrainingPipeline(
            Settings(database_path=tmp_path / "test.db", training_timeout_seconds=10)
        ).run({"dataset": {}}, threading.Event())
    assert caught.value.code == "training_timeout"
    assert processes[0].poll() is not None
