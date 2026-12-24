# Developing the GNOME Shell window tiling extension

[Back to the README](../README.md)

Runtime modules:

- `extension.js` owns keybinding/D-Bus registration and lifecycle teardown.
- `tiling.js` owns instance settings, focused/all/background placement, cycling,
  pending close-retile waits, and rollback when a grid cannot fit.
- `preferences.js` parses settings and validates effective application widths.
- `layout.js` owns pure grid selection and tile geometry calculations.
- `windows.js` owns GNOME window selection, identity, state management, and final
  frame placement after resizing.

Run the complete local test and build checks:

```bash
./tests/run_tests.sh
```

The runner checks Rust tests and builds, Python tests, Bash syntax, and the
GSettings schema. It requires Cargo, Python with pytest, Node.js, and
`glib-compile-schemas`.

The individual checks can also be run separately:

```bash
cargo test
python3 -m pytest tests -q
bash -n install.sh
glib-compile-schemas --strict schemas
```

The compiled `schemas/gschemas.compiled` file is generated and ignored.

Local Cargo builds honor `CARGO_TARGET_DIR` when locating the built executable.

The installer helper has no external Cargo dependencies. Build it independently
with `bash scripts/build_awt_tools.sh`; `--print` prints the resulting binary
path, and `--help` prints build usage. Its public CLI appends one value to
`AWT_CURRENT`, preserving existing entries and removing duplicates:

```bash
AWT_CURRENT="@as ['existing@local']" dist/awt-tools automatic-window-tiling@local
# ['existing@local', 'automatic-window-tiling@local']
```

Exactly one positional value is required; malformed existing array text is
treated as empty for compatibility. Diagnostics remain separate from its
machine-readable stdout.

## GNOME Shell verification scope

The release checks passed 8 Rust and 101 Python tests, helper builds, shell
syntax, and strict GSettings schema validation. They include public installer
commands in isolated homes, clean installation/reinstallation, failed builds,
invalid commands, target-user sudo builds, both shortcut callbacks, D-Bus
grouping/teardown, and live settings changes.

Actual installation and geometry/cycling were checked on Ubuntu 24.04.5 LTS,
GNOME 46, X11, including independent standalone and clean sudo installations.
GNOME 45–50 are listed as compatible; newer Mutter maximization signatures
have mocked regression coverage. Other GNOME versions and Wayland have not
received the same live VM verification. Application minimum sizes can make a
uniform grid impossible; such requests restore the previous layout.

## Isolated GNOME X11 tests

Use `tests/run_isolated_gnome.sh COMMAND [ARGUMENT ...]` when a check starts
its own GNOME Shell. The command runs from the caller's working directory
with a private Xvfb display, D-Bus session, home and settings. The transient
systemd user unit cleans up every process in the test cgroup, including
IBus, after the workload exits. It limits the test to three minutes and
2 GiB of RAM with no swap.

The launcher requires a running systemd user manager with cgroup v2 memory
control, plus `dbus-run-session`, `xvfb-run`, `Xvfb` and `xauth`. The
workload starts GNOME Shell and checks the extension as needed.

```bash
./tests/run_isolated_gnome.sh bash path/to/gnome-x11-probe.sh >nested-gnome.log 2>&1
python3 tests/check_isolated_gnome_cleanup.py
```

The optional cleanup regression also requires `xdpyinfo`. It checks that a
detached child exits after successful and failed workloads, and that systemd
reports a failure and kills a child that ignores SIGTERM. Pass `--runner PATH`
to check a different launcher with the same command interface. The launcher
prints the transient unit name and its `journalctl --user -u` command.
Workload output and systemd's final status and peak memory are captured by the
redirection above.

## Live X11 window-tiling verification

`tests/check_vm_tiling.py` checks actual GTK window frames after pressing a
configured shortcut twice. It verifies that windows fit the work area without
overlap and that a second press rotates their positions. It moves the selected
windows, so use a dedicated test workspace with at least two GNOME Terminal
windows on the same monitor. For the all-window shortcut, include every eligible
window in that workspace. The checker requires Python 3, `xdotool`, `xprop`,
and `xwininfo` (the latter two are in Ubuntu's `x11-utils` package).

Run inside the VM's X11 desktop, or an SSH shell using that desktop's display,
X authority, runtime directory, and session bus. Use the Alt bindings for this rotation check. The plain
shortcuts deliberately repeat the same order.

```bash
mapfile -t window_ids < <(xdotool search --onlyvisible --desktop "$(xdotool get_desktop)" --class Gnome-terminal)
python3 tests/check_vm_tiling.py --key super+alt+t --windows "${window_ids[@]}"
python3 tests/check_vm_tiling.py --key super+shift+alt+t --windows "${window_ids[@]}"
```

For a window set known to exceed the available grid capacity, add
`--expect-unchanged`. This checks that two repeated requests preserve the
original geometry instead of leaving partially placed windows off-screen.
Pass every eligible window ID, including other applications for the all-window
shortcut. Replace the `ID1` placeholders with numeric X11 window IDs:

```bash
python3 tests/check_vm_tiling.py --expect-unchanged --key super+shift+t --windows ID1 ID2 ID3 ID4
```

## Ubuntu VM installer verification

The follow-up local suite passes 102 Python tests. Its installer fixture preserves
symlinks, including dangling editor-skill links, so unrelated editor integrations
do not prevent isolated public installer checks. The original VM is no longer
available; this fixture change was verified locally through `bash tests/run_tests.sh`.

VM verification on Ubuntu 24.04.5 / GNOME 46 X11 covered repeated standalone
and hub installation, component-menu apply/cancel, and both shortcuts arranging
and cycling three real terminal windows. Unknown component selections are rejected
before deployment; JSON export preserves earlier redirected output.

```bash
python3 tests/check_invalid_selection.py
python3 tests/check_export_stream.py
bash tests/run_tests.sh
```
