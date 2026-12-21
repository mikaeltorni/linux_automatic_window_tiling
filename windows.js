/**
 * GNOME Shell window selection and state management for automatic tiling.
 *
 * This module owns application identity, tile eligibility, and the state
 * transitions needed before and after a window is moved into a tile.
 */

import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import { isPositive } from './layout.js';

/**
 * Determine whether ACC has reserved this terminal for taskbar recovery.
 * Parameters: win - potential Meta.Window.
 * Returns: whether tiling must leave this window hidden.
 */
function isHiddenAccWindow(win) {
  print(`isHiddenAccWindow parameters win=${win}`);
  // The taskbar owns visibility once it has matched the restored session.
  // Kitty's instance name protects the window before the taskbar discovers it.
  const result = win?._accTaskbarHidden ??
    Boolean(win?.get_wm_class_instance?.()?.startsWith('acc-hidden-startup:'));
  print(result);
  return result;
}

/**
 * Extract the numeric window ID displayed in a window title.
 *
 * For windows without a matched ACC overlay, use the last standalone number
 * (for example 399 in "CX3-2 399"). A trailing " ·N" badge is skipped.
 * Parameters: win - window whose title is read.
 * Returns: the parsed title ID, or null when the title has no bare number.
 */
export function getWindowTitleId(win) {
  print(`getWindowTitleId parameters win=${win}`);
  const title = typeof win?.get_title === 'function' ? String(win.get_title() ?? '') : '';
  const tokens = title.split(/\s+/).filter(Boolean);
  for (let index = tokens.length - 1; index >= 0; index--) {
    if (/^\d+$/.test(tokens[index])) {
      const result = Number(tokens[index]);
      print(result);
      return result;
    }
  }
  print(null);
  return null;
}

/**
 * Read Mutter's hexadecimal X11 identifier, ignoring native Wayland descriptions.
 * Parameters: win - candidate Meta.Window.
 * Returns: numeric XID or null when the window has no X11 description.
 */
export function getWindowXid(win) {
  print(`getWindowXid parameters win=${win}`);
  const description = win?.get_description?.();
  const result = /^0x[0-9a-f]+$/i.test(description) ? Number(description) : null;
  print(result);
  return result;
}

/**
 * Decode one optional ACC window index.
 * Parameters: filename - published JSON file name relative to the tracker state directory.
 * Returns: window records, or an empty array when the index is unavailable.
 */
function readAccWindows(filename) {
  print(`readAccWindows parameters filename=${filename}`);
  let rows = [];
  try {
    const directory = GLib.getenv('ACC_TRACKER_STATE_DIR') ||
      GLib.build_filenamev([GLib.get_user_state_dir(), 'codex-agent-tracker']);
    const [ok, bytes] = GLib.file_get_contents(GLib.build_filenamev([directory, filename]));
    const data = ok ? JSON.parse(new TextDecoder().decode(bytes)) : null;
    if (Array.isArray(data?.windows)) {
      rows = data.windows;
    }
  } catch {
    // Missing or malformed tracker state leaves title-based sorting available.
  }
  print(rows);
  return rows;
}

/**
 * Accept numbered ACC notes, including the first permanent ID of zero.
 * Parameters: row - decoded permanent ID record.
 * Returns: whether the record identifies a numbered note.
 */
function isAccDisplayRow(row) {
  print(`isAccDisplayRow parameters row=${row}`);
  const result = typeof row?.note_id === 'string' && row.note_id.length > 0 &&
    Number.isSafeInteger(row.display_id) && row.display_id >= 0;
  print(result);
  return result;
}

/**
 * Check the current outline against the numbered notes for this request.
 * Parameters: row - decoded outline; desktop - target workspace index; byNote - permanent IDs.
 * Returns: whether this outline maps a live workspace XID to a known note.
 */
function isAccOutlineRow(row, desktop, byNote) {
  print(`isAccOutlineRow parameters row=${row} desktop=${desktop} byNote=${byNote}`);
  const result = row?.desktop === desktop && byNote.has(row?.note_id) && isValidWindowId(row.x11_id);
  print(result);
  return result;
}

/**
 * Match permanent corner IDs to X11 windows through ACC's shared note identity.
 * Parameters: desktop - target workspace index.
 * Returns: map from XIDs to permanent IDs for one shortcut invocation.
 */
