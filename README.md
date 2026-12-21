# Linux Automatic Window Tiling for GNOME Shell

This repository is part of [Mt_stack](https://github.com/mikaeltorni/mt_stack), a collection of independent Linux setup projects.

[![Last commit](https://img.shields.io/github/last-commit/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/m/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/graphs/commit-activity)
[![Issues](https://img.shields.io/github/issues/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/issues)

Linux Automatic Window Tiling is a GNOME Shell extension for shortcut-driven tiling of same-application windows or all eligible windows.

By default, `Super+T` tiles the focused app and `Super+Shift+T` tiles across apps on the current workspace and monitor. Add Ctrl to either shortcut to restore and tile minimized windows. Shortcuts without Alt place windows in ascending ID order, starting at the top left. For Agent Command Center (ACC) terminals on X11, the ID is the permanent white number beside the agent label. Use `Super+Alt+T` for focus-first tiling and rotation. Tiling starts from a shortcut or D-Bus request.

[Quick start](#quick-start) · [Features](#features-of-gnome-shell-window-tiling) · [Dependencies](#repository-dependencies) · [Installation](#install-the-gnome-shell-window-tiling-extension) · [Configuration](#configure-gnome-shell-window-tiling) · [Development](#developing-the-gnome-shell-window-tiling-extension) · [Contributing](#contributing) · [Integration](#integrating-gnome-shell-window-tiling) · [FAQ](#gnome-shell-window-tiling-faq) · [License](#license)

## Quick start

Clone the repository and list its installer components:

```bash
git clone https://github.com/mikaeltorni/linux_automatic_window_tiling.git
cd linux_automatic_window_tiling
bash install.sh --list-components
```

Install the extension from the target user's GNOME session:

```bash
bash install.sh --standalone
```

| Shortcut | Windows tiled |
| --- | --- |
| `Super+T` | Non-minimized windows from the focused app, sorted by window ID |
| `Super+Ctrl+T` | Windows from the focused app, including minimized windows, sorted by window ID |
| `Super+Shift+T` | Non-minimized windows from all eligible apps, sorted by window ID |
| `Super+Ctrl+Shift+T` | Windows from all eligible apps, including minimized windows, sorted by window ID |
| `Super+Alt+T` | Like `Super+T`, but legacy order: focused window first, rotating on repeat |
| `Super+Ctrl+Alt+T` | Like `Super+Ctrl+T`, but legacy cycling order |
| `Super+Shift+Alt+T` | Like `Super+Shift+T`, but legacy cycling order |
| `Super+Ctrl+Shift+Alt+T` | Like `Super+Ctrl+Shift+T`, but legacy cycling order |

Tiling stays on the active workspace and the focused window's monitor. The
Shift shortcuts use the current monitor when there is no focused app window.

![Super+T tiles the focused app, and Super+Shift+T tiles across apps. Add Ctrl to either shortcut to include minimized windows.](docs/window-tiling-modes.svg)

## Requirements

- **Tested on:** Ubuntu 24.04.5 LTS (x86_64) with GNOME Shell 46 on X11 — the workstation VM used for verification.
- GNOME Shell 45–50 (see the extension `metadata.json`); the X11 session is what was verified — geometry probing on Wayland is untested
- A running GNOME Shell session and the `gnome-extensions` CLI for deployment

## Repository dependencies

The standalone command above installs directly from this checkout. It does not fetch setup repositories or require GitHub credentials. It needs the build and desktop tools listed below; obtaining a toolchain or container image can require network access.

Component-menu installs use the included, MIT-licensed `.installer-support/`
package. The extension owns its own tiling shortcuts. The separate
[Ubuntu Hotkeys Setup](https://github.com/mikaeltorni/linux_hotkey_setup) installer
manages workspace navigation and screenshot shortcuts. For window counts and
system metrics, see [Taskbar Window Count](https://github.com/mikaeltorni/linux_taskbar_window_count)
and [Taskbar Monitor](https://github.com/mikaeltorni/linux_taskbar_monitor).

## Features of GNOME Shell Window Tiling

- Only normal, taskbar-visible windows are tiled.
- `Super+T` targets the focused application's tile group. Plain `kitty` and
  per-provider `kitty-agent-*` terminals tile as one group while keeping their
  separate taskbar icons.
- Press `Super+T` once from a fullscreen or maximized window to restore it
  and tile it with the other matching windows. If a window still cannot move
  or resize after leaving fullscreen, it returns to fullscreen.
  Windows outside the selected application, workspace, or monitor keep their state.
- `Super+Shift+T` uses one balanced grid for windows from different applications.
- One window fills the monitor work area.
- Two windows tile left/right when their minimum widths fit.
- Four windows start with a 2x2 grid.
- On a portrait (taller-than-wide) monitor, windows stack top-to-bottom in a single full-width column (two windows are top and bottom, a third continues below and is never cut in half); a configurable minimum tile height keeps a window usable before the next one wraps into a column to the right.
- Other counts use a balanced calculated grid.
- Application minimum sizes can force a less dense grid. For example, three
  GNOME Terminal windows on a small VM display use a 2x2 grid when three
  columns would overlap. Character-cell resize increments can leave small gaps.
  If no uniform grid can fit the application minimum sizes, the original
  window positions, sizes, and maximized/fullscreen/minimized states are restored.
  The journal explains why the request could not fit.
- Kitty uses a 1300px preferred width to choose grid density on wide monitors.
  By default (`AWT_KITTY_TILE_GAP=6`), tiled CLI console Kitty windows (plain
  `kitty` and all `kitty-*` instances) keep a small 6px gap between adjacent
  tiles and from the monitor work-area edges; non-Kitty windows stay flush to
  their cells. Set `AWT_KITTY_TILE_GAP=0` (or `off`) or `kitty-tile-gap` to `0`
  to disable the gap.
- GNOME's work area is used, excluding panels and docks.
- `Super+T` fills the grid from left to right, then top to bottom. For example,
  windows 400 and 403 take the top row of a 2×2 grid, with 420 and 421 below.
  Pressing it again keeps that order even if focus has changed.
  Grids containing ACC terminals right-align a partial final row. In a Kitty
  group, the oldest session starts at the top left and the newest ends at
  the bottom right, including when ACC automatically tiles a new session.
- ACC draws the permanent ID separately from the window title and the numbered
  grid position. On X11 the tiler matches each window in `outline_window_index.json`
  to its `display_id` in `cli_window_ids.json` by `note_id`. It reads these files
  from `$XDG_STATE_HOME/codex-agent-tracker` (normally
  `~/.local/state/codex-agent-tracker`) or `ACC_TRACKER_STATE_DIR`
  if set in GNOME Shell's environment.
- Windows without a matching ACC entry use the last standalone number in their
  title. Unnumbered windows normally follow numbered ones. In a mixed Kitty
  group, plain shells leave the last cell for the newest session. Mutter's stable sequence
  orders unnumbered windows and breaks ties. ACC is optional.
- `Super+Alt+T` puts the focused window first when creating a grid. If the
  windows already fill the grid, it rotates them by one cell. Press `Super+T`
  to restore ascending order. Alt also works with the Ctrl and Shift variants.

## Install the GNOME Shell Window Tiling Extension

### Standalone GNOME Shell installation

From the repository directory, install as the desktop user without sudo:

```bash
bash install.sh --standalone
```

Select both shortcuts independently during installation:

```bash
bash install.sh --standalone --binding '<Super>t' --all-binding '<Super><Shift>t'
```

Standalone mode deploys the complete extension and configures both shortcuts,
application widths, and portrait wrapping. It accepts the existing `AWT_*`
environment overrides below, and `--default` / `--all` are optional aliases for
that complete installation. On a terminal, omitted shortcuts can be typed at
the prompts; non-interactive runs use defaults or supplied values.
Use `bash install.sh --standalone --help` for usage.

### Bundle and component-menu installation

Omit `--standalone` to use the included component menu and
selection/configuration controls. The core is installed when applying
a selection, including an empty selection; queries and uninstall never deploy
or enable the extension. The legacy positional accelerator installs defaults:

```bash
bash install.sh '<Super>t'
bash install.sh --binding '<Control><Alt>t'
bash install.sh --binding '<Super>t' --all-binding '<Super><Shift>t'
```

The equivalent `--binding=<accelerator>` and
`--all-binding=<accelerator>` forms are also accepted. The legacy positional
accelerator remains an alias for `--binding`.

The same choices work in scripted standalone or bundle installs through
environment overrides:

```bash
AWT_BINDING='<Super>t' AWT_ALL_BINDING='<Super><Shift>t' bash install.sh --default
```

For press-to-capture on a terminal, enable the shared capture UI for this
component install through the shared framework:

```bash
ISC_HOTKEY_INTERACTIVE=1 bash install.sh --select keybinding
```

The master bundle passes `AWT_BINDING` / `AWT_ALL_BINDING` overrides through to
this installer. Explicit values bypass interactive capture.

Component-framework flags select exactly what to configure:

```bash
bash install.sh                      # interactive component menu on a TTY
bash install.sh --default            # all default-on components, no prompts
bash install.sh --all                # every component, no prompts
bash install.sh --select keybinding  # only the listed component ids
bash install.sh --list-components    # id<TAB>label<TAB>default, for tooling
bash install.sh --export-selection   # export current component selection
bash install.sh --help              # print installer help
```

`--select`, `--reconfigure`, `--uninstall`, `--config`, and
`--configure-component` also accept `--option=value` syntax. Framework controls
are intentionally separate from `--standalone`; combining them is rejected
before changing the desktop.

Advanced framework queries include `--list-configurable-components`,
`--list-select-configure-components`, and `--list-component-config-values`.
`--configure-component ID` opens a component's registered configuration screen
when one exists; this repository currently exposes its tunings through the
environment and shortcut capture. Use `--config NAME.json` to select an
`installation_configs/` profile, `--export-selection` to export its selection,
and `--auth` to enable the framework's authentication option.

## Configure GNOME Shell Window Tiling

### Available components

All components are default-on, so a plain install reproduces the extension's
built-in behavior. Components write the following GSettings keys.

| Component | gsettings key | Env override | Default |
| --- | --- | --- | --- |
| `keybinding` | `tile-focused-application-windows`, `tile-all-windows` | `AWT_BINDING`, `AWT_ALL_BINDING` | `<Super>t`, `<Super><Shift>t` |
| `per_app_widths` | `application-preferred-widths` | `AWT_APP_WIDTHS` | `kitty:1300` |
| `portrait_stacking` | `portrait-minimum-tile-height` | `AWT_PORTRAIT_MIN_HEIGHT` | `0` |
| `kitty_tile_gap` | `kitty-tile-gap` | `AWT_KITTY_TILE_GAP` | `6` |

`AWT_BINDING` selects the focused-app accelerator and `AWT_ALL_BINDING` selects
the all-app accelerator. The installer adds the Ctrl variant and the Alt
variant (Alt inserted before the final key) to each configured shortcut, so
every registered combo also exists as a legacy-order combo. A shortcut that
already includes Ctrl or Alt is registered once and keeps its meaning:
Ctrl always includes minimized windows, Alt always selects the legacy
focus-anchored cycling order. To update shortcuts saved by an earlier release,
apply the `keybinding` component with your preferred base accelerators.

When the selected tiling shortcuts include `Super+Alt+T`, the Mt_stack
`keybinding` component removes that combination from GNOME's built-in terminal
launcher. Other terminal shortcuts, including `Ctrl+Alt+T`, stay available.
Run `bash install.sh --select keybinding` to apply the change.

Terminals hidden through the ACC taskbar stay outside the grid for both
keyboard shortcuts and background D-Bus calls. Ctrl-click a hidden task in
its workspace recovery menu to show its terminal and make it eligible again.

`AWT_APP_WIDTHS` is a comma- or space-separated list of `name:width` entries.
A `portrait-minimum-tile-height` of `0` (the default) keeps portrait monitors in a
single, full-height column (pure vertical stacking, top to bottom). Set a positive
value (for example `1080`) to wrap windows into side-by-side columns once a column
would fall below that height, keeping many windows usable on a tall monitor. On a TTY the `keybinding`
component uses the shared press-to-capture engine for both keys when
`ISC_HOTKEY_INTERACTIVE=1`; otherwise it uses the configured values or defaults.

### Runtime settings reference

All five keys live in the extension's own schema
`org.gnome.shell.extensions.automatic-window-tiling`, compiled into
`schemas/gschemas.compiled` inside the installed extension directory
`~/.local/share/gnome-shell/extensions/automatic-window-tiling@local/`
(the installer also appends that UUID to `org.gnome.shell enabled-extensions`
and sets `org.gnome.shell disable-user-extensions false`). To change a value
at runtime without the installer, point `gsettings` at the installed schemas:

```bash
SCHEMAS="$HOME/.local/share/gnome-shell/extensions/automatic-window-tiling@local/schemas"
gsettings --schemadir "$SCHEMAS" get  org.gnome.shell.extensions.automatic-window-tiling tile-focused-application-windows
gsettings --schemadir "$SCHEMAS" set  org.gnome.shell.extensions.automatic-window-tiling tile-focused-application-windows "['<Super>t', '<Control><Super>t', '<Super><Alt>t', '<Control><Super><Alt>t']"
gsettings --schemadir "$SCHEMAS" set  org.gnome.shell.extensions.automatic-window-tiling tile-all-windows "['<Super><Shift>t', '<Control><Super><Shift>t', '<Super><Shift><Alt>t', '<Control><Super><Shift><Alt>t']"
gsettings --schemadir "$SCHEMAS" set  org.gnome.shell.extensions.automatic-window-tiling application-preferred-widths "['kitty:1300']"
gsettings --schemadir "$SCHEMAS" set  org.gnome.shell.extensions.automatic-window-tiling portrait-minimum-tile-height 0
gsettings --schemadir "$SCHEMAS" set  org.gnome.shell.extensions.automatic-window-tiling kitty-tile-gap 6
gsettings --schemadir "$SCHEMAS" reset org.gnome.shell.extensions.automatic-window-tiling tile-focused-application-windows
```

You can also use the extension's preferences dialog
(`gnome-extensions prefs automatic-window-tiling@local`). This extension owns
its own keyboard shortcuts (Super+T / Super+Shift+T and their Ctrl variants);
the desktop-wide shortcut catalog lives in `linux_hotkey_setup`.

Additional build environment overrides: `AWT_BIN` selects a prebuilt
`awt-tools` binary and `AWT_RUST_IMAGE` (default `rust:1.99.1-bookworm`)
selects the container image used when no local Rust toolchain is available.

### Environment variables

Environment variables owned by this repository (all prefixed `AWT_`). The
installer reads them from its own process environment; it never writes them
into the user's shell rc files, `/etc/environment`, or systemd units, so there
is nothing to overwrite on the target system.

| Variable | Default | Where read | Effect |
| --- | --- | --- | --- |
| `AWT_BINDING` | `<Super>t` | `install.sh` (`${AWT_BINDING:-}`) | Focused-app tiling accelerator (Ctrl variant added automatically). |
| `AWT_ALL_BINDING` | `<Super><Shift>t` | `install.sh` (`${AWT_ALL_BINDING:-}`) | All-app tiling accelerator. |
| `AWT_APP_WIDTHS` | `kitty:1300` | `lib/tiling_setup.sh` (`${AWT_APP_WIDTHS:-}`) | Comma/space-separated `name:width` preferred widths. |
| `AWT_PORTRAIT_MIN_HEIGHT` | `0` | `lib/tiling_setup.sh` (`${AWT_PORTRAIT_MIN_HEIGHT:-}`) | Portrait-monitor wrap threshold in px (`0` = single column). |
| `AWT_KITTY_TILE_GAP` | `6` | `lib/tiling_setup.sh` (`${AWT_KITTY_TILE_GAP:-}`) | Pixel gap between and around tiled CLI console Kitty windows (`0`/`off` disables; `on` uses default `6`; honored at install and runtime). |
| `AWT_BIN` | repo `dist/awt-tools` | `lib/awt_bin.sh` (`${AWT_BIN:-}`, exported) | Prebuilt helper binary override. |
| `AWT_RUST_IMAGE` | `rust:1.99.1-bookworm` | `scripts/build_awt_tools.sh` (`${AWT_RUST_IMAGE:-}`) | Container image for the build fallback. |
| `AWT_LOG_DIR` | repo `.log/` | `src/logging.rs` (`env::var("AWT_LOG_DIR")`) | Directory for the `awt-tools` helper log (`gsettings_strv.log`); formerly `AUTOMATIC_WINDOW_TILING_LOG_DIR`. |
| `AWT_CURRENT` | empty | `src/gsettings_strv.rs` (`env::var("AWT_CURRENT")`), set by `lib/tiling_setup.sh` | Existing `enabled-extensions` array passed to the `awt-tools` helper for append/remove. |
| `ACC_TRACKER_STATE_DIR` | `~/.local/state/codex-agent-tracker` | `windows.js` (`GLib.getenv('ACC_TRACKER_STATE_DIR')`) | Agent Command Center tracker state directory; shared stack var owned by `linux_agent_command_center`, formerly `CODEX_AGENT_TRACKER_STATE_DIR`. |

`ISC_HOTKEY_INTERACTIVE` (unset) enables press-to-capture for the two tiling
keys on a TTY; it belongs to the shared installer support package owned by
`linux_installation_scripts_functions` and is intentionally unchanged.
`DISABLE_USER_EXTENSIONS` (`on`/`off`, read in `lib/tiling_setup.sh`) is a
stack-shared installer option also read by `linux_monitor_window_hotkeys`, so
it is intentionally left unchanged as well.

The installer can run directly as the desktop user or through `sudo`. When run
through `sudo`, it builds using the `SUDO_USER` toolchain, installs into that
user's local GNOME Shell extension directory, and applies settings through
the user's session bus. It
requires `glib-compile-schemas` (Ubuntu package `libglib2.0-bin`) and builds the
`awt-tools` Rust helper during installation. Provide a current stable Rust/Cargo
toolchain and a C linker (Ubuntu package `build-essential`), or Docker/Podman
for the container build fallback. Ubuntu 24.04's
distribution Cargo 1.75 cannot read the checked-in lockfile; use a current
toolchain through rustup instead. The component menu resolves its included support package offline;
`--standalone` also remains available.

GSettings accelerator changes apply live. If edited extension JavaScript needs
a Shell reload, install the automation tool if missing and use GNOME's in-place
run-dialog reload on X11:

```bash
command -v xdotool || sudo apt install -y xdotool
xdotool key --clearmodifiers alt+F2
sleep 0.5
xdotool type 'r'
xdotool key Return
```

On Wayland, deploy the files and log out and back in to load edited extension
code.

## Developing the GNOME Shell Window Tiling Extension

Runtime modules:

- `extension.js` owns keybinding/D-Bus registration and lifecycle teardown.
- `tiling.js` owns instance settings, focused/all/background placement, cycling,
  and rollback when a grid cannot fit.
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

### GNOME Shell verification scope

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

### Isolated GNOME X11 tests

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

### Live X11 window-tiling verification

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

## Contributing

Before changing installed behavior, read [AGENTS.md](AGENTS.md) and follow the development and verification steps in this README.

## Integrating GNOME Shell Window Tiling

The `installation_scripts` master installer clones this repository and runs it
directly before `linux_hotkey_setup`. It exposes this installer's
`keybinding` component in the repository selection menu. Configure both hotkeys
for the bundle with:

```bash
sudo env AWT_BINDING='<Super>t' AWT_ALL_BINDING='<Super><Shift>t' bash install.sh
```

The same accelerator options are available without the bundle through
`bash install.sh --standalone`.

The background D-Bus interface retains both public entrypoints:

```bash
gdbus call --session --dest org.gnome.shell.extensions.AutomaticWindowTiling \
  --object-path /org/gnome/shell/extensions/automatic_window_tiling \
  --method org.gnome.shell.extensions.AutomaticWindowTiling.TileWindowGroup '0x123456'
gdbus call --session --dest org.gnome.shell.extensions.AutomaticWindowTiling \
  --object-path /org/gnome/shell/extensions/automatic_window_tiling \
  --method org.gnome.shell.extensions.AutomaticWindowTiling.TileWindowGroups "['0x123456', '0x234567']"
```

Replace example IDs with actual X11 window IDs. Invalid or unavailable IDs are
ignored. Both methods preserve focus and the active workspace. They use the
same ascending ID order as plain `Super+T`, including when ACC places a new
terminal. The supplied window selects the application group, workspace and
monitor. Its ID determines its grid position.

ACC alone does not bind `Super+T`. Once this extension is installed and active,
ACC can request tiling on subsequent launches without reinstalling ACC.
Use `Super+Alt+T` for manual cycling.

## Reconfiguring and uninstalling the window-tiling extension

Framework modes track component configuration and support reapplying or
resetting it:

```bash
bash install.sh --detect            # show each component as installed|absent
bash install.sh --reconfigure a,b   # re-apply (idempotent) these component ids
bash install.sh --uninstall a,b     # uninstall these component ids
```

Component uninstall resets its settings to schema defaults; it does not remove
the mandatory extension core. This applies only to the framework/menu path.
To disable or remove the user extension itself, including a standalone install:

```bash
gnome-extensions disable automatic-window-tiling@local
gnome-extensions uninstall automatic-window-tiling@local
```

In the interactive menu (run `bash install.sh` on a terminal, or via the master
installer), already-installed components show a green `✓`. Select one with
**space** to **reconfigure** it (`~`), press **`u`** to mark it for **uninstall**
(`✗`), or press **`r`** to reconfigure every installed component at once. Detection
uses a live check where deterministic and otherwise an install receipt under
`${XDG_STATE_HOME:-~/.local/state}/isc/receipts/`; a component without a reversal
step simply clears that receipt on uninstall.

## GNOME Shell Window Tiling FAQ

### What does `Super+T` tile?

`Super+T` arranges normal, taskbar-visible windows from the focused application's tile group on the current workspace and monitor. Plain `kitty` and `kitty-agent-*` terminal windows can share one group; other application identities remain separate.

### How do I tile every eligible application window?

Press `Super+Shift+T` to tile non-minimized windows from every eligible application. Press `Super+Ctrl+Shift+T` to restore and tile minimized windows too.

### Does the extension tile when an application opens?

No. Tiling starts when a configured shortcut or the extension's D-Bus method is called, so opening a window does not trigger reflow by itself.

### Why can a tiling request leave the original layout unchanged?

An application can refuse a tile that is smaller than its minimum size. If no uniform grid fits every selected window, the extension restores their previous positions, sizes, and maximized, fullscreen, or minimized states.

### How does window tiling work on a portrait monitor?

The default setting stacks windows top to bottom in one full-height column. A positive `portrait-minimum-tile-height` wraps additional windows into another column when the current column would become too short.

### Can a desktop launcher tile windows in the background?

Yes. The `TileWindowGroup` and `TileWindowGroups` D-Bus methods accept X11 window IDs and place groups without changing focus or cycling the current layout.

## Disclaimer and safety

This software is provided under the MIT License on an **“as is”** basis, without warranties of any kind. To the maximum extent permitted by applicable law, the authors and copyright holders shall not be liable for any claims, damages, losses, or other liability arising from the use of this software.

You are solely responsible for determining whether this software is suitable, safe, lawful, and appropriate for your intended use. Unless explicitly stated otherwise, this project is general-purpose software and is not designed, tested, certified, or approved for safety-critical, medical, automotive, aviation, industrial-control, life-support, cybersecurity-critical, financial-critical, or other high-risk use cases.

The authors and copyright holders make no guarantees regarding security, reliability, availability, correctness, compliance, non-infringement, or fitness for any particular purpose.

This notice is intended to clarify the nature of the project and does not impose additional restrictions beyond the MIT License.

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for the full terms.

## Independent public setup entrypoint

This project's root `install.sh` is also used by the public `mt_stack` hub from
a separate checkout. The installer carries its required MIT menu/runtime support
in `.installer-support/`, so a standalone install needs no private framework
repository, private credentials, populated framework cache or hub checkout.
Keep that directory with the source when installing from an archive.

```bash
bash install.sh --list-components
bash install.sh --export-selection
bash install.sh
```

The existing component interface and options documented above remain available;
`ISC_FUNCTIONS_DIR` is an explicit support override. Run
`python3 tests/check_standalone_public.py` to check discovery and selection JSON
with downloads blocked. Runtime extension source is unchanged by this installer
support migration. The standalone support is available on the public default branch.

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

## Installer lifecycle

Run these commands from this checkout. The component IDs printed by discovery
are the same IDs used by the terminal menu and programmatic actions.

| Command | Behavior |
| --- | --- |
| `bash install.sh` | Open component selection on a terminal; use the default/config selection otherwise. |
| `bash install.sh --help` | Show accepted options (`-h` is equivalent). |
| `bash install.sh --list-components` | Print component IDs, labels and defaults. |
| `bash install.sh --default` | Apply default-on components. |
| `bash install.sh --all` | Apply every component. |
| `bash install.sh --select ID,...` | Apply exactly the named components. |
| `bash install.sh --reconfigure ID,...` | Reapply those components through the same install operations. |
| `bash install.sh --uninstall ID,...` | Run the selected removal operations. |
| `bash install.sh --detect` | Print `ID<TAB>installed` or `ID<TAB>absent`. |
| `bash install.sh --export-selection` | Print selection JSON without applying it. |

The shared interface also accepts `--config NAME` (an installation JSON name
or path) and `--auth` (explicit permission for authenticated component actions).
`--config=NAME`, `--select=ID,...`, `--reconfigure=ID,...`,
`--uninstall=ID,...` and `--configure-component=ID` are equivalent forms.
Advanced discovery is available through `--list-configurable-components`,
`--list-select-configure-components` and `--list-component-config-values`;
`--configure-component ID` opens an available nested screen. Atomic owners
return empty advanced listings and reject unavailable nested configuration.

Explicit `--select ""` selects no optional components; a defined mandatory core
or installation preflight still runs. `--uninstall ""` is a no-op. Unknown or
duplicate IDs, missing operands and conflicting modes reject before component
installation/removal. Help, discovery, detection and export perform no installation.
Cancelling the component menu performs no install/removal. Configuration screens
may save their own settings when explicitly accepted.

The shared terminal screen uses arrows to move, Space to toggle, Enter to
apply and `q`/Escape to cancel; installed components support `u` for removal.
A right-arrow detail action appears where the owner provides configuration.
Removal-only selections skip core installation.

The licensed `.installer-support/` package is generated by
`linux_installation_scripts_functions`; `manifest.json` records provenance and
SHA-256 hashes, and `LICENSE.md` retains the MIT grant. It is a shared library
subset, not an application checkout. The default bootstrap requires no private
download or sibling repository. Explicit `ISC_COMPONENT_LIB_DIR` /
`ISC_FUNCTIONS_DIR` overrides remain available for development and the old setup
chain. Regenerate support from its owner rather than editing copies. Bash and
Python 3 are needed for this library; project build/runtime requirements above
still apply.

For example, inspect IDs first, then use the same ID with either interface:

```bash
bash install.sh --list-components
bash install.sh --select keybinding
bash install.sh --detect
bash install.sh --uninstall keybinding
```
