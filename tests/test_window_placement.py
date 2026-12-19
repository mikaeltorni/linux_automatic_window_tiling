"""Public hotkey regressions for observed X11 client size constraints."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from js_runtime import run_extension


ROOT = Path(__file__).resolve().parents[1]


def _hotkey_stubs(binding, count, portrait, infeasible, modern, focus_index):
    """Build the GNOME-fake stubs for one public hotkey run.

    Parameters: binding - public keybinding name; count - number of windows; portrait - portrait monitor
    flag; infeasible - oversized-client flag; modern - GNOME 49+ API-only flag; focus_index - focused
    window index.
    Returns: the stub source with all placeholders substituted.
    """
    print(f"binding={binding}, count={count}, portrait={portrait}, infeasible={infeasible}, modern={modern}, focus_index={focus_index}")
    stubs = (
        _hotkey_runtime_stubs()
        + r'''
const windows = Array.from({ length: WINDOW_COUNT }, (_, index) => makeWindow(index + 1));
if (infeasible) {
  windows[1].maximize(3);
  windows[2].make_fullscreen();
  windows[3].minimize();
}
if (MODERN_API) {
  if (!infeasible) windows[0].maximize(3);
  for (const window of windows) {
    const maximize = window.maximize;
    window.get_maximize_flags = window.get_maximized;
    delete window.get_maximized;
    window.set_maximize_flags = flags => maximize(flags);
    window.set_unmaximize_flags = flags => { window.maximized &= ~flags; };
    window.maximize = (...args) => {
      if (args.length) throw new Error('GNOME 49 maximize takes no flags');
      maximize(3);
    };
    window.unmaximize = (...args) => {
      if (args.length) throw new Error('GNOME 49 unmaximize takes no flags');
      window.maximized = 0;
    };
    window.allows_resize = () => window.maximized === 0;
    window.resizeable = true;
  }
}
const state = () => windows.map(window => ({
  maximized: window.maximized, fullscreen: window.fullscreen, minimized: window.minimized,
}));
const initial = windows.map(window => ({ ...window.frame }));
const initialStates = state();
global.display = { focus_window: windows[FOCUS_INDEX] };
global.workspace_manager = { get_active_workspace: () => workspace };
'''
    ).replace("WINDOW_COUNT", str(count)).replace("AREA_WIDTH", str(1500 if portrait else 958)).replace("AREA_HEIGHT", str(3840 if portrait else 736)).replace("PORTRAIT_MINIMUM", str(900 if portrait else 0)).replace("INFEASIBLE", str(infeasible).lower()).replace("MODERN_API", str(modern).lower()).replace("FINAL_APP_ID", json.dumps("org.gnome.Nautilus" if binding == "tile-all-windows" else "org.gnome.terminal")).replace("FOCUS_INDEX", str(focus_index))
    print(stubs)
    return stubs


def _hotkey_runtime_stubs():
    """Build the JS stub preamble: GNOME fakes, work area, workspace and makeWindow.

    Parameters: none.
    Returns: the raw JavaScript preamble shared by every hotkey stub.
    """
    print("parameters=none")
    preamble = r'''

const console = { log: () => {}, warn: () => {}, error: message => { throw new Error(message); } };
const Meta = { WindowType: { NORMAL: 1 }, KeyBindingFlags: { NONE: 0 } };
const Shell = { ActionMode: { NORMAL: 1 } };
const handlers = new Map();
const Main = { wm: {
  addKeybinding: (key, settings, flags, modes, handler) => handlers.set(key, handler),
  removeKeybinding: key => handlers.delete(key),
} };
const settings = { get_strv: () => ['kitty:1300'], get_int: () => PORTRAIT_MINIMUM };
const Extension = class {};
Extension.prototype.getSettings = () => settings;
const Gio = {
  DBusExportedObject: { wrapJSObject: () => ({ export: () => {}, unexport: () => {} }) },
  DBus: { session: {} }, BusNameOwnerFlags: { NONE: 0 },
  bus_own_name_on_connection: () => 1, bus_unown_name: () => {},
};
const workArea = { x: 66, y: 32, width: AREA_WIDTH, height: AREA_HEIGHT };
const infeasible = INFEASIBLE;
const workspace = { get_work_area_for_monitor: () => workArea, list_windows: () => windows };
const makeWindow = id => {
  const window = {
    frame: { x: id === 1 ? 66 : 358, y: id === 1 ? 32 : 37, width: 474, height: 731 },
    maximized: 0, fullscreen: false, minimized: false,
    get_gtk_application_id: () => infeasible && id === 4 ? FINAL_APP_ID : 'org.gnome.terminal',
    get_monitor: () => 0, get_workspace: () => workspace,
    get_stable_sequence: () => id, get_window_type: () => Meta.WindowType.NORMAL,
    is_skip_taskbar: () => false, allows_resize: () => true, allows_move: () => true,
    get_maximized: () => window.maximized,
    unmaximize: () => { window.maximized = 0; },
    maximize: flags => { window.maximized = flags; window.frame = { ...workArea }; },
    unmake_fullscreen: () => { window.fullscreen = false; },
    make_fullscreen: () => {
      window.fullscreen = true;
      window.frame = { x: 0, y: 0, width: 1024, height: 768 };
    },
    unminimize: () => { window.minimized = false; },
    minimize: () => { window.minimized = true; },
    get_frame_rect: () => ({ ...window.frame }),
    // Observed VM behavior: resizing honors terminal increments/minimums, but
    // the combined request leaves the old position until an explicit move.
    move_resize_frame: (user, x, y, width, height) => {
      window.frame.width = Math.max(354, Math.floor((width - 14) / 10) * 10 + 14);
      window.frame.height = Math.max(93, Math.floor((height - 49) / 22) * 22 + 49);
      if (infeasible && id === 4) {
        window.frame.width = Math.max(360, width);
        window.frame.height = Math.max(380, height);
      }
    },
    move_frame: (user, x, y) => { window.frame.x = x; window.frame.y = y; },
    raise_and_make_recent_on_workspace: () => {},
  };
  return window;
};
'''
    print(preamble)
    return preamble


def _hotkey_invocation(binding, mask):
    """Build the hotkey invocation body that runs the handler twice.

    Parameters: binding - public keybinding name; mask - Clutter modifier mask of the accelerator.
    Returns: the invocation source passed to run_extension.
    """
    print(f"binding={binding}, mask={mask}")
    invocation = f'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
handlers.get({json.dumps(binding)})(global.display, null, {{ get_mask: () => {mask} }});
const first = windows.map(window => ({{ ...window.frame }}));
const firstStates = state();
handlers.get({json.dumps(binding)})(global.display, null, {{ get_mask: () => {mask} }});
const second = windows.map(window => ({{ ...window.frame }}));
const secondStates = state();
extension.disable();
process.stdout.write(JSON.stringify({{ initial, initialStates, first, firstStates, second, secondStates }}));
'''
    print(invocation)
    return invocation


def run_hotkey(binding, count, portrait=False, infeasible=False, modern=False, mask=None, focus_index=0):
    """Run the real lifecycle and hotkey with terminal and oversized X11 clients.

    Parameters: binding - public keybinding name; count - number of windows;
    portrait - use a portrait monitor with a configured 900px minimum tile height.
    infeasible - include an oversized client and maximized/fullscreen/minimized states.
    modern - expose only the GNOME 49+ maximization API and start with a maximized window.
    mask - Clutter modifier mask of the matched accelerator (default 64=Super, 68=Super+Ctrl
    when infeasible); add 8 (Mod1/Alt) for the legacy cycling combos.
    focus_index - index of the focused window; the plain combos must ignore it and
    order strictly by window ID.
    Returns: the original and resulting frames and states after two public hotkey invocations.
    """
    print(f"binding={binding}, count={count}, portrait={portrait}, infeasible={infeasible}, modern={modern}, mask={mask}, focus_index={focus_index}")
    if mask is None:
        mask = 68 if infeasible else 64
    stubs = _hotkey_stubs(binding, count, portrait, infeasible, modern, focus_index)
    invocation = _hotkey_invocation(binding, mask)
    result = run_extension(stubs, invocation)
    print(result)
    return result


@pytest.mark.parametrize("binding", ["tile-focused-application-windows", "tile-all-windows"])
@pytest.mark.parametrize("count", [2, 3])
@pytest.mark.parametrize("mask,cycles", [(64, False), (72, True)])
def test_hotkeys_place_constrained_terminals_and_respect_order_mode(binding, count, mask, cycles):
    """Place both hotkey modes into feasible cells; plain combos re-sort by ID, Alt combos rotate.

    Parameters: binding - public handler selected during enable; count - two or three VM terminals;
    mask - modifier mask of the matched accelerator (64 plain, 72 with Alt); cycles - whether the
    second press rotates the layout (legacy Alt combos) or repeats the ID sort.
    Returns: None.
    """
    print(f"binding={binding}, count={count}, mask={mask}, cycles={cycles}")
    result = run_hotkey(binding, count, mask=mask)
    height = 731 if count == 2 else 357
    first = [
        {"x": 66, "y": 32, "width": 474, "height": height},
        {"x": 545, "y": 32, "width": 474, "height": height},
    ]
    if count == 3:
        first.append({"x": 66, "y": 400, "width": 474, "height": height})
    assert result["first"] == first
    assert result["second"] == (first[-1:] + first[:-1] if cycles else first)
    print(None)


@pytest.mark.parametrize("binding", ["tile-focused-application-windows", "tile-all-windows"])
@pytest.mark.parametrize("mask,cycles", [(64, False), (72, True)])
def test_plain_hotkeys_always_sort_by_window_id_regardless_of_focus(binding, mask, cycles):
    """Order strictly by stable sequence even when a middle window is focused.

    Parameters: binding - public handler selected during enable; mask - modifier mask of the
    matched accelerator; cycles - whether the second press rotates (legacy Alt combo).
    Returns: None.
    """
    print(f"binding={binding}, mask={mask}, cycles={cycles}")
    result = run_hotkey(binding, 3, mask=mask, focus_index=2)
    by_id = [
        {"x": 66, "y": 32, "width": 474, "height": 357},
        {"x": 545, "y": 32, "width": 474, "height": 357},
        {"x": 66, "y": 400, "width": 474, "height": 357},
    ]
    if cycles:
        # Legacy Alt combos anchor the focused window (ID 3) in the first cell.
        assert result["first"] == [by_id[1], by_id[2], by_id[0]]
        assert result["second"] == [result["first"][-1]] + result["first"][:-1]
    else:
        assert result["first"] == by_id
        assert result["second"] == by_id
    print(None)


@pytest.mark.parametrize("binding", ["tile-focused-application-windows", "tile-all-windows"])
@pytest.mark.parametrize("mask,cycles", [(64, False), (72, True)])
def test_hotkeys_preserve_a_feasible_configured_portrait_grid(binding, mask, cycles):
    """Retain the configured portrait row count when client sizes already fit.

    Parameters: binding - public handler selected during enable; mask - modifier mask of the
    matched accelerator; cycles - whether the second press rotates (legacy Alt combo).
    Returns: None.
    """
    print(f"binding={binding}, mask={mask}, cycles={cycles}")
    result = run_hotkey(binding, 5, portrait=True, mask=mask)
    first = [
        {"x": 66, "y": 32, "width": 744, "height": 951},
        {"x": 816, "y": 32, "width": 744, "height": 951},
        {"x": 66, "y": 992, "width": 744, "height": 951},
        {"x": 816, "y": 992, "width": 744, "height": 951},
        {"x": 66, "y": 1952, "width": 744, "height": 951},
    ]
    assert result["first"] == first
    assert result["second"] == (first[-1:] + first[:-1] if cycles else first)
    print(None)


@pytest.mark.parametrize("binding", ["tile-focused-application-windows", "tile-all-windows"])
@pytest.mark.parametrize("modern", [False, True])
def test_infeasible_hotkeys_restore_original_geometry_and_window_states(binding, modern):
    """Preserve the original layout and states when client minimums cannot fit.

    Parameters: binding - same-app or mixed-app public handler; modern - GNOME 49+ API shape.
    Returns: None.
    """
    print(f"binding={binding}, modern={modern}")
    result = run_hotkey(binding, 4, infeasible=True, modern=modern)
    assert result["initialStates"] == [
        {"maximized": 0, "fullscreen": False, "minimized": False},
        {"maximized": 3, "fullscreen": False, "minimized": False},
        {"maximized": 0, "fullscreen": True, "minimized": False},
        {"maximized": 0, "fullscreen": False, "minimized": True},
    ]
    assert result["first"] == result["initial"]
    assert result["second"] == result["initial"]
    assert result["firstStates"] == result["initialStates"]
    assert result["secondStates"] == result["initialStates"]
    print(None)


@pytest.mark.parametrize("binding", ["tile-focused-application-windows", "tile-all-windows"])
@pytest.mark.parametrize("mask,cycles", [(64, False), (72, True)])
def test_modern_maximized_windows_tile_and_respect_order_mode(binding, mask, cycles):
    """Support GNOME 49+ maximization flags without calling removed signatures.

    Parameters: binding - public keybinding selected during the real enable lifecycle;
    mask - modifier mask of the matched accelerator; cycles - whether the second press
    rotates (legacy Alt combo) or repeats the ID sort.
    Returns: None.
    """
    print(f"binding={binding}, mask={mask}, cycles={cycles}")
    result = run_hotkey(binding, 2, modern=True, mask=mask)
    expected = [
        {"x": 66, "y": 32, "width": 474, "height": 731},
        {"x": 545, "y": 32, "width": 474, "height": 731},
    ]
    assert result["first"] == expected
    assert result["second"] == (expected[::-1] if cycles else expected)
    assert all(state["maximized"] == 0 for state in result["secondStates"])
    print(None)


@pytest.mark.parametrize("arguments", [
    [],
    ["--expect-unchanged", "--key", "super+y"],
    ["--expect-unchanged", "--key", "super+y", "--windows", "invalid"],
    ["--unknown", "--key", "super+y", "--windows", "1", "2"],
])
def test_vm_checker_rejects_malformed_arguments_before_desktop_access(arguments):
    """Reject malformed checker commands without invoking any desktop utilities.

    Parameters: arguments - missing, unknown or incorrectly typed CLI arguments.
    Returns: None.
    """
    print(f"arguments={arguments}")
    completed = subprocess.run(
        [sys.executable, str(ROOT / "tests/check_vm_tiling.py"), *arguments],
        capture_output=True, text=True,
    )
    assert completed.returncode == 2, (arguments, completed.stdout, completed.stderr)
    assert "usage:" in completed.stderr, (arguments, completed.stderr)
    print(None)


BASE_STUBS = r'''
const console = { log: () => {}, warn: () => {}, error: message => { throw new Error(message); } };
const Meta = { WindowType: { NORMAL: 1 }, KeyBindingFlags: { NONE: 0 } };
const Shell = { ActionMode: { NORMAL: 1 } };
const handlers = new Map();
const Main = { wm: {
  addKeybinding: (key, settings, flags, modes, handler) => handlers.set(key, handler),
  removeKeybinding: key => handlers.delete(key),
} };
const Extension = class {};
const Gio = {
  DBusExportedObject: { wrapJSObject: () => ({ export: () => {}, unexport: () => {} }) },
  DBus: { session: {} }, BusNameOwnerFlags: { NONE: 0 },
  bus_own_name_on_connection: () => 1, bus_unown_name: () => {},
};
'''


def test_title_id_parsing_uses_last_bare_number():
    """Parse the trailing bare number of a title; ignore the worktree-count badge.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = BASE_STUBS + r'''
const windows = [
  { get_title: () => "CX3-2 399", get_stable_sequence: () => 1 },
  { get_title: () => "1 · CX2-2 389", get_stable_sequence: () => 2 },
  { get_title: () => "Doc - codex_docs-comprehensive-readme ·26", get_stable_sequence: () => 3 },
  { get_title: () => "no numbers here", get_stable_sequence: () => 4 },
  { get_title: () => "", get_stable_sequence: () => 5 },
  { get_stable_sequence: () => 6 },
];
process.stdout.write(JSON.stringify([
  getWindowTitleId(windows[0]),
  getWindowTitleId(windows[1]),
  getWindowTitleId(windows[2]),
  getWindowTitleId(windows[3]),
  getWindowTitleId(windows[4]),
  getWindowTitleId(windows[5]),
]));
'''
    result = run_extension(stubs, "")
    assert result == [399, 389, None, None, None, None]
    print(None)


