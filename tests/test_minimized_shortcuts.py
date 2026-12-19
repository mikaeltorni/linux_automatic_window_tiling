"""Check which windows the eight GNOME tiling accelerators restore and move."""

from js_runtime import run_extension


def test_ctrl_and_shift_independently_control_tiling_scope():
    """Verify all eight public hotkeys (plain and Alt legacy combos) with same-app and other-app windows.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    stubs = _scope_stubs()
    invocation = _scope_invocation()
    results = run_extension(stubs, invocation)
    assert results == _expected_scope_results()
    print(None)


def _scope_stubs():
    """Build the GNOME-fake stubs shared by every accelerator scenario.

    Parameters: none.
    Returns: the raw JavaScript stub source.
    """
    print("parameters=none")
    stubs = r'''
const console = { log: () => {}, warn: () => {}, error: message => { throw new Error(message); } };
const Meta = { WindowType: { NORMAL: 1 }, KeyBindingFlags: { NONE: 0 } };
const Shell = { ActionMode: { NORMAL: 1 } };
const handlers = new Map();
const Main = { wm: {
  addKeybinding: (key, settings, flags, mode, handler) => handlers.set(key, handler),
  removeKeybinding: key => handlers.delete(key),
} };
const Extension = class {
  getSettings() { return { get_strv: () => [], get_int: () => 0 }; }
};
const Gio = {
  DBusExportedObject: { wrapJSObject: () => ({ export: () => {}, unexport: () => {} }) },
  DBus: { session: {} }, BusNameOwnerFlags: { NONE: 0 },
  bus_own_name_on_connection: () => 1, bus_unown_name: () => {},
};
const workArea = { x: 0, y: 30, width: 1200, height: 800 };
const workspace = { get_work_area_for_monitor: () => workArea, list_windows: () => windows };
let windows;
global.workspace_manager = { get_active_workspace: () => workspace };
'''
    print(stubs)
    return stubs


def _scope_invocation():
    """Assemble the JS invocation that runs all eight public accelerators.

    Parameters: none.
    Returns: the invocation source passed to run_extension.
    """
    print("parameters=none")
    invocation = _scope_invocation_setup() + r'''
  global.display = { focus_window: noFocus ? null : windows[0], get_current_monitor: () => 0 };
  handlers.get(key)(global.display, null, { get_mask: () => mask });
  results[shortcut] = { moved, restored, minimized: windows.filter(win => win.minimized).map(win => win.label) };
}
extension.disable();
process.stdout.write(JSON.stringify(results));
'''
    print(invocation)
    return invocation


def _scope_invocation_setup():
    """Build the first half of the accelerator-scenario invocation (shortcut table and window factory).

    Parameters: none.
    Returns: the raw JavaScript source for the scenario setup.
    """
    print("parameters=none")
    setup = r'''
const extension = new AutomaticWindowTilingExtension();
extension.enable();
const results = {};
for (const [shortcut, key, mask, noFocus = false] of [
  ['Super+T', 'tile-focused-application-windows', 64],
  ['Super+Ctrl+T', 'tile-focused-application-windows', 68],
  ['Super+Alt+T', 'tile-focused-application-windows', 72],
  ['Super+Ctrl+Alt+T', 'tile-focused-application-windows', 76],
  ['Super+Shift+T', 'tile-all-windows', 65],
  ['Super+Ctrl+Shift+T', 'tile-all-windows', 69],
  ['Super+Shift+Alt+T', 'tile-all-windows', 73],
  ['Super+Ctrl+Shift+Alt+T', 'tile-all-windows', 77],
  ['Super+Ctrl+Shift+T without focus', 'tile-all-windows', 69, true],
]) {
  const moved = [];
  const restored = [];
  windows = [
    ['anchor', 'terminal', false, 0],
    ['same visible', 'terminal', false, 0],
    ['same minimized', 'terminal', true, 0],
    ['other visible', 'editor', false, 0],
    ['other minimized', 'editor', true, 0],
    ['other monitor', 'terminal', true, 1],
    ['taskbar hidden', 'terminal', true, 0],
    ['login hidden', 'terminal', true, 0],
  ].map(([label, app, minimized, monitor], index) => {
    const win = {
      label, minimized: minimized || noFocus,
      _accTaskbarHidden: label === 'taskbar hidden' ? true : undefined,
      get_wm_class_instance: () => label === 'login hidden' ? 'acc-hidden-startup:session-a' : app,
      get_frame_rect: () => ({ x: 40, y: 40, width: 150, height: 150 }),
      get_gtk_application_id: () => app,
      get_stable_sequence: () => index,
      get_monitor: () => monitor,
      get_window_type: () => Meta.WindowType.NORMAL,
      move_resize_frame: () => moved.push(label),
      unminimize: () => {
        if (win.minimized) restored.push(label);
        win.minimized = false;
      },
    };
    return win;
  });
'''
    print(setup)
    return setup


def _expected_scope_results():
    """Render the expected moved/restored/minimized outcome for every accelerator.

    Parameters: none.
    Returns: the exact expected results dictionary asserted against the run.
    """
    print("parameters=none")
    expected = {
        "Super+T": {
            "moved": ["anchor", "same visible"],
            "restored": [],
            "minimized": ["same minimized", "other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Ctrl+T": {
            "moved": ["anchor", "same visible", "same minimized"],
            "restored": ["same minimized"],
            "minimized": ["other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Alt+T": {
            "moved": ["anchor", "same visible"],
            "restored": [],
            "minimized": ["same minimized", "other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Ctrl+Alt+T": {
            "moved": ["anchor", "same visible", "same minimized"],
            "restored": ["same minimized"],
            "minimized": ["other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Shift+T": {
            "moved": ["anchor", "same visible", "other visible"],
            "restored": [],
            "minimized": ["same minimized", "other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Ctrl+Shift+T": {
            "moved": ["anchor", "same visible", "same minimized", "other visible", "other minimized"],
            "restored": ["same minimized", "other minimized"],
            "minimized": ["other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Shift+Alt+T": {
            "moved": ["anchor", "same visible", "other visible"],
            "restored": [],
            "minimized": ["same minimized", "other minimized", "other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Ctrl+Shift+Alt+T": {
            "moved": ["anchor", "same visible", "same minimized", "other visible", "other minimized"],
            "restored": ["same minimized", "other minimized"],
            "minimized": ["other monitor", "taskbar hidden", "login hidden"],
        },
        "Super+Ctrl+Shift+T without focus": {
            "moved": ["anchor", "same visible", "same minimized", "other visible", "other minimized"],
            "restored": ["anchor", "same visible", "same minimized", "other visible", "other minimized"],
            "minimized": ["other monitor", "taskbar hidden", "login hidden"],
        },
    }

    print(expected)
    return expected
