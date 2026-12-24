/** Place selected windows while preserving focus, cycling and rollback behavior. */

import GLib from 'gi://GLib';
import { canTileWorkArea, calculateTileRect, chooseGrid, constrainGridToWindowSize, cycleTiledOrder, detectTiledOrder, minimumSizeAfterPlacement } from './layout.js';
import { getApplicationPreferredWidth, readTilingPreferences } from './preferences.js';
import { captureTileStates, getFocusWindow, getTileGroupKey, getWindowApplicationId, getWindowXid, isAccTerminal, isApplicationWorkspace, isKittyWindow, isTileAnchor, isTileCandidate, isValidWindowId, parseWindowIds, placeWindowInTile, raiseWindow, restoreWindowState, sortWindowsById } from './windows.js';

export const LOG_PREFIX = 'automatic-window-tiling';

const CLOSE_RETILE_POLL_INTERVAL_MS = 50;
const CLOSE_RETILE_MAX_ATTEMPTS = 60;

/**
 * Resolve the workspace, monitor and work area for one tiling request.
 * Parameters: anchorWindow - focused or background window; anchor - validated tile anchor or null;
 * background - preserve focus and use the anchor's own workspace; explicitScope - captured
 * workspace and monitor for a window that may already be closing, or null for anchor resolution.
 * Returns: { workspace, monitorIndex, workArea } for the request.
 */
function resolveTileWorkArea(anchorWindow, anchor, background, explicitScope = null) {
  console.log('resolveTileWorkArea parameters', { anchorWindow, anchor, background, explicitScope });
  const workspace = explicitScope
    ? explicitScope.workspace
    : background
      ? anchorWindow.get_workspace()
      : global.workspace_manager.get_active_workspace();
  const monitorIndex = explicitScope
    ? explicitScope.monitorIndex
    : anchor?.get_monitor() ?? global.display.get_current_monitor();
  const workArea = workspace.get_work_area_for_monitor(monitorIndex);
  const result = { workspace, monitorIndex, workArea };
  console.log(result);
  return result;
}

/**
 * Select tileable windows on the request's workspace and monitor and order them.
 * Parameters: workspace - target workspace; monitorIndex - target monitor; applicationId - selected
 * identity or null for all applications; includeMinimized - restore minimized windows; anchor - focused
 * window or null; sortByWindowId - place strictly in window-ID order instead of focus-first cycling.
 * Returns: the ordered array of tile-candidate windows.
 */
function selectAndOrderTileWindows(workspace, monitorIndex, applicationId, includeMinimized, anchor, sortByWindowId) {
  console.log('selectAndOrderTileWindows parameters', { workspace, monitorIndex, applicationId, includeMinimized, anchor, sortByWindowId });
  const windows = workspace.list_windows()
    .filter(win => isTileCandidate(win, workspace, monitorIndex, applicationId, includeMinimized));
  if (sortByWindowId) {
    sortWindowsById(windows, workspace);
  } else {
    windows.sort((left, right) => left.get_stable_sequence() - right.get_stable_sequence());
    const focusedIndex = windows.indexOf(anchor);
    if (focusedIndex > 0) {
      windows.splice(focusedIndex, 1);
      windows.unshift(anchor);
    }
  }
  console.log(windows);
  return windows;
}

/**
 * Place one grid attempt, detecting and cycling an already tiled layout when interactive.
 * Parameters: grid - current { rows, columns }; windows - ordered candidates; frames - their captured
 * frames; workArea - usable rectangle; background - suppress cycling; sortByWindowId - suppress cycling;
 * gridGap - gap applied to partial last rows for ACC terminals; hasAccTerminals - any ACC window present;
 * kittyTileGap - per-kitty gap; minimumSize - accumulated client minimum sizes so far.
 * Returns: { minimumSize, nextGrid } after placing every window and re-constraining the grid.
 */