def test_plain_hotkey_orders_by_title_id_ascending():
    """Plain Super+T places the lowest title ID top-left, then left-to-right.

    The stable sequences deliberately disagree with the title IDs, proving the
    title ID — not the stable sequence — drives the plain-combo order.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = BASE_STUBS + r'''
const settings = { get_strv: () => [], get_int: () => 0 };
Extension.prototype.getSettings = () => settings;
const workArea = { x: 0, y: 30, width: 3000, height: 1000 };
const workspace = { get_work_area_for_monitor: () => workArea, list_windows: () => windows };
const titles = ["CX3-2 405", "CX2-2 389", "CX3-2 401"];
const seqs = [10, 20, 30];
const windows = titles.map((title, index) => {
  const window = {
    frame: { x: 0, y: 0, width: 300, height: 300 },
    get_title: () => title,
    get_wm_class: () => 'kitty',
    get_monitor: () => 0, get_workspace: () => workspace,
    get_stable_sequence: () => seqs[index], get_window_type: () => Meta.WindowType.NORMAL,
    is_skip_taskbar: () => false, allows_resize: () => true, allows_move: () => true,
    get_frame_rect: () => ({ ...window.frame }),
    move_resize_frame: (user, x, y, width, height) => { window.frame = { x, y, width, height }; },
    move_frame: (user, x, y) => { window.frame.x = x; window.frame.y = y; },
    raise_and_make_recent_on_workspace: () => {},
  };
  return window;
});
global.display = { focus_window: windows[0] };
global.workspace_manager = { get_active_workspace: () => workspace };
'''
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
handlers.get("tile-focused-application-windows")(global.display, null, { get_mask: () => 64 });
const sorted = windows.map(window => ({ ...window.frame }));
handlers.get("tile-focused-application-windows")(global.display, null, { get_mask: () => 72 });
const legacy = windows.map(window => ({ ...window.frame }));
extension.disable();
process.stdout.write(JSON.stringify({ sorted, legacy }));
'''
    result = run_extension(stubs, invocation)
    # Ascending title IDs 389, 401, 405 take cells 0, 1, 2 (one row, three columns).
    assert result["sorted"] == [
        { "x": 2000, "y": 30, "width": 1000, "height": 1000 },   # 405 (window 0) -> cell 2
        { "x": 0, "y": 30, "width": 1000, "height": 1000 },       # 389 (window 1) -> cell 0
        { "x": 1000, "y": 30, "width": 1000, "height": 1000 },    # 401 (window 2) -> cell 1
    ]
    # Legacy Alt combo cycles the detected tiled order: w2 -> cell 0, w0 -> cell 1, w1 -> cell 2.
    assert result["legacy"] == [
        { "x": 1000, "y": 30, "width": 1000, "height": 1000 },
        { "x": 2000, "y": 30, "width": 1000, "height": 1000 },
        { "x": 0, "y": 30, "width": 1000, "height": 1000 },
    ]
    print(None)


def acc_stubs(ids, titles):
    """Build matching X11 windows and ACC indexes in creation order.

    Parameters: ids - permanent window numbers; titles - corresponding terminal titles.
    Returns: JavaScript fixtures for public shortcut and D-Bus tests.
    """
    print(f"ids={ids}, titles={titles}")
    data = f"const ids = {json.dumps(ids)}, titles = {json.dumps(titles)};"
    result = BASE_STUBS + data + r'''
const settings = { get_strv: () => ['kitty:1300'], get_int: () => 0 };
Extension.prototype.getSettings = () => settings;
const area = { x: 0, y: 2160, width: 3840, height: 2112 };
const workspace = { index: () => 4, get_work_area_for_monitor: () => area, list_windows: () => windows };
const windows = titles.map((title, i) => ({
  frame: { x: 10, y: 2200, width: 300, height: 300 },
  get_description: () => '0x' + (100 + i).toString(16),
  get_title: () => titles[i], get_wm_class: () => 'kitty-acc-agent-codex',
  get_monitor: () => 1, get_workspace: () => workspace,
  get_stable_sequence: () => i + 1, get_window_type: () => Meta.WindowType.NORMAL,
  get_frame_rect: () => ({ ...windows[i].frame }),
  move_resize_frame: (user, x, y, width, height) => { windows[i].frame = { x, y, width, height }; },
}));
global.display = { focus_window: windows[0] };
global.workspace_manager = { get_active_workspace: () => workspace };
const overlay = ids.map((display_id, i) => ({ note_id: 'n' + i, display_id, desktop: 4 }));
const outline = ids.map((_, i) => ({ note_id: 'n' + i, number: i + 1, x11_id: 100 + i, desktop: 4 }));
const files = {
  '/tracker/cli_window_ids.json': JSON.stringify({ windows: [...overlay].reverse() }),
  '/tracker/outline_window_index.json': JSON.stringify({ windows: outline }),
};
const GLib = {
  getenv: key => key === 'CODEX_AGENT_TRACKER_STATE_DIR' ? '/tracker' : null,
  build_filenamev: parts => parts.join('/'),
  file_get_contents: path => [true, new TextEncoder().encode(files[path])],
};
'''
    print(result)
    return result


def test_super_t_sorts_acc_badges_independently_of_titles_and_focus():
    """Match the four ACC overlays to X11 windows across repeated plain and Alt presses.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
