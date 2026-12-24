# GNOME Shell window tiling configuration

[Back to the README](../README.md)

## Installer components and their settings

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

## GSettings reference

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

The extension has no graphical preferences dialog, so use `gsettings` or the installer. This extension owns
its own keyboard shortcuts (Super+T / Super+Shift+T and their Ctrl variants);
the desktop-wide shortcut catalog lives in `linux_hotkey_setup`.

## Environment variable reference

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
| `ACC_TRACKER_STATE_DIR` | `~/.local/state/codex-agent-tracker` | `windows.js` (`GLib.getenv('ACC_TRACKER_STATE_DIR')`) | Agent Command Center tracker state directory; shared stack var owned by `linux_agent_command_center`, formerly `CODEX_AGENT_TRACKER_STATE_DIR`. |

An installer variable that is set but empty counts as unset. To clear the width
list completely, set it to `"[]"` with `gsettings` instead.

`AWT_KITTY_TILE_GAP` is also read by the running extension. If it is set in the
environment GNOME Shell starts with, it wins over the stored `kitty-tile-gap`
setting until you remove it and log in again.

### Shared installer variables

These are read only while the installer runs. None of them is required.

| Variable | Default | Effect |
| --- | --- | --- |
| `DISABLE_USER_EXTENSIONS` | `on` | `on` makes sure GNOME allows user extensions; `off` leaves that setting alone. Any other value stops the install. |
| `ISC_HOTKEY_INTERACTIVE` | `0` | `1` lets you press the shortcuts instead of typing them, when using the component installer in a terminal. |
| `TARGET_USER` | current user | Desktop account to install for. With `sudo`, the account that ran `sudo` is used instead. |
| `ISC_CONFIG_NAME` | `default.json` | Selection file in `installation_configs/`; same as `--config`. |
| `ISC_LOG_DIR` | repo `.log/` | Folder for the component installer's log, `installer_components.log`. |
| `ISC_LOG_LEVEL` | `debug` | Least important message to log: `verbose`, `debug`, `info`, `warn` or `error`. |
| `XDG_STATE_HOME` | `~/.local/state` | Records of installed components go to `isc/receipts/` below this folder. |
| `ISC_FUNCTIONS_DIR` | bundled copy | Another copy of the installer support files, for development. |
| `CARGO_HOME`, `RUSTUP_HOME` | Cargo's own defaults | Where your Rust toolchain lives, if it is not in the usual place. |
| `CARGO_TARGET_DIR` | repo `target/` | Folder for Cargo's build files. |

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