function readAccDisplayIds(desktop) {
  print(`readAccDisplayIds parameters desktop=${desktop}`);
  const byNote = new Map();
  for (const row of readAccWindows('cli_window_ids.json')) {
    // Only the outline index is republished when a window changes workspace.
    if (isAccDisplayRow(row)) {
      byNote.set(row.note_id, row.display_id);
    }
  }
  const result = new Map();
  if (byNote.size) {
    for (const row of readAccWindows('outline_window_index.json')) {
      if (isAccOutlineRow(row, desktop, byNote)) {
        result.set(row.x11_id, byNote.get(row.note_id));
      }
    }
  }
  print(result);
  return result;
}

/**
 * Identify agent terminals even before their ACC outline has been published.
 * Parameters: win - candidate window.
 * Returns: whether the window has an ACC Kitty class.
 */
export function isAccTerminal(win) {
  print(`isAccTerminal parameters win=${win}`);
  const result = Boolean(win.get_wm_class?.()?.startsWith('kitty-acc-agent-'));
  print(result);
  return result;
}

/**
 * Sort in place using permanent ACC IDs, then title numbers where no overlay matches.
 * Parameters: windows - eligible windows; workspace - their GNOME workspace.
 * Keep the newest agent last in mixed Kitty groups. Stable sequence breaks ties.
 * Returns: undefined after sorting.
 */
export function sortWindowsById(windows, workspace) {
  print(`sortWindowsById parameters windows=${windows} workspace=${workspace}`);
  const displayIds = readAccDisplayIds(workspace.index?.());
  const ids = new Map(windows.map(win => [
    win, displayIds.get(getWindowXid(win)) ?? getWindowTitleId(win) ?? Infinity,
  ]));
  windows.sort((left, right) => ids.get(left) - ids.get(right) ||
    left.get_stable_sequence() - right.get_stable_sequence());
  // An unnumbered shell must not displace the newest session from the last cell.
  const newest = windows.findLastIndex(isAccTerminal);
  if (newest >= 0 && newest < windows.length - 1 &&
      windows.every(win => getTileGroupKey(getWindowApplicationId(win)) === 'kitty')) {
    windows.push(windows.splice(newest, 1)[0]);
  }
  print(undefined);
}

/**
 * Accept an anchor with a monitor and, when requested, an application identity.
 * Parameters: win - possible anchor; applicationId - required identity, or undefined for all apps.
 * Returns: whether this window can identify the requested tiling scope.
 */
export function isTileAnchor(win, applicationId = undefined) {
  print(`isTileAnchor parameters win=${win} applicationId=${applicationId}`);
  const result = Boolean(win) && !isHiddenAccWindow(win) && typeof win.get_monitor === 'function'
    && (applicationId === undefined || Boolean(applicationId));
  print(result);
  return result;
}

/**
 * Accept an available workspace and application identity for background grouping.
 * Parameters: workspace - resolved workspace or null; applicationId - resolved identity or null.
 * Returns: whether the application group can be placed on that workspace.
 */
export function isApplicationWorkspace(workspace, applicationId) {
  print(`isApplicationWorkspace parameters workspace=${workspace} applicationId=${applicationId}`);
  const result = Boolean(workspace) && Boolean(applicationId);
  print(result);
  return result;
}

/**
 * Convert public X11 window identifiers without applying numeric acceptance rules.
 * Parameters: windowIds - D-Bus string-array identifiers.
 * Returns: original identifiers paired with converted numbers or NaN for malformed syntax.
 */
export function parseWindowIds(windowIds) {
  print(`parseWindowIds parameters windowIds=${windowIds}`);
  const result = windowIds.map(raw => ({
    raw, id: /^(?:0x[0-9a-f]+|[0-9]+)$/i.test(raw) ? Number(raw) : NaN,
  }));
  print(result);
  return result;
}

/**
 * Accept positive, safely represented numeric X11 window identifiers.
 * Parameters: id - converted window identifier.
 * Returns: whether the identifier can select a window.
 */
export function isValidWindowId(id) {
  print(`isValidWindowId parameters id=${id}`);
  const result = Number.isSafeInteger(id) && isPositive(id);
  print(result);
  return result;
}

/**
 * Read maximization directions through the current or legacy Mutter API.
 * Parameters: win - GNOME window or compatible test double.
 * Returns: maximization flags, or zero when no reader is available.
 */