function attemptGridPlacement({ grid, windows, frames, workArea, background, sortByWindowId, gridGap, hasAccTerminals, kittyTileGap, minimumSize }) {
  console.log('attemptGridPlacement parameters', { grid, windows, frames, workArea, background, sortByWindowId, gridGap, hasAccTerminals, kittyTileGap, minimumSize });
  const { rows, columns } = grid;
  // Keep the newest session in the lower-right corner of a partial last row.
  // Alt cycling must recognize the same occupied cells as placement.
  const lastRow = (rows - 1) * columns;
  const gap = hasAccTerminals && rows > 1 ? rows * columns - windows.length : 0;
  const cellIndex = index => index < lastRow ? index : index + gap;
  const tiledOrder = background || sortByWindowId ? null : detectTiledOrder(frames, rows, columns, workArea, cellIndex, gridGap);
  const ordered = tiledOrder
    ? cycleTiledOrder(tiledOrder).map(windowIndex => windows[windowIndex])
    : windows;
  console.log(LOG_PREFIX + ':', `grid=${rows}x${columns} mode=${tiledOrder ? 'cycle' : 'tile'} kittyTileGap=${kittyTileGap}`);

  for (let index = 0; index < ordered.length; index++) {
    const win = ordered[index];
    const tileGap = isKittyWindow(win) ? kittyTileGap : 0;
    const tile = calculateTileRect(cellIndex(index), rows, columns, workArea, tileGap);
    const frame = placeWindowInTile(win, tile);
    minimumSize = minimumSizeAfterPlacement(frame, tile, minimumSize);
    console.log(LOG_PREFIX + ':', `requested ${tile.x},${tile.y} ${tile.width}x${tile.height} -> actual ${frame ? `${frame.x},${frame.y} ${frame.width}x${frame.height}` : 'unknown'}`);
  }

  const nextGrid = constrainGridToWindowSize(windows.length, workArea, grid, minimumSize, gridGap);
  const result = { minimumSize, nextGrid };
  console.log(result);
  return result;
}

/** Maintain one extension instance's settings and window-placement operations. */
export class WindowTiler {
  /**
   * Retain the live settings object used by every public operation.
   * Parameters: this - controller instance; settings - extension settings object.
   * Returns: undefined after initializing the instance's settings.
   */
  constructor(settings) {
    print(`WindowTiler constructor parameters this=${this} settings=${settings}`);
    this._settings = settings;
    this._pendingCloseRetiles = new Set();
    print(undefined);
  }

  /**
   * Cancel every pending close-retile wait source owned by this tiler.
   * Parameters: this - controller instance.
   * Returns: undefined after releasing registered timers.
   */
  dispose() {
    print(`dispose parameters this=${this}`);
    for (const timerId of this._pendingCloseRetiles) {
      GLib.source_remove(timerId);
    }
    this._pendingCloseRetiles.clear();
    print(undefined);
  }

