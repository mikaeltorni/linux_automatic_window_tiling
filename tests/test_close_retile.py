"""Public D-Bus tile-after-close checks for the automatic tiling extension."""

from js_runtime import run_extension


def test_close_retile_waits_for_closed_window_and_tiles_same_group_on_workspace_monitor():
    """Capture the closing window target, wait for its XID to leave, then tile peers in background.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _close_retile_stubs()
    invocation = _close_retile_invocation()
    result = run_extension(stubs, invocation)
    _assert_close_retile_result(result)
    print(None)


def test_close_retile_times_out_when_window_does_not_disappear():
    """Do not tile when the closing window remains alive past the retry budget.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _close_retile_stubs()
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
dbus.TileWindowGroupAfterClose('400');
const timer = [...timers.values()][0];
let attempts = 0;
let stillRunning = true;
while (stillRunning && attempts < 500) {
  attempts += 1;
  stillRunning = timer.callback();
}
const frames = windows.map(window => ({ ...window.frame }));
extension.disable();
process.stdout.write(JSON.stringify({ attempts, stillRunning, frames }));
'''
    result = run_extension(stubs, invocation)
    assert 1 < result["attempts"] < 500
    assert result["stillRunning"] is False
    original = {"x": 10, "y": 20, "width": 100, "height": 100}
    assert result["frames"] == [original] * 7
    print(None)


def test_close_retile_disable_cancels_pending_timer():
    """Release a pending close-retile wait source when the extension disables.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _close_retile_stubs()
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
dbus.TileWindowGroupAfterClose('400');
const scheduled = [...timers.keys()];
const frames = windows.map(window => ({ ...window.frame }));
extension.disable();
process.stdout.write(JSON.stringify({ scheduled, removedTimers, frames, exported }));
'''
    result = run_extension(stubs, invocation)
    assert len(result["scheduled"]) == 1
    assert result["removedTimers"] == result["scheduled"]
    original = {"x": 10, "y": 20, "width": 100, "height": 100}
    assert result["frames"] == [original] * 7
    assert result["exported"] is False
    print(None)


