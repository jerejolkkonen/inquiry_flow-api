import subprocess
import sys


def test_simulator_rejects_a_count_above_10():
    result = subprocess.run(
        [sys.executable, "scripts/simulate_inquiry.py", "11"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