export function getWindowMaximizeFlags(win) {
  print(`getWindowMaximizeFlags parameters win=${win}`);
  const read = win.get_maximize_flags ?? win.get_maximized;
  const result = typeof read === 'function' ? read.call(win) : 0;
  print(result);
  return result;
}

/**
 * Apply or clear maximization directions across Mutter API versions.
 * Parameters: win - GNOME window; flags - captured directions; enabled - apply rather than clear.
 * Returns: undefined after updating maximization.
 */
export function setWindowMaximizeFlags(win, flags, enabled) {
  print(`setWindowMaximizeFlags parameters win=${win} flags=${flags} enabled=${enabled}`);
  const change = enabled
    ? (win.set_maximize_flags ?? win.maximize)
    : (win.set_unmaximize_flags ?? win.unmaximize);
  change.call(win, flags);
  print(undefined);
}

/**
 * Resolve the currently focused window when it is eligible for tiling.
 *
 * Windows that skip the taskbar (panels, docks, notifications) are ignored.
 *
 * Parameters: none.
 * Returns: the focused taskbar window or null.
 */
export function getFocusWindow() {
  print('getFocusWindow parameters=none');
  const win = global.display.focus_window;
  const skipTaskbar = typeof win?.is_skip_taskbar === 'function'
    ? win.is_skip_taskbar()
    : win?.skip_taskbar;

  const result = win && !skipTaskbar ? win : null;
  print(result);
  return result;
}

/**
 * Read fullscreen state on both method and property based Mutter APIs.
 * Parameters: win - candidate window.
 * Returns: whether the window is currently fullscreen.
 */
function isWindowFullscreen(win) {
  print(`isWindowFullscreen parameters win=${win}`);
  const result = typeof win.is_fullscreen === 'function' ? win.is_fullscreen() : Boolean(win.fullscreen);
  print(result);
  return result;
}

/**
 * Determine whether a window can be moved and resized by the tiler.
 *
 * Parameters: win - candidate window; allowFullscreen - defer capability checks until fullscreen exits.
 * Returns: whether the window can be placed or reversibly restored for a capability check.
 */
function canTileWindow(win, allowFullscreen = false) {
  print(`canTileWindow parameters win=${win} allowFullscreen=${allowFullscreen}`);
  if (!win || typeof win.move_resize_frame !== 'function') {
    print(false);
    return false;
  }
  if (allowFullscreen && isWindowFullscreen(win)) {
    const reversible = typeof win.unmake_fullscreen === 'function' && typeof win.make_fullscreen === 'function';
    print(reversible);
    return reversible;
  }
  if (typeof win.allows_resize === 'function' && !win.allows_resize()) {
    // Mutter's allows_resize() is false while fully maximized. The resizeable
    // property describes the underlying capability independently of that state;
    // prepareWindow() will restore accepted windows before moving them.
    const maximized = getWindowMaximizeFlags(win);
    if (!maximized || !win.resizeable || typeof win.unmaximize !== 'function') {
      print(false);
      return false;
    }
  }
  if (typeof win.allows_move === 'function' && !win.allows_move()) {
    print(false);
    return false;
  }
  print(true);
  return true;
}

/**
 * Derive a stable application identity for a window.
 *
 * Identity sources are tried in order of specificity; the first non-empty value
 * is returned, prefixed by its source so callers can compare like-for-like.
 * Falls back to the Shell window tracker's resolved app id.
 *
 * The raw identity keeps distinct WM_CLASS values (for example plain `kitty`
 * versus per-provider `kitty-agent-*` model icons). Same-application tiling
 * groups related terminals via {@link getTileGroupKey} instead of collapsing
 * those classes here, so dock/task-switcher icons stay distinct.
 *
 * Parameters: win - window to identify.
 * Returns: a lowercased `source:value` identifier, or null when no
 *   identity could be determined.
 */
export function getWindowApplicationId(win) {
  print(`getWindowApplicationId parameters win=${win}`);
  const identityMethods = [
    ['gtk-application-id', 'get_gtk_application_id'],
    ['sandboxed-app-id', 'get_sandboxed_app_id'],
    ['wm-class', 'get_wm_class'],
    ['wm-class-instance', 'get_wm_class_instance'],
  ];
  for (const [prefix, method] of identityMethods) {
    const value = typeof win[method] === 'function' ? win[method]() : null;
    if (typeof value === 'string' && value.trim()) {
      const result = `${prefix}:${value.trim().toLowerCase()}`;
      print(result);
      return result;
    }
  }

  const app = Shell.WindowTracker.get_default().get_window_app(win);
  const appId = app ? app.get_id() : null;
  const result = typeof appId === 'string' && appId.trim()
    ? `app:${appId.trim().toLowerCase()}`
    : null;
  print(result);
  return result;
}