const press = mask => {
  handlers.get('tile-focused-application-windows')(global.display, null, { get_mask: () => mask });
  return windows.map(({frame}, i) => [frame.y, frame.x, ids[i]])
    .sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(row => row[2]);
};
const first = press(64);
global.display.focus_window = windows[3];
titles[3] = 'Issue 1';
const repeat = press(64);
const alt = press(72);
const restored = press(64);
overlay[0].display_id = 0;
// ACC republishes the outline on workspace changes. The permanent list can lag.
overlay[1].desktop = 2;
outline[2].desktop = 2;
outline.push({ note_id: 'invalid', x11_id: 103, desktop: 4 });
overlay.push({ note_id: 'invalid', display_id: -1 });
files['/tracker/outline_window_index.json'] = JSON.stringify({ windows: outline });
files['/tracker/cli_window_ids.json'] = JSON.stringify({ windows: overlay });
const refreshed = press(64);
files['/tracker/cli_window_ids.json'] = '{';
const fallback = press(64);
extension.disable();
process.stdout.write(JSON.stringify({first, repeat, alt, restored, refreshed, fallback}));
'''
    stubs = acc_stubs([420, 403, 400, 421], [
        "Investigate large commit delta", "Improve review UI", "Task categorization", "Fix persistence ·2",
    ])
    result = run_extension(stubs, invocation)
    assert result["first"] == [400, 403, 420, 421]
    assert result["repeat"] == result["restored"] == [400, 403, 420, 421]
    assert result["alt"] == [403, 420, 421, 400]
    # The first window now has ID zero. Only the stale outline loses its match.
    assert result["refreshed"] == [420, 403, 421, 400]
    assert result["fallback"] == [421, 420, 403, 400]
    print(None)


def test_new_acc_session_keeps_super_t_order_during_background_placement():
    """Tile a new terminal before and after ACC publishes its permanent ID.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = acc_stubs([420, 403, 428, 421, 432], [
        "Investigate", "Review", "Current task", "Fix persistence ·2", "Hotkey inspector",
    ])
    invocation = r'''