  /**
   * Place the selected application or all windows, cycling a feasible layout and restoring a rejected one.
   * Parameters: this - controller instance; mode - log label; anchorWindow - focused or background window, or null for all apps without focus;
   *   applicationId - selected identity or null; background - preserve focus and suppress cycling;
   *   includeMinimized - opt in to restoring and tiling minimized windows;
   *   sortByWindowId - always place windows in window-ID order, top-left to
   *   top-right, skipping the focus-first reorder and the repeat-press rotation;
   *   use the permanent ACC ID, then a title number, then stable sequence.
   *   Background requests default to the same order as plain Super+T.
   *   explicitScope - captured { workspace, monitorIndex } when the anchor window is closing or gone.
   * Returns: undefined after placement, rejection or an ignored request.
   */
  tileWindowsOnMonitor(mode, anchorWindow, applicationId = null, background = false, includeMinimized = background, sortByWindowId = background, explicitScope = null) {
    print(`tileWindowsOnMonitor parameters this=${this} mode=${mode} anchorWindow=${anchorWindow} applicationId=${applicationId} background=${background} includeMinimized=${includeMinimized} sortByWindowId=${sortByWindowId} explicitScope=${explicitScope}`);
    const anchor = isTileAnchor(anchorWindow) ? anchorWindow : null;
    if (!explicitScope && !anchor && (background || applicationId !== null)) {
      console.log(LOG_PREFIX + ':', `no tileable focused window; ignoring ${mode} tiling request`);
      print(undefined);
      return;
    }

    try {
      const { widthMatchers, portraitMinimumTileHeight, kittyTileGap } = readTilingPreferences(this._settings);
      const { workspace, monitorIndex, workArea } = resolveTileWorkArea(anchorWindow, anchor, background, explicitScope);
      const candidates = selectAndOrderTileWindows(workspace, monitorIndex, applicationId, includeMinimized, anchor, sortByWindowId);
      if (!canTileWorkArea(candidates.length, workArea)) {
        console.log(LOG_PREFIX + ':', `nothing to tile (windows=${candidates.length} workArea=${workArea.width}x${workArea.height})`);
        print(undefined);
        return;
      }

      const { windows, states } = captureTileStates(candidates, background);
      if (!windows.length) {
        print(undefined);
        return;
      }
      const preferredWidth = applicationId
        ? getApplicationPreferredWidth(applicationId, widthMatchers)
        : null;
      const tileGroup = applicationId ? getTileGroupKey(applicationId) : 'all-applications';
      console.log(LOG_PREFIX + ':',
        `mode=${mode} applicationId=${applicationId ?? 'all'} tileGroup=${tileGroup} preferredWidth=${preferredWidth} sortByWindowId=${sortByWindowId} windows=${windows.length} workArea=${workArea.width}x${workArea.height}`,
      );
      let grid = chooseGrid(windows.length, workArea, preferredWidth, portraitMinimumTileHeight);
      const hasAccTerminals = windows.some(isAccTerminal);
      const allKittyWindows = windows.every(isKittyWindow);
      const gridGap = allKittyWindows ? kittyTileGap : 0;
      const frames = states.map(state => state.frame);
      let minimumSize = { width: 0, height: 0 };
      const attemptedGrids = new Set();
      while (!attemptedGrids.has(`${grid.rows}:${grid.columns}`)) {
        attemptedGrids.add(`${grid.rows}:${grid.columns}`);
        const attempt = attemptGridPlacement({ grid, windows, frames, workArea, background, sortByWindowId, gridGap, hasAccTerminals, kittyTileGap, minimumSize });
        minimumSize = attempt.minimumSize;
        if (!attempt.nextGrid) {
          windows.forEach((win, index) => restoreWindowState(win, states[index]));
          console.warn(LOG_PREFIX + ':', 'client minimum sizes prevent all windows fitting in the work area; previous window layout restored');
          print(undefined);
          return;
        }
        grid = attempt.nextGrid;
      }

      if (!background && anchor) {
        raiseWindow(anchor, workspace);
      }
    } catch (error) {
      console.error(LOG_PREFIX + ':', `failed to tile application windows: ${error}`);
    }
    print(undefined);
  }

  /**
   * Place each available workspace/monitor/application group once without changing focus.
   * Parameters: this - controller instance; identifiers - parsed raw/id records from the public batch parser.
   * Returns: undefined after placement, rejection or an ignored request.
   */
  tileParsedWindowGroups(identifiers) {
    print(`tileParsedWindowGroups parameters this=${this} identifiers=${identifiers}`);
    const actors = global.get_window_actors();
    const anchors = new Map();
    for (const { raw: windowId, id: xid } of identifiers) {
      if (!isValidWindowId(xid)) {
        console.warn(LOG_PREFIX + ':', `invalid window id for background tiling: ${windowId}`);
        continue;
      }
      const anchor = actors
        .map(actor => actor.get_meta_window())
        .find(win => getWindowXid(win) === xid);
      const applicationId = anchor ? getWindowApplicationId(anchor) : null;
      const workspace = anchor?.get_workspace();
      if (!isTileAnchor(anchor) || !isApplicationWorkspace(workspace, applicationId)) {
        console.warn(LOG_PREFIX + ':', `window unavailable for background tiling: ${windowId}`);
        continue;
      }
      const key = `${workspace.index()}:${anchor.get_monitor()}:${getTileGroupKey(applicationId)}`;
      anchors.set(key, [anchor, applicationId]);
    }
    for (const [anchor, applicationId] of anchors.values()) {
      this.tileWindowsOnMonitor('background application', anchor, applicationId, true);
    }
    print(undefined);
  }

  /**
   * Dispatch one public X11 identifier through the shared batch entrypoint.
   * Parameters: this - controller instance; windowId - X11 identifier string supplied over D-Bus.
   * Returns: undefined after placement, rejection or an ignored request.
   */
  tileWindowGroup(windowId) {
    print(`tileWindowGroup parameters this=${this} windowId=${windowId}`);
    this.tileWindowGroups([windowId]);
    print(undefined);
  }

