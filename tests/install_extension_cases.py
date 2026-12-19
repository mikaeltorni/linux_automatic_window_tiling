"""Extension source-structure and background D-Bus tiling checks (split from test_install.py)."""

from js_runtime import run_extension

from install_harness import ROOT, WINDOW_MODULE

def test_extension_filters_by_application_workspace_and_monitor():
    """Keep lifecycle, preferences, geometry and platform operations in their owners.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    lifecycle = (ROOT / "extension.js").read_text()
    tiling = (ROOT / "tiling.js").read_text()
    preferences = (ROOT / "preferences.js").read_text()
    layout = (ROOT / "layout.js").read_text()
    windows = WINDOW_MODULE.read_text()
    assert "new WindowTiler(this._settings)" in lifecycle
    assert "this._tiler.tileAllWindows(includesMinimizedWindows(binding), !usesLegacyOrder(binding))" in lifecycle
    assert "this._tiler.tileFocusedApplicationWindows(includesMinimizedWindows(binding), !usesLegacyOrder(binding))" in lifecycle
    assert "tile-all-windows" in lifecycle
    assert "Main.wm.removeKeybinding(ALL_TILE_KEY)" in lifecycle
    for call in ("getWindowApplicationId", "getTileGroupKey", "placeWindowInTile(win, tile)",
                 "global.workspace_manager.get_active_workspace()", "workspace.get_work_area_for_monitor(monitorIndex)"):
        assert call in tiling, call
    assert "win.get_monitor() !== monitorIndex" in windows
    assert "win.move_resize_frame(true, tile.x, tile.y, tile.width, tile.height)" in windows
    assert "readTilingPreferences(this._settings)" in tiling
    assert "'kitty:1300'" in preferences
    assert "if (windowCount === 2)" in layout
    assert "const result = { rows: 1, columns: 2 };" in layout
    assert "name.startsWith('kitty-')" in windows
    assert "return 'kitty'" in windows
    print(None)


def test_background_group_tiling_uses_anchor_workspace_without_focus_change():
    """Keep background window routing and focus rules separate from lifecycle registration.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    lifecycle = (ROOT / "extension.js").read_text()
    source = (ROOT / "tiling.js").read_text()
    assert 'name="TileWindowGroup"' in lifecycle
    assert 'name="TileWindowGroups"' in lifecycle
    for call in ("workspace.index()", "anchor.get_monitor()", "anchors.set(key, [anchor, applicationId])",
                 "anchorWindow.get_workspace()", "background || sortByWindowId ? null : detectTiledOrder", "if (!background && anchor)"):
        assert call in source, call
    assert "this._dbusObject.unexport()" in lifecycle
    print(None)


def test_background_batch_groups_actual_workspaces_and_monitors_once():
    """Group parsed background identifiers once for every actual workspace and monitor.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    result = run_extension("const Extension = class {};", """
const windows = [
  [10, 0, 0], [11, 0, 0], [12, 0, 1], [13, 1, 0], [14, 0, 0], [15, 1, 1],
].map(([id, workspace, monitor]) => ({
  get_description: () => `0x${id.toString(16)}`,
  get_wm_class: () => 'kitty',
  get_wm_class_instance: () => id >= 13 ? 'acc-hidden-startup:session-a' : 'kitty',
  _accTaskbarHidden: id === 13 ? false : id === 14 ? true : undefined,
  get_workspace: () => ({ index: () => workspace }),
  get_monitor: () => monitor,
}));
global.get_window_actors = () => windows.map(win => ({ get_meta_window: () => win }));
const tiled = [];
const tiler = new WindowTiler(null);
tiler.tileWindowsOnMonitor = (_mode, anchor) => tiled.push(Number(anchor.get_description()));
tiler.tileWindowGroups(['10', '0xb', '12', '13', '14', '15']);
console.log(JSON.stringify(tiled));
""")
    assert result == [11, 12, 13]
    print(None)


def test_extension_cycles_order_when_windows_are_already_tiled():
    """Keep the tiling operation responsible for matching and rotating existing cells.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    source = (ROOT / "tiling.js").read_text()
    for call in ("detectTiledOrder", "cycleTiledOrder", "const ordered = tiledOrder", "const win = ordered[index];"):
        assert call in source, call
    print(None)
