# Linux Automatic Window Tiling for GNOME Shell

This repository is part of [Mt_stack](https://github.com/mikaeltorni/mt_stack), a collection of independent Linux setup projects.

Linux Automatic Window Tiling is a GNOME Shell extension for shortcut-driven tiling of same-application windows or all eligible windows.

Press `Super+T` and every window of the app you are using is arranged side by side, without overlaps. Press `Super+Shift+T` to arrange windows from all your apps. It is for people who want tidy windows on demand while keeping the normal GNOME desktop. It is not a full tiling window manager: nothing moves until you press a shortcut or a program asks for it over D-Bus (the Linux desktop's messaging system).

[![Last commit](https://img.shields.io/github/last-commit/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/commits/master)
[![Commit activity](https://img.shields.io/github/commit-activity/m/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/graphs/commit-activity)
[![Issues](https://img.shields.io/github/issues/mikaeltorni/linux_automatic_window_tiling)](https://github.com/mikaeltorni/linux_automatic_window_tiling/issues)

![Super+T tiles the focused app, and Super+Shift+T tiles across apps. Add Ctrl to either shortcut to include minimized windows.](docs/window-tiling-modes.svg)

[Quick start](#quick-start) · [Features](#features-of-gnome-shell-window-tiling) · [Requirements](#requirements) · [Install](#install-the-gnome-shell-window-tiling-extension) · [Shortcuts](#window-tiling-shortcuts) · [Configuration](#configure-gnome-shell-window-tiling) · [FAQ](#gnome-shell-window-tiling-faq) · [Documentation](#documentation)

## Quick start

Run these commands as your normal user, inside a GNOME session:

```bash
git clone https://github.com/mikaeltorni/linux_automatic_window_tiling.git
cd linux_automatic_window_tiling
bash install.sh --standalone
```

The installer asks for both shortcuts; press Enter to keep `Super+T` and `Super+Shift+T`. If the shortcuts do nothing yet, log out and back in. Then open two or more windows of one app and press `Super+T`.

## Features of GNOME Shell window tiling

- **Tile one app or everything.** One shortcut arranges the focused app; another arranges all eligible windows on the monitor.
- **Bring back minimized windows.** Add Ctrl to restore and tile them too.
- **Stay on the current screen.** Other workspaces and monitors are left alone, and panels and docks are not covered.
- **Get a sensible grid.** Two windows sit left and right, four form a 2x2 grid, and portrait monitors stack windows from top to bottom.
- **Keep a predictable order.** Repeating `Super+T` keeps windows in the same places. Add Alt to rotate them instead.
- **Undo impossible layouts.** If the windows cannot shrink enough to fit, their original layout is restored.
- **Handle Kitty terminals.** They tile as one group, with an adjustable gap between them.
- **Tidy up after a terminal closes.** Ask for background retiling so the remaining same-app windows fill the workspace and monitor.

See [how window tiling behaves](docs/tiling-behavior.md) for grid, ordering, fullscreen and terminal details.

## Requirements

- **Desktop:** GNOME Shell 45–50, as declared in `metadata.json`.
- **Tested on:** Ubuntu 24.04.5 LTS (x86_64), GNOME Shell 46, X11. Wayland and the other GNOME versions have not had the same live testing.
- **Tools:** the `gnome-extensions` command and `glib-compile-schemas` (Ubuntu package `libglib2.0-bin`).
- **To build the small Rust helper:** a current Rust/Cargo toolchain and a C linker (Ubuntu package `build-essential`), or Docker or Podman. Ubuntu 24.04's packaged Cargo 1.75 cannot read this project's lockfile; use [rustup](https://rustup.rs/) instead.

No account, key or other repository is needed. Fetching a toolchain or container image needs network access.

## Install the GNOME Shell window tiling extension

The shortest path is the [quick start](#quick-start). `--standalone` installs everything with default settings and, in a terminal, asks which shortcuts to use. Name both shortcuts in the command to skip the questions:

```bash
bash install.sh --standalone --binding '<Super>y' --all-binding '<Super><Shift>y'
```

To choose features from a menu instead, run:

```bash
bash install.sh
```

Run without `sudo` for a normal install. If you do use `sudo`, the files still go into the desktop user's account.

The menu, and `--select` with the names below, let you choose which settings the installer applies. The extension itself is always installed.

| Component | What it sets |
| --- | --- |
| `keybinding` | The tiling shortcuts |
| `per_app_widths` | Preferred window width per app |
| `portrait_stacking` | How windows stack on portrait monitors |
| `kitty_tile_gap` | The gap around tiled Kitty terminals |

### What the installer changes

- Builds a small helper program in the `dist/` folder of this checkout.
- Copies the extension to `~/.local/share/gnome-shell/extensions/automatic-window-tiling@local/`.
- Turns the extension on and allows GNOME user extensions. Your other enabled extensions stay on.
- Removes `Super+Alt+T` from GNOME's own "open terminal" shortcut if it is set there, because tiling uses it. `Ctrl+Alt+T` is untouched. Uninstalling does not put `Super+Alt+T` back.

The project can also be installed through [Mt_stack](https://github.com/mikaeltorni/mt_stack), which offers it alongside related Linux desktop tools.

### Check, update and uninstall the extension

```bash
# Check that GNOME sees the extension
gnome-extensions info automatic-window-tiling@local

# Update: get the new files and install again
git pull
bash install.sh --standalone

# Remove the extension
gnome-extensions disable automatic-window-tiling@local
gnome-extensions uninstall automatic-window-tiling@local
```

Installing again applies the default settings unless you pass your own values. Uninstalling leaves the cloned folder, which you can delete yourself. After an update, log out and back in so GNOME loads the new code.

## Window tiling shortcuts

| Shortcut | What it tiles |
| --- | --- |
| `Super+T` | Non-minimized windows from the focused app, sorted by window ID |
| `Super+Ctrl+T` | Windows from the focused app, including minimized windows, sorted by window ID |
| `Super+Shift+T` | Non-minimized windows from all eligible apps, sorted by window ID |
| `Super+Ctrl+Shift+T` | Windows from all eligible apps, including minimized windows, sorted by window ID |
| `Super+Alt+T` | Like `Super+T`, but legacy order: focused window first, rotating on repeat |
| `Super+Ctrl+Alt+T` | Like `Super+Ctrl+T`, but legacy cycling order |
| `Super+Shift+Alt+T` | Like `Super+Shift+T`, but legacy cycling order |
| `Super+Ctrl+Shift+Alt+T` | Like `Super+Ctrl+Shift+T`, but legacy cycling order |

Tiling stays on the active workspace and the focused window's monitor.

"Legacy order" starts with the focused window and moves every window one place each time you press the shortcut. The Shift shortcuts use the current monitor when no app window is focused.

### Installer commands

| Command | What it does |
| --- | --- |
| `bash install.sh` | Open the feature menu; without a terminal, install the defaults |
| `bash install.sh --standalone` | Install everything without the menu |
| `bash install.sh --binding KEYS --all-binding KEYS` | Install the defaults with your own shortcuts; also works with `--standalone` |
| `bash install.sh --default` / `--all` | Install default or all components without questions |
| `bash install.sh --select a,b` | Install only the named components |
| `bash install.sh --reconfigure a,b` | Apply the named components' settings again |
| `bash install.sh --uninstall a,b` | Reset the named components to defaults; the extension stays |
| `bash install.sh --list-components` | List component names |
| `bash install.sh --detect` | Show which components are installed |
| `bash install.sh --help` | Show usage |

The [installer reference](docs/installer.md) covers every other option, including saved selections and shortcut capture.

## Configure GNOME Shell window tiling

Set an environment variable when you run the installer, or change the stored GNOME setting (GSettings) at any time. This extension has no graphical preferences window.

| Variable | Default | What it does | GSettings key |
| --- | --- | --- | --- |
| `AWT_BINDING` | `<Super>t` | Shortcut for the focused app | `tile-focused-application-windows` |
| `AWT_ALL_BINDING` | `<Super><Shift>t` | Shortcut for all eligible windows | `tile-all-windows` |
| `AWT_APP_WIDTHS` | `kitty:1300` | Preferred width per app, as `name:width` | `application-preferred-widths` |
| `AWT_PORTRAIT_MIN_HEIGHT` | `0` | Minimum height in pixels on portrait monitors; `0` keeps one column | `portrait-minimum-tile-height` |
| `AWT_KITTY_TILE_GAP` | `6` | Gap in pixels around Kitty windows; `0` or `off` removes it | `kitty-tile-gap` |
| `DISABLE_USER_EXTENSIONS` | `on` | `on` makes sure GNOME allows user extensions; `off` skips that step | none |

Set variables when you install:

```bash
AWT_APP_WIDTHS='kitty:1500' AWT_KITTY_TILE_GAP=0 bash install.sh --standalone
```

Or change a stored setting. Changes apply immediately:

```bash
SCHEMAS="$HOME/.local/share/gnome-shell/extensions/automatic-window-tiling@local/schemas"
gsettings --schemadir "$SCHEMAS" set org.gnome.shell.extensions.automatic-window-tiling kitty-tile-gap 10
```

The [configuration reference](docs/configuration.md) has examples for every key and the build and logging variables.

Writing `disabled` as a shortcut turns that shortcut and its Ctrl and Alt versions off, for example `--all-binding disabled`.

## GNOME Shell window tiling FAQ

### Why does nothing happen when I press the shortcut?

Run `gnome-extensions info automatic-window-tiling@local` to check that the extension is enabled. After a first install, log out and back in. If another program uses the same shortcut, choose a different one with `--binding`.

### Why does the installer stop while building the helper?

It needs a current Cargo with a C linker, or Docker or Podman. If you see an error about the lockfile version, your Cargo is too old: install a current one with [rustup](https://rustup.rs/). If it reports that `glib-compile-schemas` is missing, run `sudo apt install libglib2.0-bin`.

### Why did my settings go back to the defaults?

Every install or `--reconfigure` writes the settings again. Pass the same variables each time, or change the stored settings with `gsettings` after installing.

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

Yes. The `TileWindowGroup` and `TileWindowGroups` D-Bus methods accept X11 window IDs and place groups without changing focus or cycling the current layout. `TileWindowGroupAfterClose` waits for a closing window to disappear, then tiles the remaining windows of its application group on the same workspace and monitor.

## Documentation

- [Tiling behavior and D-Bus interface](docs/tiling-behavior.md)
- [Configuration reference](docs/configuration.md)
- [Installer reference](docs/installer.md)
- [Development and testing](docs/development.md)

### Contributing

Read [AGENTS.md](AGENTS.md) and the [development guide](docs/development.md) before changing the extension. Report problems in the [issue tracker](https://github.com/mikaeltorni/linux_automatic_window_tiling/issues).

## Related GNOME desktop projects

All of these are optional; window tiling works without them.

- [Linux Monitor & Window Hotkeys](https://github.com/mikaeltorni/linux_monitor_window_hotkeys) moves the focused window to another monitor, screen half or workspace.
- [Active Monitor Placement](https://github.com/mikaeltorni/linux_active_monitor_placement) opens new windows on the monitor under the pointer.
- [Linux Agent Command Center](https://github.com/mikaeltorni/linux_agent_command_center) tracks coding-agent terminals. With it, tiled terminals follow its numbering, and terminals you hide in it are not tiled.
- [Linux Taskbar Window Count](https://github.com/mikaeltorni/linux_taskbar_window_count) shows how many windows each app has open.
- [Linux Taskbar Monitor](https://github.com/mikaeltorni/linux_taskbar_monitor) shows CPU, memory, disk, network and GPU use in the panel.
- [Ubuntu Hotkeys Setup](https://github.com/mikaeltorni/linux_hotkey_setup) manages workspace navigation and screenshot shortcuts.

## Disclaimer and safety

The software is provided "as is", without warranty, and is not designed for safety-critical or other high-risk use. Read the [full disclaimer](docs/disclaimer.md).

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for the full terms.
