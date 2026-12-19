"""Window-module eligibility, identity and grouping checks (split from test_install.py)."""

from install_harness import WINDOW_MODULE, _run_window_helpers

def test_get_focus_window_rejects_missing_and_taskbar_skipping_windows():
    result = _run_window_helpers(
        ["getFocusWindow"],
        """
const valid = { skip_taskbar: false };
global.display = { focus_window: null };
const missing = getFocusWindow();
global.display.focus_window = { is_skip_taskbar: () => true };
const skippedByMethod = getFocusWindow();
global.display.focus_window = { skip_taskbar: true };
const skippedByProperty = getFocusWindow();
global.display.focus_window = valid;
const accepted = getFocusWindow();
console.log(JSON.stringify({
  missing: missing === null,
  skippedByMethod: skippedByMethod === null,
  skippedByProperty: skippedByProperty === null,
  accepted: accepted === valid,
}));
""",
    )

    assert result == {
        "missing": True,
        "skippedByMethod": True,
        "skippedByProperty": True,
        "accepted": True,
    }


def test_can_tile_window_requires_move_and_resize_capabilities():
    result = _run_window_helpers(
        ["canTileWindow"],
        """
const movable = {
  move_resize_frame() {},
  allows_resize: () => true,
  allows_move: () => true,
};
console.log(JSON.stringify({
  missing: canTileWindow(null),
  noMoveResize: canTileWindow({}),
  fixedSize: canTileWindow({ ...movable, allows_resize: () => false }),
  fixedPosition: canTileWindow({ ...movable, allows_move: () => false }),
  movable: canTileWindow(movable),
}));
""",
    )

    assert result == {
        "missing": False,
        "noMoveResize": False,
        "fixedSize": False,
        "fixedPosition": False,
        "movable": True,
    }


def test_window_application_id_uses_priority_normalization_and_app_fallback():
    result = _run_window_helpers(
        ["getWindowApplicationId"],
        """
const Shell = {
  WindowTracker: {
    get_default: () => ({
      get_window_app: win => win.trackedApp ?? null,
    }),
  },
};
const preferred = {
  get_gtk_application_id: () => '  Org.Example.App  ',
  get_wm_class: () => 'Ignored',
};
const fallback = {
  trackedApp: { get_id: () => '  Fallback.Desktop  ' },
};
const unknown = {};
console.log(JSON.stringify({
  preferred: getWindowApplicationId(preferred),
  fallback: getWindowApplicationId(fallback),
  unknown: getWindowApplicationId(unknown),
}));
""",
    )

    assert result == {
        "preferred": "gtk-application-id:org.example.app",
        "fallback": "app:fallback.desktop",
        "unknown": None,
    }


def test_tile_candidate_enforces_application_monitor_workspace_and_window_type():
    result = _run_window_helpers(
        [
            "canTileWindow",
            "getWindowApplicationId",
            "getTileGroupKey",
            "isTileCandidate",
        ],
        """
const Meta = { WindowType: { NORMAL: 1 } };
const Shell = {
  WindowTracker: {
    get_default: () => ({ get_window_app: () => null }),
  },
};
const workspace = {};
const base = {
  move_resize_frame() {},
  allows_resize: () => true,
  allows_move: () => true,
  get_wm_class: () => 'Kitty',
  get_monitor: () => 2,
  located_on_workspace: candidate => candidate === workspace,
  is_skip_taskbar: () => false,
  get_window_type: () => Meta.WindowType.NORMAL,
};
const candidate = win => isTileCandidate(
  win,
  workspace,
  2,
  'wm-class:kitty',
);
const allWindowsCandidate = win => isTileCandidate(win, workspace, 2);
console.log(JSON.stringify({
  accepted: candidate(base),
  wrongApp: candidate({ ...base, get_wm_class: () => 'Other' }),
  otherAppInAllMode: allWindowsCandidate({ ...base, get_wm_class: () => 'Other' }),
  wrongMonitor: candidate({ ...base, get_monitor: () => 1 }),
  wrongWorkspace: candidate({
    ...base,
    located_on_workspace: () => false,
  }),
  skipped: candidate({ ...base, is_skip_taskbar: () => true }),
  dialog: candidate({ ...base, get_window_type: () => 2 }),
  immovable: candidate({ ...base, allows_move: () => false }),
}));
""",
    )

    assert result == {
        "accepted": True,
        "wrongApp": False,
        "otherAppInAllMode": True,
        "wrongMonitor": False,
        "wrongWorkspace": False,
        "skipped": False,
        "dialog": False,
        "immovable": False,
    }


def test_tile_group_key_maps_kitty_family_and_preserves_other_apps():
    """Kitty + kitty-agent-* share one Super+T group; other apps stay exact."""
    result = _run_window_helpers(
        ["getTileGroupKey"],
        """
console.log(JSON.stringify({
  plain: getTileGroupKey('wm-class:kitty'),
  agentCca: getTileGroupKey('wm-class:kitty-agent-cca'),
  agentGa: getTileGroupKey('wm-class:kitty-agent-ga'),
  bareKitty: getTileGroupKey('kitty'),
  firefox: getTileGroupKey('wm-class:firefox'),
  empty: getTileGroupKey(''),
  missing: getTileGroupKey(null),
}));
""",
    )

    assert result == {
        "plain": "kitty",
        "agentCca": "kitty",
        "agentGa": "kitty",
        "bareKitty": "kitty",
        "firefox": "firefox",
        "empty": None,
        "missing": None,
    }