  /**
   * Tile eligible windows from every application on the focused or current monitor.
   * Parameters: this - controller instance; includeMinimized - restore and tile minimized windows;
   *   sortByWindowId - place windows strictly in window ID order instead of cycling the current layout.
   * Returns: undefined after placement, rejection or an ignored request.
   */
  tileAllWindows(includeMinimized = false, sortByWindowId = false) {
    print(`tileAllWindows parameters this=${this} includeMinimized=${includeMinimized} sortByWindowId=${sortByWindowId}`);
    this.tileWindowsOnMonitor('all applications', getFocusWindow(), null, false, includeMinimized, sortByWindowId);
    print(undefined);
  }

  /**
   * Tile the focused application group on its current monitor and workspace.
   * Parameters: this - controller instance; includeMinimized - restore and tile minimized windows;
   *   sortByWindowId - place windows strictly in window ID order instead of cycling the current layout.
   * Returns: undefined after placement, rejection or an ignored request.
   */
  tileFocusedApplicationWindows(includeMinimized = false, sortByWindowId = false) {
    print(`tileFocusedApplicationWindows parameters this=${this} includeMinimized=${includeMinimized} sortByWindowId=${sortByWindowId}`);
    const focusedWindow = getFocusWindow();
    const applicationId = focusedWindow ? getWindowApplicationId(focusedWindow) : null;
    if (!isTileAnchor(focusedWindow, applicationId)) {
      console.log(LOG_PREFIX + ':', 'no tileable focused window; ignoring focused application tiling request');
      print(undefined);
      return;
    }
    this.tileWindowsOnMonitor('focused application', focusedWindow, applicationId, false, includeMinimized, sortByWindowId);
    print(undefined);
  }

  /**
   * Tile the closing window's application group after its X11 window disappears.
   * Parameters: this - controller instance; windowId - X11 identifier string of the closing window.
   * Returns: undefined after scheduling the wait or rejecting the request.
   */
  tileWindowGroupAfterClose(windowId) {
    print(`tileWindowGroupAfterClose parameters this=${this} windowId=${windowId}`);
    const [{ raw, id: xid }] = parseWindowIds([windowId]);
    if (!isValidWindowId(xid)) {
      console.warn(LOG_PREFIX + ':', `invalid window id for close retiling: ${raw}`);
      print(undefined);
      return;
    }
    const closingWindow = global.get_window_actors()
      .map(actor => actor.get_meta_window())
      .find(win => getWindowXid(win) === xid);
    const applicationId = closingWindow ? getWindowApplicationId(closingWindow) : null;
    const workspace = closingWindow?.get_workspace();
    if (!isTileAnchor(closingWindow, applicationId) || !isApplicationWorkspace(workspace, applicationId)) {
      console.warn(LOG_PREFIX + ':', `window unavailable for close retiling: ${raw}`);
      print(undefined);
      return;
    }
    const scope = { workspace, monitorIndex: closingWindow.get_monitor() };
    let remaining = CLOSE_RETILE_MAX_ATTEMPTS;
    const timerId = GLib.timeout_add(GLib.PRIORITY_DEFAULT, CLOSE_RETILE_POLL_INTERVAL_MS, () => {
      const windowStillOpen = global.get_window_actors()
        .map(actor => actor.get_meta_window())
        .some(win => getWindowXid(win) === xid);
      if (windowStillOpen) {
        remaining -= 1;
        if (remaining > 0) {
          return true;
        }
        GLib.source_remove(timerId);
        this._pendingCloseRetiles.delete(timerId);
        console.warn(LOG_PREFIX + ':', `closed window did not disappear; skipping close retiling: ${raw}`);
        return false;
      }
      GLib.source_remove(timerId);
      this._pendingCloseRetiles.delete(timerId);
      this.tileWindowsOnMonitor('after close', null, applicationId, true, false, true, scope);
      return false;
    });
    this._pendingCloseRetiles.add(timerId);
    print(undefined);
  }

  /**
   * Parse a public D-Bus batch once before routing converted identifiers.
   * Parameters: this - controller instance; windowIds - public X11 identifier strings.
   * Returns: undefined after dispatching the parsed request.
   */
  tileWindowGroups(windowIds) {
    print(`tileWindowGroups parameters this=${this} windowIds=${windowIds}`);
    const identifiers = parseWindowIds(windowIds);
    this.tileParsedWindowGroups(identifiers);
    print(undefined);
  }
}