/**
 * Normalize an application identity for same-app tiling group membership.
 *
 * Strips the identity source prefix (`wm-class:…`) and maps the kitty terminal
 * family onto a single group key so plain `kitty` and provider-icon classes
 * such as `kitty-agent-cca` / `kitty-agent-ga` tile together under Super+T.
 * Other applications keep their exact lowercased name so unrelated apps never
 * share a tile set.
 *
 * The family rule is prefix-based (`kitty` or `kitty-…`) rather than an
 * enumeration of launcher keys, so new agent brands co-tile without extension
 * changes. Icons remain distinct because real WM_CLASS values are unchanged.
 *
 * Parameters: applicationId - identifier from
 *   {@link getWindowApplicationId}, or a bare application name.
 * Returns: group key used for tile-candidate and preferred-width
 *   matching, or null when the input is not a usable string.
 */
export function getTileGroupKey(applicationId) {
  print(`getTileGroupKey parameters applicationId=${applicationId}`);
  if (typeof applicationId !== 'string' || !applicationId.trim()) {
    print(null);
    return null;
  }
  const name = applicationId.includes(':')
    ? applicationId.slice(applicationId.indexOf(':') + 1).trim()
    : applicationId.trim();
  if (!name) {
    print(null);
    return null;
  }
  // Kitty terminals (plain + per-provider model icons launched as kitty-agent-*).
  if (name === 'kitty' || name.startsWith('kitty-')) {
    print('kitty');
    return 'kitty';
  }
  print(name);
  return name;
}

/**
 * Identify whether a window belongs to the CLI console Kitty terminal family.
 * Parameters: win - candidate window.
 * Returns: whether the window is a plain kitty or kitty-* console instance.
 */
export function isKittyWindow(win) {
  print(`isKittyWindow parameters win=${win}`);
  const result = Boolean(win) && getTileGroupKey(getWindowApplicationId(win)) === 'kitty';
  print(result);
  return result;
}

/**
 * Decide whether a window belongs in the tiling set.
 *
 * A candidate must be movable and resizable or able to exit fullscreen
 * for a capability check. It must be a normal taskbar window on the
 * selected monitor and workspace. When
 * an application identity is supplied, the candidate must also share its tile
 * group (exact identity for most apps; the kitty terminal family for plain
 * kitty and `kitty-agent-*` provider icons). Omitting the identity selects all
 * eligible applications on that monitor.
 *
 * Parameters: win - candidate window; workspace - target workspace; monitorIndex - target monitor;
 *   applicationId - selected tile group identity, or null for all applications;
 *   includeMinimized - allow windows that are currently minimized.
 * Returns: whether the window is eligible for tiling.
 */
export function isTileCandidate(win, workspace, monitorIndex, applicationId = null, includeMinimized = false) {
  print(`isTileCandidate parameters win=${win} workspace=${workspace} monitorIndex=${monitorIndex} applicationId=${applicationId} includeMinimized=${includeMinimized}`);
  if (isHiddenAccWindow(win) || (!includeMinimized && win?.minimized) || !canTileWindow(win, true)) {
    print(false);
    return false;
  }
  if (applicationId != null) {
    const focusedGroup = getTileGroupKey(applicationId);
    const windowGroup = getTileGroupKey(getWindowApplicationId(win));
    if (!focusedGroup || windowGroup !== focusedGroup) {
      print(false);
      return false;
    }
  }
  if (typeof win.get_monitor !== 'function' || win.get_monitor() !== monitorIndex) {
    print(false);
    return false;
  }
  if (typeof win.located_on_workspace === 'function' && !win.located_on_workspace(workspace)) {
    print(false);
    return false;
  }

  const skipTaskbar = typeof win.is_skip_taskbar === 'function'
    ? win.is_skip_taskbar()
    : win.skip_taskbar;
  if (skipTaskbar) {
    print(false);
    return false;
  }

  const result = typeof win.get_window_type !== 'function'
    || win.get_window_type() === Meta.WindowType.NORMAL;
  print(result);
  return result;
}