let dbus;
Gio.DBusExportedObject.wrapJSObject = (_, callbacks) => {
  dbus = callbacks;
  return { export: () => {}, unexport: () => {} };
};
global.get_window_actors = () => windows.map(win => ({ get_meta_window: () => win }));
const order = () => windows.map(({frame}, i) => [frame.y, frame.x, ids[i]])
  .sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(row => row[2]);
const extension = new AutomaticWindowTilingExtension();
extension.enable();
const incoming = windows.pop();
files['/tracker/outline_window_index.json'] = JSON.stringify({ windows: outline.slice(0, 4) });
handlers.get('tile-focused-application-windows')(global.display, null, { get_mask: () => 64 });
const before = order();
windows.push(incoming);
dbus.TileWindowGroup('0x68');
const pending = order();
const pendingFrame = incoming.frame;
files['/tracker/outline_window_index.json'] = JSON.stringify({ windows: outline });
dbus.TileWindowGroup('104');
const placed = order();
dbus.TileWindowGroups(['104', '100']);
const batch = order();
const corners = [windows[1].frame, incoming.frame];
handlers.get('tile-focused-application-windows')(global.display, null, { get_mask: () => 72 });
const rotated = order();
extension.disable();
process.stdout.write(JSON.stringify({before, pending, placed, batch, corners, pendingFrame, rotated}));
'''
    result = run_extension(stubs, invocation)
    assert result["before"] == [403, 420, 421, 428]
    for phase in ("pending", "placed", "batch"):
        assert result[phase] == [403, 420, 421, 428, 432], phase
    oldest, newest = result["corners"]
    assert (oldest["x"], oldest["y"]) == (0, 2160)
    assert (newest["x"], newest["y"]) == (2560, 3216)
    assert result["pendingFrame"] == newest
    assert result["rotated"] == [420, 421, 428, 432, 403]
    print(None)


def test_new_acc_session_occupies_last_cell_with_plain_kitty():
    """Keep the highest session ID last when an unnumbered terminal shares its grid.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = acc_stubs([420, 421, 432, 428, 403, 433, 434], ["Task"] * 7)
    invocation = r'''
