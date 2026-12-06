"""Verify nested GNOME test teardown on a host with a user systemd manager."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


DETACHED_CHILD = """
import os
from pathlib import Path
import signal
import sys
import time

if sys.argv[2] == "stubborn":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
fields = Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()
marker = Path(sys.argv[1])
temporary_marker = marker.with_suffix(".tmp")
temporary_marker.write_text(f"{os.getpid()} {fields[19]}")
temporary_marker.replace(marker)
time.sleep(60)
"""

PROBE = """
import os
from pathlib import Path
import subprocess
import sys
import time

assert os.environ["DBUS_SESSION_BUS_ADDRESS"] != sys.argv[2]
assert os.environ["DISPLAY"] != sys.argv[3]
subprocess.run(["xdpyinfo"], stdout=subprocess.DEVNULL, check=True, timeout=5)
child = subprocess.Popen(
    [sys.executable, "-c", sys.argv[4], sys.argv[1], sys.argv[6]],
    start_new_session=True,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
deadline = time.monotonic() + 5
while not Path(sys.argv[1]).exists() and time.monotonic() < deadline:
    assert child.poll() is None
    time.sleep(0.02)
assert Path(sys.argv[1]).exists()
sys.exit(int(sys.argv[5]))
"""


def check_cleanup(runner, exit_code, marker, stubborn=False):
    """Run a probe and require cleanup of a separate-session child.

    Parameters: runner - launcher path, exit_code - workload exit status, marker - PID evidence path,
        stubborn - whether the detached child ignores SIGTERM.
    Returns: None.
    """
    print(f"runner={runner}, exit_code={exit_code}, marker={marker}, stubborn={stubborn}", flush=True)
    result = subprocess.run(
        [
            "bash", str(runner), sys.executable, "-c", PROBE, str(marker),
            os.environ.get("DBUS_SESSION_BUS_ADDRESS", ""),
            os.environ.get("DISPLAY", ""), DETACHED_CHILD, str(exit_code),
            "stubborn" if stubborn else "normal",
        ],
        check=False,
        env=dict(os.environ, LC_ALL="C"),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=30,
    )
    print(result.stdout, end="")
    assert marker.exists(), "The detached child never started"
    pid, start_time = marker.read_text().split()
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    except FileNotFoundError:
        fields = None
    assert fields is None or fields[19] != start_time or fields[0] == "Z", (
        f"Detached process {pid} survived launcher exit {exit_code}"
    )
    if stubborn:
        assert result.returncode != 0 and "result: timeout" in result.stdout, result.stdout
    else:
        assert result.returncode == exit_code, result.stdout
    print(f"Detached process {pid} was cleaned up after workload exit {exit_code}")
    print(None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runner", type=Path, default=Path(__file__).with_name("run_isolated_gnome.sh")
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="awt-gnome-cleanup.") as scratch:
        runner = args.runner.resolve()
        for exit_code in (0, 7):
            check_cleanup(runner, exit_code, Path(scratch) / str(exit_code))
        check_cleanup(runner, 0, Path(scratch) / "stubborn", stubborn=True)