/**
 * Clear window states that would prevent precise tiling.
 *
 * Unmaximizes, unfullscreens, and unminimizes using the available Mutter API
 * so a subsequent move_resize_frame takes effect.
 *
 * Parameters: win - eligible window whose blocking states must be cleared.
 * Returns: undefined after restoring its movable, resizable state.
 */
export function prepareWindow(win) {
  print(`prepareWindow parameters win=${win}`);
  const maximized = getWindowMaximizeFlags(win);
  if (maximized) {
    setWindowMaximizeFlags(win, maximized, false);
  }
  if (typeof win.unmake_fullscreen === 'function') {
    win.unmake_fullscreen();
  }
  if (typeof win.unminimize === 'function') {
    win.unminimize();
  }
  print(undefined);
}

/**
 * Resize a window to its cell and explicitly finish moving its frame origin.
 *
 * X11 clients can accept a constrained size while retaining their old origin
 * after a combined request. Reassert the frame position after resizing.
 * Parameters: win - eligible window; tile - requested x, y, width and height.
 * Returns: the accepted frame rectangle, or null when it cannot be read.
 */
export function placeWindowInTile(win, tile) {
  print(`placeWindowInTile parameters win=${win} tile=${tile}`);
  prepareWindow(win);
  win.move_resize_frame(true, tile.x, tile.y, tile.width, tile.height);
  if (typeof win.move_frame === 'function') {
    win.move_frame(true, tile.x, tile.y);
  }
  const result = typeof win.get_frame_rect === 'function' ? win.get_frame_rect() : null;
  print(result);
  return result;
}

/**
 * Capture the geometry and states a tiling attempt may change.
 * Parameters: win - eligible window to snapshot before any placement.
 * Returns: the original frame, maximization flags, fullscreen and minimized states.
 */
export function captureWindowState(win) {
  print(`captureWindowState parameters win=${win}`);
  const result = {
    frame: typeof win.get_frame_rect === 'function' ? win.get_frame_rect() : null,
    maximized: getWindowMaximizeFlags(win),
    fullscreen: isWindowFullscreen(win),
    minimized: Boolean(win.minimized),
  };
  print(result);
  return result;
}

/**
 * Snapshot matching windows and resolve the capabilities masked by fullscreen.
 * Parameters: candidates - ordered windows on the selected workspace and monitor;
 *   background - keep the usual move and resize requirements for unattended requests.
 * Returns: eligible windows paired by index with their pre-tiling states.
 */
export function captureTileStates(candidates, background) {
  print(`captureTileStates parameters candidates=${candidates} background=${background}`);
  const windows = [];
  const states = [];
  for (const win of candidates) {
    const state = captureWindowState(win);
    if (state.fullscreen) {
      // Mutter masks even the resizeable property until fullscreen ends.
      if (!background) {
        win.unmake_fullscreen();
      }
      if (!canTileWindow(win)) {
        if (!background) {
          win.make_fullscreen();
        }
        continue;
      }
    }
    windows.push(win);
    states.push(state);
  }
  const result = { windows, states };
  print(result);
  return result;
}

/**
 * Restore a window after client limits reject every candidate grid.
 * Parameters: win - eligible window; state - snapshot taken before the attempt.
 * Returns: undefined after restoring its frame and previous window states.
 */
export function restoreWindowState(win, state) {
  print(`restoreWindowState parameters win=${win} state=${state}`);
  if (state.frame) {
    placeWindowInTile(win, state.frame);
  }
  if (state.maximized && typeof win.maximize === 'function') {
    setWindowMaximizeFlags(win, state.maximized, true);
  }
  if (state.fullscreen && typeof win.make_fullscreen === 'function') {
    win.make_fullscreen();
  }
  if (state.minimized && typeof win.minimize === 'function') {
    win.minimize();
  }
  print(undefined);
}

/**
 * Raise a window and mark it as the most recently used on its workspace.
 *
 * Prefers the workspace-scoped API and falls back to the global variant when
 * the former is unavailable.
 *
 * Parameters: win - window to raise; workspace - context for the raise.
 * Returns: undefined after the raise attempt.
 */
export function raiseWindow(win, workspace) {
  print(`raiseWindow parameters win=${win} workspace=${workspace}`);
  if (typeof win.raise_and_make_recent_on_workspace === 'function') {
    win.raise_and_make_recent_on_workspace(workspace);
  } else if (typeof win.raise_and_make_recent === 'function') {
    win.raise_and_make_recent();
  }
  print(undefined);
}