let dbus;
Gio.DBusExportedObject.wrapJSObject = (_, callbacks) => {
  dbus = callbacks;
  return { export: () => {}, unexport: () => {} };
};
const plain = { ...windows[0], get_description: () => '0xbc0000b',
  get_title: () => '~', get_wm_class: () => 'kitty', get_stable_sequence: () => 99 };
plain.move_resize_frame = (user, x, y, width, height) => { plain.frame = { x, y, width, height }; };
plain.get_frame_rect = () => ({ ...plain.frame });
windows.push(plain);
global.get_window_actors = () => windows.map(win => ({ get_meta_window: () => win }));
const extension = new AutomaticWindowTilingExtension();
extension.enable();
dbus.TileWindowGroup('106');
const positions = () => windows.map(win => [win.frame.x, win.frame.y]);
const auto = positions();
handlers.get('tile-focused-application-windows')(global.display, null, { get_mask: () => 64 });
extension.disable();
process.stdout.write(JSON.stringify([auto, positions()]));
'''
    result = run_extension(stubs, invocation)
    for positions in result:
        assert positions[4] == [0, 2160]
        assert positions[6] == [2560, 3568]
        assert len({tuple(point) for point in positions}) == 8
    print(None)


def test_kitty_tile_gap_applies_only_to_kitty_console_windows():
    """Apply the configured pixel gap only to Kitty console windows and honor AWT_KITTY_TILE_GAP.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _kitty_gap_stubs()
    invocation = _kitty_gap_invocation()
    result = run_extension(stubs, invocation)
    _assert_kitty_gap_result(result)
    print(None)


def _kitty_gap_stubs():
    """Build the GNOME-fake stubs for the kitty tile-gap scenario.

    Parameters: none.
    Returns: the stub source including the env-override and settings fakes.
    """
    print("parameters=none")
    stubs = BASE_STUBS + r'''
