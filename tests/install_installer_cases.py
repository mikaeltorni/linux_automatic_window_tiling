"""Installer, schema and component-manifest contract checks (split from test_install.py)."""

from install_harness import ROOT

def test_schema_binding_default_matches_installer_default():
    """The schema default is the fallback for a deselected `keybinding` component.

    This test previously required an empty `[]` default so that the installer
    stayed the only source of the accelerator. That made the always-on extension
    core inert whenever the optional `keybinding` component was deselected, so
    the default now mirrors AWT_BINDING instead. The installer remains
    authoritative when the component runs: it is still the only place that
    writes the key, and an explicit --binding/AWT_BINDING override still wins
    (see test_bare_binding_runs_default_components_non_interactively).
    """
    schema = (
        ROOT
        / "schemas"
        / "org.gnome.shell.extensions.automatic-window-tiling.gschema.xml"
    ).read_text(encoding="utf-8")

    assert '<key name="tile-focused-application-windows"' in schema
    assert "<default>['&lt;Super&gt;t', '&lt;Control&gt;&lt;Super&gt;t', '&lt;Super&gt;&lt;Alt&gt;t', '&lt;Control&gt;&lt;Super&gt;&lt;Alt&gt;t']</default>" in schema
    assert '<key name="tile-all-windows"' in schema
    assert "<default>['&lt;Super&gt;&lt;Shift&gt;t', '&lt;Control&gt;&lt;Super&gt;&lt;Shift&gt;t', '&lt;Super&gt;&lt;Shift&gt;&lt;Alt&gt;t', '&lt;Control&gt;&lt;Super&gt;&lt;Shift&gt;&lt;Alt&gt;t']</default>" in schema

    # The installer, not the schema, still performs every write of the key.
    setup = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")
    assert 'AWT_BINDING="${AWT_BINDING:-<Super>t}"' in setup
    assert 'AWT_ALL_BINDING="${AWT_ALL_BINDING:-<Super><Shift>t}"' in setup


def test_schema_exposes_customizable_keys():
    schema = (
        ROOT
        / "schemas"
        / "org.gnome.shell.extensions.automatic-window-tiling.gschema.xml"
    ).read_text(encoding="utf-8")

    assert '<key name="application-preferred-widths"' in schema
    assert "<default>['kitty:1300']</default>" in schema
    assert '<key name="portrait-minimum-tile-height"' in schema
    assert "<default>0</default>" in schema


def test_all_window_binding_is_applied_with_the_existing_binding_component():
    setup = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")

    assert 'ALL_BINDING_KEY="tile-all-windows"' in setup
    assert 'awt_set_tiling_accelerators "$ALL_BINDING_KEY" "$AWT_ALL_BINDING"' in setup
    assert 'awt_reset "$ALL_BINDING_KEY"' in setup
    assert "AWT_ALL_BINDING" in setup


def test_installer_parses_binding_and_routes_through_component_framework():
    """Keep installer parsing and core execution delegated to their owning layers.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")

    assert 'parse_binding "$@"' in installer
    assert 'source "$SCRIPT_DIR/lib/installer_logging.sh"' in installer
    assert "installer_log" in installer
    assert "--binding" in installer
    assert 'TARGET_USER="${SUDO_USER:-${TARGET_USER:-$USER}}"' in installer
    # Core deployment belongs to the framework's install-only hook.
    assert 'source "$SCRIPT_DIR/lib/tiling_setup.sh"' in installer
    manifest = (ROOT / "installer/components.sh").read_text(encoding="utf-8")
    assert "ISC_CORE=awt_install_core" in manifest
    assert "isc_activate_components" in installer
    assert 'source "$SCRIPT_DIR/installer/components.sh"' in installer
    assert 'operation=component_main' in installer
    assert '"$operation" "${FRAMEWORK_ARGS[@]}"' in installer
    print(None)


def test_bare_binding_runs_default_components_non_interactively():
    """A delegated bare-binding call must not drop into the interactive menu.

    linux_hotkey_setup invokes this installer with only the tiling binding and no
    component selection. Without a selection flag, component_main opens its TTY
    submenu and blocks on keyboard input, hanging the whole master run. A bare or
    explicit binding with no framework selection must therefore default to
    --default and install non-interactively.
    """
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")

    assert "AWT_BINDING_EXPLICIT" in installer
    assert "${#FRAMEWORK_ARGS[@]} -eq 0" in installer
    assert "FRAMEWORK_ARGS=(--default)" in installer


def test_setup_library_deploys_and_applies_settings():
    setup = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")

    assert "gsettings_array" in setup
    assert '"$SCHEMA_ID" "$key"' in setup
    assert 'if [[ "$(id -u)" -eq "$TARGET_UID" ]]' in setup
    assert '"$SCRIPT_DIR/layout.js"' in setup
    assert '"$SCRIPT_DIR/windows.js"' in setup


def test_component_manifest_lists_customizable_features():
    manifest = (ROOT / "installer" / "components.sh").read_text(encoding="utf-8")

    assert 'ISC_REPO_NAME="linux_automatic_window_tiling"' in manifest
    for component_id, function in (
        ("keybinding", "awt_configure_keybinding"),
        ("per_app_widths", "awt_configure_app_widths"),
        ("portrait_stacking", "awt_configure_portrait_stacking"),
        ("kitty_tile_gap", "awt_configure_kitty_tile_gap"),
    ):
        assert component_id in manifest
        assert function in manifest
    # Every component is default-on so a plain install keeps built-in behavior.
    assert "|off|" not in manifest


def test_installer_logs_meaningful_install_phases():
    installer = (ROOT / "install.sh").read_text(encoding="utf-8")
    setup = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")
    logging_helper = (ROOT / "lib" / "installer_logging.sh").read_text(
        encoding="utf-8"
    )

    assert 'installer_log "resolving target user' in installer
    expected_setup_messages = [
        "installing extension files",
        "compiling gsettings schema",
        "applying accelerator",
        "ensuring user extensions stay enabled",
        "adding $EXTENSION_ID to enabled extensions",
        "dispatching background in-place extension enable",
    ]

    assert "automatic-window-tiling installer:" in logging_helper
    assert "log_step" not in installer
    for message in expected_setup_messages:
        assert f'installer_log "{message}' in setup


def test_in_place_enable_is_non_blocking():
    """The best-effort live enable must never block the installer.

    `gnome-extensions enable` is a synchronous D-Bus call into GNOME Shell and
    can hang for minutes on a fresh install or an unresponsive session, so it is
    dispatched in the background (time-boxed, with stdio detached). The extension
    is already persisted in enabled-extensions and loads on next login.
    """
    setup = (ROOT / "lib" / "tiling_setup.sh").read_text(encoding="utf-8")

    assert "timeout 5 gnome-extensions enable" in setup
    # Must be backgrounded with stdio detached so it cannot hold the pipe open.
    assert ">/dev/null 2>&1 </dev/null &" in setup
    # And must not run a synchronous foreground enable.
    assert "run_as_target gnome-extensions enable" not in setup
