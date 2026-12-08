"""DISABLE_USER_EXTENSIONS env option gates the disable-user-extensions write.

The installer writes `gsettings set org.gnome.shell disable-user-extensions
false` through due_write_disable_user_extensions in lib/tiling_setup.sh:
unset/on performs the write (current behavior), off skips it with a log line,
and any other value is rejected with exit status 2 and no write.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r'''ROOT="$1"
CALL_LOG="$2"
source "$ROOT/lib/tiling_setup.sh"
installer_log() { printf 'LOG %s\n' "$*" >&2; }
run_as_target() { printf '%s\n' "$*" >>"$CALL_LOG"; [ "${STUB_GSETTINGS_RC:-0}" -eq 0 ]; }
rc=0
due_write_disable_user_extensions || rc=$?
printf 'rc=%s\n' "$rc"
'''


def _run_helper(
    tmp_path: Path,
    environment: dict[str, str] | None = None,
    stub_gsettings_rc: str = "0",
) -> subprocess.CompletedProcess[str]:
    """Run due_write_disable_user_extensions from lib/tiling_setup.sh with stubs.

    Parameters: tmp_path - pytest temp dir holding the call log; environment -
    extra env overrides for the bash process; stub_gsettings_rc - exit status
    the run_as_target stub returns for gsettings calls.
    Returns: the completed bash process with captured streams.
    """
    print(f"tmp_path={tmp_path}, environment={environment}, stub_gsettings_rc={stub_gsettings_rc}")
    call_log = tmp_path / "calls.log"
    call_log.write_text("")
    process_environment = os.environ.copy()
    process_environment.pop("DISABLE_USER_EXTENSIONS", None)
    process_environment["STUB_GSETTINGS_RC"] = stub_gsettings_rc
    if environment is not None:
        process_environment.update(environment)
    result = subprocess.run(
        ["bash", "-c", SCRIPT, "test-due", str(ROOT), str(call_log)],
        capture_output=True,
        text=True,
        check=False,
        env=process_environment,
    )
    print(result)
    print(f"calls={call_log.read_text(encoding='utf-8')}")
    return result


def _calls(tmp_path: Path) -> str:
    """Read the captured run_as_target call log.

    Parameters: tmp_path - pytest temp dir holding the call log.
    Returns: the raw call log contents.
    """
    print(f"tmp_path={tmp_path}")
    return (tmp_path / "calls.log").read_text(encoding="utf-8")


def test_default_unset_writes_disable_user_extensions(tmp_path) -> None:
    """Unset DISABLE_USER_EXTENSIONS keeps the current write behavior.

    Parameters: tmp_path - pytest temp dir. Returns: None.
    """
    print(f"parameters={tmp_path}")
    result = _run_helper(tmp_path)
    assert result.returncode == 0, result.stderr
    assert "rc=0" in result.stdout
    assert "gsettings set org.gnome.shell disable-user-extensions false" in _calls(tmp_path)
    print(None)


def test_on_writes_disable_user_extensions(tmp_path) -> None:
    """DISABLE_USER_EXTENSIONS=on performs the write explicitly.

    Parameters: tmp_path - pytest temp dir. Returns: None.
    """
    print(f"parameters={tmp_path}")
    result = _run_helper(tmp_path, {"DISABLE_USER_EXTENSIONS": "on"})
    assert result.returncode == 0, result.stderr
    assert "rc=0" in result.stdout
    assert "gsettings set org.gnome.shell disable-user-extensions false" in _calls(tmp_path)
    print(None)


def test_off_skips_write_with_log_line(tmp_path) -> None:
    """DISABLE_USER_EXTENSIONS=off skips the write and logs the skip.

    Parameters: tmp_path - pytest temp dir. Returns: None.
    """
    print(f"parameters={tmp_path}")
    result = _run_helper(tmp_path, {"DISABLE_USER_EXTENSIONS": "off"})
    assert result.returncode == 0, result.stderr
    assert "rc=0" in result.stdout
    assert "disable-user-extensions" not in _calls(tmp_path)
    assert "DISABLE_USER_EXTENSIONS=off" in result.stderr
    assert "skipping" in result.stderr
    print(None)


def test_invalid_value_is_rejected_without_write(tmp_path) -> None:
    """Any DISABLE_USER_EXTENSIONS value besides on/off is rejected with rc 2.

    Parameters: tmp_path - pytest temp dir. Returns: None.
    """
    print(f"parameters={tmp_path}")
    result = _run_helper(tmp_path, {"DISABLE_USER_EXTENSIONS": "bogus"})
    assert result.returncode == 0, result.stderr
    assert "rc=2" in result.stdout
    assert "disable-user-extensions" not in _calls(tmp_path)
    assert "invalid DISABLE_USER_EXTENSIONS value 'bogus'" in result.stderr
    print(None)


def test_gsettings_failure_status_propagates(tmp_path) -> None:
    """A failing gsettings write still surfaces its exit status.

    Parameters: tmp_path - pytest temp dir. Returns: None.
    """
    print(f"parameters={tmp_path}")
    result = _run_helper(tmp_path, None, stub_gsettings_rc="1")
    assert result.returncode == 0, result.stderr
    assert "rc=1" in result.stdout
    assert "gsettings set org.gnome.shell disable-user-extensions false" in _calls(tmp_path)
    print(None)


def test_install_core_routes_through_the_env_option() -> None:
    """awt_install_core must not write disable-user-extensions directly.

    Parameters: none. Returns: None.
    """
    print("parameters=none")
    source = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")
    body = source[source.index("awt_install_core() {"):]
    assert "due_write_disable_user_extensions" in body
    direct = [
        line
        for line in body.splitlines()
        if "disable-user-extensions" in line and "gsettings set" in line
    ]
    assert direct == [], f"awt_install_core must not write the key directly: {direct}"
    print(None)