let envGap = null;
let configuredGap = 6;
const GLib = {
  getenv: key => key === 'AWT_KITTY_TILE_GAP' ? envGap : null,
  build_filenamev: parts => parts.join('/'),
  file_get_contents: () => [false, null],
};
const settings = {
  get_strv: () => ['kitty:1300'],
  get_int: key => key === 'kitty-tile-gap' ? configuredGap : 0,
};
Extension.prototype.getSettings = () => settings;
const area = { x: 100, y: 40, width: 2000, height: 1000 };
let windows = [];
const workspace = { index: () => 0, get_work_area_for_monitor: () => area, list_windows: () => windows };
const makeWin = (id, wmClass, gtkAppId = null) => {
  const win = {
    frame: { x: 120, y: 60, width: 400, height: 300 },
    get_gtk_application_id: () => gtkAppId,
    get_wm_class: () => wmClass,
    get_title: () => `Win ${id}`,
    get_monitor: () => 0,
    get_workspace: () => workspace,
    get_stable_sequence: () => id,
    get_window_type: () => Meta.WindowType.NORMAL,
    is_skip_taskbar: () => false,
    allows_resize: () => true,
    allows_move: () => true,
    get_frame_rect: () => ({ ...win.frame }),
    move_resize_frame: (_u, x, y, width, height) => { win.frame = { x, y, width, height }; },
    move_frame: (_u, x, y) => { win.frame.x = x; win.frame.y = y; },
    raise_and_make_recent_on_workspace: () => {},
  };
  return win;
};
global.workspace_manager = { get_active_workspace: () => workspace };
'''
    print(stubs)
    return stubs


def _kitty_gap_invocation():
    """Build the JS invocation covering kitty, non-kitty, mixed and env-override tiling.

    Parameters: none.
    Returns: the invocation source passed to run_extension.
    """
    print("parameters=none")
    invocation = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
const tileFocused = (mask = 64) => handlers.get('tile-focused-application-windows')(global.display, null, { get_mask: () => mask });
const tileAll = (mask = 64) => handlers.get('tile-all-windows')(global.display, null, { get_mask: () => mask });

// 1. Four Kitty console instances (plain + ACC + provider icon) with default 6px gap.
windows = [
  makeWin(1, 'kitty'),
  makeWin(2, 'kitty-acc-agent-codex'),
  makeWin(3, 'kitty-agent-cca'),
  makeWin(4, 'kitty-acc-agent-claude'),
];
global.display = { focus_window: windows[0] };
tileFocused(64);
const kittyGrid = windows.map(w => ({ ...w.frame }));
tileFocused(72);
const kittyCycled = windows.map(w => ({ ...w.frame }));

// 2. Non-Kitty windows must stay completely flush (0px gap).
windows = [
  makeWin(1, 'gnome-terminal-server', 'org.gnome.terminal'),
  makeWin(2, 'gnome-terminal-server', 'org.gnome.terminal'),
];
global.display = { focus_window: windows[0] };
tileFocused(64);
const nonKittyGrid = windows.map(w => ({ ...w.frame }));

// 3. Mixed Super+Shift+T: only the Kitty window gets the gap; Chrome stays flush.
windows = [
  makeWin(1, 'kitty-acc-agent-codex'),
  makeWin(2, 'google-chrome', 'com.google.Chrome'),
];
global.display = { focus_window: windows[0] };
tileAll(64);
const mixedGrid = windows.map(w => ({ ...w.frame }));

// 4. Runtime AWT_KITTY_TILE_GAP overrides GSettings (off/0 disables, positive overrides, on enables).
windows = [makeWin(1, 'kitty'), makeWin(2, 'kitty-acc-agent-codex')];
global.display = { focus_window: windows[0] };
envGap = 'off';
tileFocused(64);
const envOff = windows.map(w => ({ ...w.frame }));

envGap = '10';
tileFocused(64);
const envTen = windows.map(w => ({ ...w.frame }));

configuredGap = 0;
envGap = 'on';
tileFocused(64);
const envOn = windows.map(w => ({ ...w.frame }));

extension.disable();
process.stdout.write(JSON.stringify({ kittyGrid, kittyCycled, nonKittyGrid, mixedGrid, envOff, envTen, envOn }));
'''
    print(invocation)
    return invocation