def _kitty_family_invocation():
    """Build the JS probe that selects kitty-family peers for each focused identity.

    Parameters: none.
    Returns: the JavaScript invocation body passed to _run_window_helpers.
    """
    print("parameters=none")
    body = """
const Meta = { WindowType: { NORMAL: 1 } };
const Shell = {
  WindowTracker: {
    get_default: () => ({ get_window_app: () => null }),
  },
};
const workspace = {};
const base = {
  move_resize_frame() {},
  allows_resize: () => true,
  allows_move: () => true,
  get_monitor: () => 0,
  located_on_workspace: candidate => candidate === workspace,
  is_skip_taskbar: () => false,
  get_window_type: () => Meta.WindowType.NORMAL,
};
const win = wmClass => ({ ...base, get_wm_class: () => wmClass });
const peers = {
  plain: win('kitty'),
  agentCca: win('kitty-agent-cca'),
  agentGa: win('kitty-agent-ga'),
  firefox: win('firefox'),
};
const select = focusedId => Object.fromEntries(
  Object.entries(peers).map(([name, candidate]) => [
    name,
    isTileCandidate(candidate, workspace, 0, focusedId),
  ]),
);
console.log(JSON.stringify({
  focusedAgentCca: select('wm-class:kitty-agent-cca'),
  focusedPlain: select('wm-class:kitty'),
  focusedFirefox: select('wm-class:firefox'),
  identities: {
    plain: getWindowApplicationId(peers.plain),
    agentCca: getWindowApplicationId(peers.agentCca),
    agentGa: getWindowApplicationId(peers.agentGa),
    firefox: getWindowApplicationId(peers.firefox),
  },
}));
"""
    print(body)
    return body


def _assert_kitty_family_result(result):
    """Assert every kitty-family co-tiling and unrelated-app exclusion check.

    Parameters: result - decoded JSON result of the kitty-family probe.
    Returns: None after every assertion passes.
    """
    print(f"result={result}")
    assert result["identities"] == {
        "plain": "wm-class:kitty",
        "agentCca": "wm-class:kitty-agent-cca",
        "agentGa": "wm-class:kitty-agent-ga",
        "firefox": "wm-class:firefox",
    }
    assert result["focusedAgentCca"] == {
        "plain": True,
        "agentCca": True,
        "agentGa": True,
        "firefox": False,
    }
    assert result["focusedPlain"] == {
        "plain": True,
        "agentCca": True,
        "agentGa": True,
        "firefox": False,
    }
    # Non-kitty apps still tile only with exact same-app peers.
    assert result["focusedFirefox"] == {
        "plain": False,
        "agentCca": False,
        "agentGa": False,
        "firefox": True,
    }
    print(None)


def test_kitty_family_co_tiles_across_provider_icons_and_excludes_others():
    """Super+T with focus on a model-icon kitty includes every kitty peer.

    Per-provider windows keep distinct WM_CLASS values for dock icons
    (``kitty-agent-cca``, ``kitty-agent-ga``) but still co-tile with plain
    ``kitty``. Unrelated apps never enter the tile set.
    """
    result = _run_window_helpers(
        [
            "canTileWindow",
            "getWindowApplicationId",
            "getTileGroupKey",
            "isTileCandidate",
        ],
        _kitty_family_invocation(),
    )
    _assert_kitty_family_result(result)


def test_prepare_window_clears_blocking_states():
    result = _run_window_helpers(
        ["prepareWindow"],
        """
const calls = [];
prepareWindow({
  get_maximized: () => 3,
  unmaximize: state => calls.push(['unmaximize', state]),
  unmake_fullscreen: () => calls.push(['unmake_fullscreen']),
  unminimize: () => calls.push(['unminimize']),
});
prepareWindow({
  get_maximized: () => 0,
  unmaximize: state => calls.push(['unexpected', state]),
});
console.log(JSON.stringify(calls));
""",
    )

    assert result == [
        ["unmaximize", 3],
        ["unmake_fullscreen"],
        ["unminimize"],
    ]


def test_raise_window_prefers_workspace_api_and_supports_fallback():
    result = _run_window_helpers(
        ["raiseWindow"],
        """
const calls = [];
const workspace = { id: 'active' };
raiseWindow({
  raise_and_make_recent_on_workspace: candidate => {
    calls.push(['workspace', candidate.id]);
  },
  raise_and_make_recent: () => calls.push(['unexpected']),
}, workspace);
raiseWindow({
  raise_and_make_recent: () => calls.push(['fallback']),
}, workspace);
raiseWindow({}, workspace);
console.log(JSON.stringify(calls));
""",
    )

    assert result == [["workspace", "active"], ["fallback"]]
