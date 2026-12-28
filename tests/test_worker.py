from scripts.process_pending import run_worker


def test_worker_keeps_checking_when_the_queue_is_empty(monkeypatch):
    checks = {"count": 0}

    def fake_process():
        checks["count"] += 1
        return False

    def fake_sleep(_seconds):
        if checks["count"] >= 2:
            raise KeyboardInterrupt

    monkeypatch.setattr("scripts.process_pending.recover_interrupted_inquiries", lambda: None)
    monkeypatch.setattr("scripts.process_pending.process_one_pending", fake_process)
    monkeypatch.setattr("scripts.process_pending.time.sleep", fake_sleep)

    run_worker()
    assert checks["count"] == 2
