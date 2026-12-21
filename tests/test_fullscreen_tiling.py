"""Super+T with Mutter's temporary fullscreen restrictions."""

import pytest

from js_runtime import run_extension
from test_extension_lifecycle import _dbus_stubs
from test_window_placement import _hotkey_invocation, _hotkey_stubs


@pytest.mark.parametrize("restriction", ["temporary", "fixed-size", "fixed-position", "no-restore"])
def test_super_t_from_fullscreen(restriction):
    """Tile on the first press only if the restored window can move and resize.

    Parameters: restriction - capability remaining after leaving fullscreen.
    Returns: None.
    """
    print(f"restriction={restriction}")
    binding = "tile-focused-application-windows"
    stubs = _hotkey_stubs(binding, 4, False, False, False, 2) + """
const focused = windows[2];
focused.make_fullscreen();
focused.is_fullscreen = () => focused.fullscreen;
focused.allows_move = () => !focused.fullscreen && restriction !== 'fixed-position';
focused.allows_resize = () => !focused.fullscreen && restriction !== 'fixed-size';
Object.defineProperty(focused, 'resizeable', { get: focused.allows_resize });
if (restriction === 'no-restore') delete focused.unmake_fullscreen;
const other = windows[3];
other.get_gtk_application_id = () => 'org.gnome.Nautilus';
other.make_fullscreen();
other.unmake_fullscreen = () => { throw new Error('left unrelated fullscreen'); };
"""
    result = run_extension(f"const restriction = '{restriction}';\n" + stubs, _hotkey_invocation(binding, 64))
    fullscreen = {"x": 0, "y": 0, "width": 1024, "height": 768}
    tiled = restriction == "temporary"
    height = 357 if tiled else 731
    expected = [
        {"x": 66, "y": 32, "width": 474, "height": height},
        {"x": 545, "y": 32, "width": 474, "height": height},
        {"x": 66, "y": 400, "width": 474, "height": 357} if tiled else fullscreen,
        fullscreen,
    ]
    for press in ("first", "second"):
        assert result[press] == expected, press
        assert [state["fullscreen"] for state in result[press + "States"]] == [False, False, not tiled, True]
    print(None)


def test_background_request_does_not_interrupt_fullscreen():
    """Keep automatic placement from pulling a fullscreen peer into the grid.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")

    stubs = _dbus_stubs() + """
const peer = windows[1];
peer.fullscreen = true;
peer.allows_move = peer.allows_resize = () => !peer.fullscreen;
peer.unmake_fullscreen = () => { throw new Error('interrupted fullscreen'); };
peer.make_fullscreen = () => { peer.fullscreen = true; };
"""
    result = run_extension(stubs, """
const extension = new AutomaticWindowTilingExtension();
extension.enable();
dbus.TileWindowGroup('10');
extension.disable();
process.stdout.write(JSON.stringify({ moves, fullscreen: peer.fullscreen }));
""")
    assert result == {"moves": {"10": 1, "11": 0, "12": 0, "13": 0}, "fullscreen": True}
    print(None)