def test_close_retile_ignores_invalid_and_unavailable_window_ids():
    """Reject malformed and unknown window identifiers without scheduling work.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _close_retile_stubs()
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
dbus.TileWindowGroupAfterClose('invalid');
dbus.TileWindowGroupAfterClose('0');
dbus.TileWindowGroupAfterClose('999');
const timerCount = timers.size;
const frames = windows.map(window => ({ ...window.frame }));
extension.disable();
process.stdout.write(JSON.stringify({ timerCount, frames }));
'''
    result = run_extension(stubs, invocation)
    assert result["timerCount"] == 0
    original = {"x": 10, "y": 20, "width": 100, "height": 100}
    assert result["frames"] == [original] * 7
    print(None)


def _close_retile_stubs():
    """Build the GNOME-fake stubs with a live closing kitty window and unrelated peers.

    Parameters: none.
    Returns: the stub source exposing windows, timers, removal log and D-Bus callbacks.
    """
    print("parameters=none")
    stubs = r'''
const console = { log: () => {}, warn: () => {}, error: message => { throw new Error(message); } };
const Meta = { WindowType: { NORMAL: 1 }, KeyBindingFlags: { NONE: 0 } };
const Shell = { ActionMode: { NORMAL: 1 } };
const handlers = new Map();
const Main = { wm: {
  addKeybinding: (key, settings, flags, mode, handler) => { handlers.set(key, handler); },
  removeKeybinding: key => handlers.delete(key),
} };
const Extension = class {};
const settings = { get_strv: () => [], get_int: () => 0 };
Extension.prototype.getSettings = () => settings;
let dbus = null;
let interfaceXml = '';
let exported = false;
const Gio = {
  DBusExportedObject: { wrapJSObject: (xml, callbacks) => {
    interfaceXml = xml;
    dbus = callbacks;
    return { export: () => { exported = true; }, unexport: () => { exported = false; } };
  } },
  DBus: { session: {} }, BusNameOwnerFlags: { NONE: 0 },
  bus_own_name_on_connection: () => 1, bus_unown_name: () => {},
};
let nextTimerId = 1;
const timers = new Map();
const removedTimers = [];
const GLib = {
  getenv: () => null,
  get_user_state_dir: () => '/state',
  build_filenamev: parts => parts.join('/'),
  file_get_contents: () => [false, null],
  timeout_add: (priority, interval, callback) => {
    const id = nextTimerId++;
    timers.set(id, { priority, interval, callback });
    return id;
  },
  source_remove: id => { removedTimers.push(id); return timers.delete(id); },
};
const areas = {
  '0:0': { x: 0, y: 0, width: 1200, height: 800 },
  '0:1': { x: 1200, y: 0, width: 1000, height: 800 },
  '1:0': { x: 0, y: 800, width: 1200, height: 800 },
};
const live = new Set();
const workspaces = [0, 1].map(index => ({
  index: () => index,
  get_work_area_for_monitor: monitor => areas[`${index}:${monitor}`],
  list_windows: () => windows.filter(window => live.has(window) && window.workspaceIndex === index),
}));
const makeWindow = (id, wmClass, workspaceIndex, monitor, minimized = false) => {
  const window = {
    workspaceIndex, minimized,
    frame: { x: 10, y: 20, width: 100, height: 100 },
    get_description: () => `0x${id.toString(16)}`,
    get_wm_class: () => wmClass,
    get_wm_class_instance: () => wmClass,
    get_monitor: () => monitor,
    get_workspace: () => workspaces[workspaceIndex],
    get_stable_sequence: () => id,
    get_window_type: () => Meta.WindowType.NORMAL,
    is_skip_taskbar: () => false,
    allows_move: () => true,
    allows_resize: () => true,
    get_maximized: () => 0,
    unmaximize: () => {},
    unmake_fullscreen: () => {},
    unminimize: () => { window.minimized = false; },
    get_title: () => '',
    get_frame_rect: () => ({ ...window.frame }),
    move_resize_frame: (user, x, y, width, height) => { window.frame = { x, y, width, height }; },
    move_frame: (user, x, y) => { window.frame.x = x; window.frame.y = y; },
    raise_and_make_recent_on_workspace: () => { raises.push(id); },
  };
  live.add(window);
  return window;
};
const raises = [];
const windows = [
  makeWindow(400, 'kitty-agent-codex', 0, 0),
  makeWindow(401, 'kitty-agent-codex', 0, 0),
  makeWindow(403, 'kitty-agent-codex', 0, 0),
  makeWindow(405, 'kitty-agent-codex', 0, 1),
  makeWindow(407, 'kitty-agent-codex', 0, 0, true),
  makeWindow(410, 'firefox', 0, 0),
  makeWindow(420, 'kitty-agent-codex', 1, 0),
];
global.display = { focus_window: windows[5] };
global.workspace_manager = { get_active_workspace: () => workspaces[1] };
global.get_window_actors = () => windows.filter(window => live.has(window))
  .map(window => ({ get_meta_window: () => window }));
'''
    print(stubs)
    return stubs


def _close_retile_invocation():
    """Build the JS invocation that closes the anchor XID and fires the scheduled timer.

    Parameters: none.
    Returns: the invocation source passed to run_extension.
    """
    print("parameters=none")
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
const active = { exported, hasMethod: typeof dbus.TileWindowGroupAfterClose === 'function',
  hasXmlMethod: interfaceXml.includes('name="TileWindowGroupAfterClose"') };
dbus.TileWindowGroupAfterClose('400');
const scheduled = [...timers.entries()].map(([id, timer]) => ({ id, interval: timer.interval }));
const beforeClose = windows.map(window => ({ ...window.frame }));
live.delete(windows[0]);
const timer = [...timers.values()][0];
const keepWaiting = timer.callback();
const afterClose = windows.map(window => ({ ...window.frame }));
const pendingAfter = timers.size;
extension.disable();
process.stdout.write(JSON.stringify({
  active, scheduled, beforeClose, keepWaiting, afterClose, pendingAfter, raises,
  focused: global.display.focus_window.get_stable_sequence(),
  activeWorkspace: global.workspace_manager.get_active_workspace().index(),
}));
'''
    print(invocation)
    return invocation


def _assert_close_retile_result(result):
    """Assert the close-retile placement, preservation and timer checks.

    Parameters: result - decoded JSON result from the close-retile invocation.
    Returns: None after every assertion passes.
    """
    print(f"result={result}")
    original = {"x": 10, "y": 20, "width": 100, "height": 100}
    assert result["active"] == {"exported": True, "hasMethod": True, "hasXmlMethod": True}
    assert len(result["scheduled"]) == 1
    assert result["scheduled"][0]["interval"] > 0
    assert result["beforeClose"] == [original] * 7
    assert result["keepWaiting"] is False
    expected = [
        original,
        {"x": 0, "y": 0, "width": 600, "height": 800},
        {"x": 600, "y": 0, "width": 600, "height": 800},
        original, original, original, original,
    ]
    assert result["afterClose"] == expected
    assert result["pendingAfter"] == 0
    assert result["raises"] == []
    assert result["focused"] == 410
    assert result["activeWorkspace"] == 1
    print(None)
