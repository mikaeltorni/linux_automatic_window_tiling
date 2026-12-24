/** Register the extension's shortcuts and D-Bus interface, and release them on disable. */

import Clutter from 'gi://Clutter';
import Shell from 'gi://Shell';
import Meta from 'gi://Meta';
import Gio from 'gi://Gio';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import { LOG_PREFIX, WindowTiler } from './tiling.js';

const TILE_KEY = 'tile-focused-application-windows';
const ALL_TILE_KEY = 'tile-all-windows';
const DBUS_BUS_NAME = 'org.gnome.shell.extensions.AutomaticWindowTiling';
const DBUS_OBJECT_PATH = '/org/gnome/shell/extensions/automatic_window_tiling';
const DBUS_INTERFACE_XML = `
<node name="/org/gnome/shell/extensions/automatic_window_tiling">
  <interface name="org.gnome.shell.extensions.AutomaticWindowTiling">
    <method name="TileWindowGroup">
      <arg type="s" name="windowId" direction="in"/>
    </method>
    <method name="TileWindowGroups">
      <arg type="as" name="windowIds" direction="in"/>
    </method>
    <method name="TileWindowGroupAfterClose">
      <arg type="s" name="windowId" direction="in"/>
    </method>
  </interface>
</node>`;

/**
 * Read the Ctrl opt-in from the accelerator Mutter matched.
 * Parameters: binding - triggered Meta.KeyBinding.
 * Returns: whether the matched shortcut includes Control.
 */
function includesMinimizedWindows(binding) {
  print(`includesMinimizedWindows parameters binding=${binding}`);
  const result = Boolean(binding.get_mask() & Clutter.ModifierType.CONTROL_MASK);
  print(result);
  return result;
}

/**
 * Read the Alt opt-in from the accelerator Mutter matched.
 *
 * Alt is the one modifier the live keymap leaves free with Super+T, so its
 * combos keep the legacy focus-anchored cycling order while the plain
 * combos always sort windows by their ID.
 * Parameters: binding - triggered Meta.KeyBinding.
 * Returns: whether the matched shortcut includes Alt (Mod1).
 */
function usesLegacyOrder(binding) {
  print(`usesLegacyOrder parameters binding=${binding}`);
  const result = Boolean(binding.get_mask() & Clutter.ModifierType.MOD1_MASK);
  print(result);
  return result;
}

/** Own the GNOME resources associated with one enabled extension instance. */
export default class AutomaticWindowTilingExtension extends Extension {
  /**
   * Register both tiling scopes and expose the existing background-placement API.
   * Parameters: this - GNOME extension instance.
   * Returns: undefined after registering callbacks and the bus name.
   */
  enable() {
    print(`AutomaticWindowTilingExtension.enable parameters this=${this}`);
    this._settings = this.getSettings();
    this._tiler = new WindowTiler(this._settings);
    Main.wm.addKeybinding(TILE_KEY, this._settings, Meta.KeyBindingFlags.NONE,
      Shell.ActionMode.NORMAL, (_display, _window, binding) =>
        this._tiler.tileFocusedApplicationWindows(includesMinimizedWindows(binding), !usesLegacyOrder(binding)));
    Main.wm.addKeybinding(ALL_TILE_KEY, this._settings, Meta.KeyBindingFlags.NONE,
      Shell.ActionMode.NORMAL, (_display, _window, binding) =>
        this._tiler.tileAllWindows(includesMinimizedWindows(binding), !usesLegacyOrder(binding)));
    this._dbusObject = Gio.DBusExportedObject.wrapJSObject(DBUS_INTERFACE_XML, {
      TileWindowGroup: windowId => this._tiler.tileWindowGroup(windowId),
      TileWindowGroups: windowIds => this._tiler.tileWindowGroups(windowIds),
      TileWindowGroupAfterClose: windowId => this._tiler.tileWindowGroupAfterClose(windowId),
    });
    this._dbusObject.export(Gio.DBus.session, DBUS_OBJECT_PATH);
    this._dbusOwnerId = Gio.bus_own_name_on_connection(
      Gio.DBus.session, DBUS_BUS_NAME, Gio.BusNameOwnerFlags.NONE, null, null,
    );
    console.log(`${LOG_PREFIX}: enabled; focused-application and all-window tiling keybindings registered (Alt selects the legacy cycling order)`);
    print(undefined);
  }

  /**
   * Remove shortcuts, unexport D-Bus callbacks and release retained settings.
   * Parameters: this - GNOME extension instance.
   * Returns: undefined after releasing registered resources.
   */
  disable() {
    print(`AutomaticWindowTilingExtension.disable parameters this=${this}`);
    if (this._dbusOwnerId) {
      Gio.bus_unown_name(this._dbusOwnerId);
      this._dbusOwnerId = null;
    }
    if (this._dbusObject) {
      this._dbusObject.unexport();
      this._dbusObject = null;
    }
    Main.wm.removeKeybinding(TILE_KEY);
    Main.wm.removeKeybinding(ALL_TILE_KEY);
    this._tiler?.dispose();
    this._tiler = null;
    this._settings = null;
    console.log(`${LOG_PREFIX}: disabled; tiling keybinding removed`);
    print(undefined);
  }
}