def _assert_kitty_gap_result(result):
    """Assert every tile-gap placement and env-override check.

    Parameters: result - decoded JSON result of the kitty tile-gap invocation.
    Returns: None after every assertion passes.
    """
    print(f"result={result}")
    # 1. Pure 2x2 Kitty grid with 6px outer + inner gaps on area (100, 40, 2000x1000).
    kg = result["kittyGrid"]
    assert kg[0]["x"] == 106 and kg[0]["y"] == 46
    assert kg[1]["x"] - (kg[0]["x"] + kg[0]["width"]) == 6
    assert kg[1]["x"] + kg[1]["width"] == 2094
    assert kg[2]["y"] - (kg[0]["y"] + kg[0]["height"]) == 6
    assert kg[2]["y"] + kg[2]["height"] == 1034
    assert kg[3]["x"] == kg[1]["x"] and kg[3]["y"] == kg[2]["y"]
    # Alt-cycling detects the gapped Kitty cells and rotates by one slot.
    assert result["kittyCycled"][0] == kg[3]
    assert result["kittyCycled"][1] == kg[0]

    # 2. Non-Kitty windows remain flush to work area with 0px gap.
    nk = result["nonKittyGrid"]
    assert nk[0] == {"x": 100, "y": 40, "width": 1000, "height": 1000}
    assert nk[1] == {"x": 1100, "y": 40, "width": 1000, "height": 1000}

    # 3. Mixed Super+Shift+T: Kitty window inset by 6px, Chrome flush to its cell, no overlap.
    mg = result["mixedGrid"]
    assert mg[0]["x"] == 106 and mg[0]["y"] == 46
    assert mg[0]["y"] + mg[0]["height"] == 1034
    assert mg[0]["x"] + mg[0]["width"] < mg[1]["x"]
    assert mg[1] == {"x": 1100, "y": 40, "width": 1000, "height": 1000}

    # 4. Runtime env overrides.
    assert result["envOff"][0] == {"x": 100, "y": 40, "width": 1000, "height": 1000}
    assert result["envTen"][0]["x"] == 110 and result["envTen"][0]["y"] == 50
    assert result["envTen"][1]["x"] - (result["envTen"][0]["x"] + result["envTen"][0]["width"]) == 10
    assert result["envTen"][1]["x"] + result["envTen"][1]["width"] == 2090
    assert result["envOn"][0]["x"] == 106 and result["envOn"][0]["y"] == 46
    print(None)
