# Project Guidance

This repository owns the automatic same-application window tiling GNOME Shell
extension and its parameterized installer.

Keep the extension independent from the broader Linux hotkey setup. The
installer must accept the desired GNOME accelerator as an argument, install
idempotently for the target desktop user, and avoid hard-coded checkout paths.

After changing installed behavior, run tests, deploy the extension to the
current machine, and verify GNOME reports it as active.

Activating edited extension code requires reloading GNOME Shell. The
`linux-configuration` skill is the single source of truth for the safe reload
procedure; follow it rather than restating or diverging from it here.

Run nested GNOME Shell/Xvfb checks through `tests/run_isolated_gnome.sh`.
Put the workload inside the launcher so GNOME's input-method and D-Bus
children exit with the test, including when a child has its own process
group. The existing VM check uses a VM desktop that is already running.
