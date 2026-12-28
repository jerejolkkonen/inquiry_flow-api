import importlib.util
from pathlib import Path

import pytest

WORKER_PATH = Path(__file__).resolve().parents[1] / "scripts" / "process_pending.py"

def load_worker():
    spec = importlib.util.spec_from_file_location("process_pending", WORKER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_worker_keeps_checking_when_the_queue_is_empty(monkeypatch):
    worker = load_worker()
    checks = {"count": 0}

    def fake_process():
        checks["count"] += 1
        return False

    def fake_sleep(_seconds):
        if checks["count"] >= 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(worker, "process_one_pending", fake_process)
    monkeypatch.setattr(worker.time, "sleep", fake_sleep)

    worker.run_worker()
    assert checks["count"] == 2
