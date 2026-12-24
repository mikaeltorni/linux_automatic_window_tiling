# GNOME Shell window tiling behavior

[Back to the README](../README.md)

This page explains which windows are tiled, how the grid is chosen, and how other programs can request tiling.

## Which windows are tiled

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
- Terminals hidden through the taskbar of Agent Command Center (ACC, a separate
  terminal manager) stay outside the grid for both keyboard shortcuts and
  background D-Bus calls. Ctrl-click a hidden task in its workspace recovery
  menu to show its terminal and make it eligible again.

## How the window grid is chosen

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

## Window order and Agent Command Center IDs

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


## Request window tiling over D-Bus

Other programs can tile windows in the background through three D-Bus methods:


The background D-Bus interface provides these public entrypoints:

```bash
gdbus call --session --dest org.gnome.shell.extensions.AutomaticWindowTiling \
  --object-path /org/gnome/shell/extensions/automatic_window_tiling \
  --method org.gnome.shell.extensions.AutomaticWindowTiling.TileWindowGroup '0x123456'
gdbus call --session --dest org.gnome.shell.extensions.AutomaticWindowTiling \
  --object-path /org/gnome/shell/extensions/automatic_window_tiling \
  --method org.gnome.shell.extensions.AutomaticWindowTiling.TileWindowGroups "['0x123456', '0x234567']"
gdbus call --session --dest org.gnome.shell.extensions.AutomaticWindowTiling \
  --object-path /org/gnome/shell/extensions/automatic_window_tiling \
  --method org.gnome.shell.extensions.AutomaticWindowTiling.TileWindowGroupAfterClose '0x123456'
```

Replace example IDs with actual X11 window IDs. Invalid or unavailable IDs are
ignored. All methods preserve focus and the active workspace. They use the
same ascending ID order as plain `Super+T`, including when ACC places a new
terminal. The supplied window selects the application group, workspace and
monitor. Its ID determines its grid position.

`TileWindowGroupAfterClose` is for the window that is about to close. It
captures that window's application group, workspace and monitor while the
window still exists, waits up to three seconds for the window to disappear,
then tiles the remaining non-minimized windows in the same application group
on that workspace and monitor without switching to it. If the window does not
disappear, or if no matching windows remain, no placement happens.

ACC alone does not bind `Super+T`. Once this extension is installed and active,
ACC can request tiling on subsequent launches without reinstalling ACC.
Use `Super+Alt+T` for manual cycling.
