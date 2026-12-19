"""End-to-end hotkey regression for maximized windows (split from test_install.py)."""

import pytest

from js_runtime import run_extension


def _maximized_window_factory():
    """Build the JS harness preamble defining the work area and the makeWindow fake.

    Parameters: none.
    Returns: JavaScript source defining Meta/Shell/Main/Gio, the work area, workspace and makeWindow.
    """
    print("parameters=none")
    factory = """
const Meta = { WindowType: { NORMAL: 1 }, KeyBindingFlags: { NONE: 0 } };
const Shell = { ActionMode: { NORMAL: 1 }, WindowTracker: { get_default: () => ({ get_window_app: () => null }) } };
const handlers = new Map();
const Main = { wm: {
  addKeybinding: (key, settings, flags, modes, handler) => handlers.set(key, handler),
  removeKeybinding: key => handlers.delete(key),
} };
const Gio = {
  DBusExportedObject: { wrapJSObject: () => ({ export: () => {}, unexport: () => {} }) },
  DBus: { session: {} }, BusNameOwnerFlags: { NONE: 0 },
  bus_own_name_on_connection: () => 1, bus_unown_name: () => {},
};
Extension.prototype.getSettings = () => null;
const workArea = { x: 0, y: 24, width: 2000, height: 1000 };
const calls = [];
const workspace = {
  get_work_area_for_monitor: () => workArea,
  list_windows: () => windows,
};
function makeWindow(id, maximized, options = {}) {
  return {
    maximized,
    resizeable: true,
    frame: maximized ? { ...workArea } : { x: 20, y: 50, width: 600, height: 500 },
    get_maximized() { return this.maximized; },
    allows_resize() { return this.resizeable && this.maximized !== 3; },
    allows_move: () => true,
    unmaximize(flags) {
      calls.push(['unmaximize', id, flags]);
      this.maximized &= ~flags;
    },
    unmake_fullscreen() {},
    unminimize() {},
    move_resize_frame(_userOp, x, y, width, height) {
      if (this.maximized) throw new Error('must unmaximize before placement');
      calls.push(['tile', id]);
      this.frame = { x, y, width, height };
    },
    get_frame_rect() { return this.frame; },
    get_wm_class: () => 'kitty',
    get_monitor: () => 0,
    located_on_workspace: candidate => candidate === workspace,
    is_skip_taskbar: () => false,
    get_window_type: () => Meta.WindowType.NORMAL,
    get_stable_sequence: () => id,
    raise_and_make_recent_on_workspace() { calls.push(['raise', id]); },
    ...options,
  };
}
"""
    print(factory)
    return factory


def _maximized_hotkey_invocation(anchor_maximized, peer_maximized, mask):
    """Build the JS harness invocation for one maximized-window hotkey run.

    Parameters: anchor_maximized - focused window maximize flags; peer_maximized - matching peer flags;
    mask - modifier mask of the matched accelerator (64 plain sort, 72 Alt legacy).
    Returns: the JavaScript stub plus invocation source passed to run_extension.
    """
    print(f"anchor_maximized={anchor_maximized}, peer_maximized={peer_maximized}, mask={mask}")
    invocation = _maximized_window_factory() + """
const anchor = makeWindow(2, ANCHOR_MAXIMIZED);
const peer = makeWindow(1, PEER_MAXIMIZED);
const excluded = [
  makeWindow(3, 3, { get_wm_class: () => 'firefox' }),
  makeWindow(4, 3, { get_monitor: () => 1 }),
  makeWindow(5, 3, { located_on_workspace: () => false }),
  makeWindow(6, 3, { is_skip_taskbar: () => true }),
  makeWindow(7, 3, { get_window_type: () => 2 }),
  makeWindow(8, 3, { resizeable: false }),
  makeWindow(9, 3, { allows_move: () => false }),
];
const windows = [peer, anchor, ...excluded];
global.display = { focus_window: anchor };
global.workspace_manager = { get_active_workspace: () => workspace };
const extension = new AutomaticWindowTilingExtension();
extension.enable();
handlers.get("tile-focused-application-windows")(global.display, null, { get_mask: () => MASK });
const first = [anchor.frame, peer.frame];
const firstCalls = calls.slice();
calls.length = 0;
handlers.get("tile-focused-application-windows")(global.display, null, { get_mask: () => MASK });
extension.disable();
console.log(JSON.stringify({
  first,
  firstCalls,
  second: [anchor.frame, peer.frame],
  secondCalls: calls,
  states: [anchor.maximized, peer.maximized],
  excludedStates: excluded.map(win => win.maximized),
}));
""".replace("ANCHOR_MAXIMIZED", str(anchor_maximized)).replace("PEER_MAXIMIZED", str(peer_maximized)).replace("MASK", str(mask))
    print(invocation)
    return invocation


def _assert_maximized_hotkey_result(result, legacy, anchor_maximized, peer_maximized):
    """Assert every placement, call-order, state and exclusion check of one hotkey run.

    Parameters: result - decoded JSON result of the hotkey invocation; legacy - whether the focused
    window is anchored first (Alt combos) instead of sorting by window ID; anchor_maximized - focused
    window maximize flags; peer_maximized - matching peer maximize flags.
    Returns: None after every assertion passes.
    """
    print(f"result={result}, legacy={legacy}, anchor_maximized={anchor_maximized}, peer_maximized={peer_maximized}")
    left = {"x": 6, "y": 30, "width": 991, "height": 988}
    right = {"x": 1003, "y": 30, "width": 991, "height": 988}
    if legacy:
        # Alt combos anchor the focused window (ID 2) in the first cell, then rotate.
        assert result["first"] == [left, right]
        placement = [(2, anchor_maximized), (1, peer_maximized)]
    else:
        # Plain combos always sort by window ID: peer (ID 1) takes the first cell.
        assert result["first"] == [right, left]
        placement = [(1, peer_maximized), (2, anchor_maximized)]
    expected_calls = []
    for window_id, flags in placement:
        if flags:
            expected_calls.append(["unmaximize", window_id, flags])
        expected_calls.append(["tile", window_id])
    assert result["firstCalls"] == expected_calls + [["raise", 2]]
    assert result["second"] == [right, left]
    assert result["secondCalls"] == [["tile", 1], ["tile", 2], ["raise", 2]]
    assert result["states"] == [0, 0]
    assert result["excludedStates"] == [3] * 7
    print(None)


@pytest.mark.parametrize("anchor_maximized,peer_maximized", [(3, 0), (0, 3), (3, 3), (1, 2), (0, 0)])
@pytest.mark.parametrize("mask,legacy", [(64, False), (72, True)])
def test_super_t_tiles_maximized_windows_and_preserves_selection_and_cycling(
    anchor_maximized, peer_maximized, mask, legacy,
):
    """Invoke the hotkey handler with realistic state-dependent resize checks.

    Parameters: anchor_maximized - focused window maximize flags; peer_maximized - matching peer flags;
    mask - modifier mask of the matched accelerator (64 plain sort, 72 Alt legacy); legacy - whether
    the focused window is anchored first and the second press rotates.
    Returns: None.
    """
    print(f"anchor_maximized={anchor_maximized}, peer_maximized={peer_maximized}, mask={mask}, legacy={legacy}")
    result = run_extension(
        "const Extension = class {};",
        _maximized_hotkey_invocation(anchor_maximized, peer_maximized, mask),
    )
    _assert_maximized_hotkey_result(result, legacy, anchor_maximized, peer_maximized)
    print(None)
