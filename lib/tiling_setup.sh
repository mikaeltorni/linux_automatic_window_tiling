#!/usr/bin/env bash
#
# tiling_setup.sh — install steps for the Automatic Window Tiling extension.
#
# The core install (awt_install_core) deploys the extension and enables it so
# tiling always works, regardless of which optional components the user selects.
# Each selectable component then writes its GSettings key(s) so its behavior is
# fully customizable without editing the extension source.
#
# Functions:
#   run_as_target            - run a command in the target user's session.
#   due_write_disable_user_extensions - write disable-user-extensions=false unless
#                              DISABLE_USER_EXTENSIONS=off (invalid rejected).
#   gsettings_array          - render one value as a gsettings string-array literal.
#   awt_set_strv             - write a string-array key on the bundled schema.
#   awt_install_core         - deploy, compile, and enable the extension (always).
#   awt_configure_keybinding - apply both tiling accelerators (AWT_BINDING and
#                              AWT_ALL_BINDING).
#   awt_configure_app_widths - set per-application preferred widths (AWT_APP_WIDTHS).
#   awt_configure_portrait_stacking - set the portrait minimum tile height.
#   awt_configure_kitty_tile_gap - set the Kitty console tile gap (AWT_KITTY_TILE_GAP).
#
# Required globals (exported by install.sh before sourcing this file):
#   SCRIPT_DIR TARGET_USER TARGET_UID TARGET_HOME RUNTIME_DIR USER_BUS
#   DISPLAY_VALUE EXTENSION_ID SCHEMA_ID TARGET_DIR

EXTENSION_ID="${EXTENSION_ID:-automatic-window-tiling@local}"
SCHEMA_ID="${SCHEMA_ID:-org.gnome.shell.extensions.automatic-window-tiling}"
BINDING_KEY="tile-focused-application-windows"
ALL_BINDING_KEY="tile-all-windows"
APP_WIDTHS_KEY="application-preferred-widths"
PORTRAIT_MIN_HEIGHT_KEY="portrait-minimum-tile-height"
KITTY_TILE_GAP_KEY="kitty-tile-gap"

# Defaults preserve the extension's built-in behavior. Override via the
# environment to customize a clean or scripted install.
AWT_BINDING="${AWT_BINDING:-<Super>t}"
AWT_ALL_BINDING="${AWT_ALL_BINDING:-<Super><Shift>t}"
AWT_APP_WIDTHS="${AWT_APP_WIDTHS:-kitty:1300}"
AWT_PORTRAIT_MIN_HEIGHT="${AWT_PORTRAIT_MIN_HEIGHT:-0}"
AWT_KITTY_TILE_GAP="${AWT_KITTY_TILE_GAP:-6}"

# Run a command inside the target user's session environment (HOME, D-Bus,
# display, runtime dir). Executes directly when already that user, otherwise
# re-enters through `sudo -H -u`.
# Arguments: $@ - the command and its arguments to execute.
# Returns: the wrapped command's exit status.
run_as_target() {
  local -a environment=(
    "HOME=$TARGET_HOME"
    "USER=$TARGET_USER"
    "LOGNAME=$TARGET_USER"
    "XDG_RUNTIME_DIR=$RUNTIME_DIR"
    "DBUS_SESSION_BUS_ADDRESS=$USER_BUS"
    "DISPLAY=$DISPLAY_VALUE"
  )

  if [[ "$(id -u)" -eq "$TARGET_UID" ]]; then
    env "${environment[@]}" "$@"
  else
    sudo -H -u "$TARGET_USER" env "${environment[@]}" "$@"
  fi
}

# due_write_disable_user_extensions — write
# `gsettings set org.gnome.shell disable-user-extensions false` for the target
# user, honoring the DISABLE_USER_EXTENSIONS installer env option: on (the
# default when unset) performs the write; off skips the write with a log line;
# any other value is rejected and nothing is written.
# Arguments: none.
# Returns: 0 when the write ran or was skipped; 2 when DISABLE_USER_EXTENSIONS
#   has an invalid value; otherwise the gsettings exit status.
due_write_disable_user_extensions() {
  local requested_state="${DISABLE_USER_EXTENSIONS:-on}"
  case "$requested_state" in
    on)
      run_as_target gsettings set org.gnome.shell disable-user-extensions false
      ;;
    off)
      installer_log "DISABLE_USER_EXTENSIONS=off: skipping org.gnome.shell disable-user-extensions=false write"
      return 0
      ;;
    *)
      installer_log "invalid DISABLE_USER_EXTENSIONS value '$requested_state' (expected on or off); nothing written"
      printf 'due_write_disable_user_extensions: invalid DISABLE_USER_EXTENSIONS value %s (expected on or off)\n' "$requested_state" >&2
      return 2
      ;;
  esac
}

# Render a single value as a gsettings string-array literal, escaping
# backslashes and single quotes so the result is safe to pass to `gsettings set`.
# Arguments: $@ - raw values to include in the array.
# Output: the literal `['<escaped>', ...]` on stdout.
# Returns: 0.
gsettings_array() {
  local value out="" sep=""
  for value in "$@"; do
    value="${value//\\/\\\\}"
    value="${value//\'/\\\'}"
    out+="${sep}'${value}'"
    sep=", "
  done
  printf '[%s]\n' "$out"
}

# Set a string-array key on the bundled schema in the target user's session.
# Arguments: $1 - key name; $2.. - array values.
# Returns: the gsettings exit status.
awt_set_strv() {
  local key="$1"; shift
  run_as_target gsettings --schemadir "$TARGET_DIR/schemas" set \
    "$SCHEMA_ID" "$key" "$(gsettings_array "$@")"
}

# Require the schema compiler and build/resolve the installation helper.
# Parameters: none. Returns: 0 with required tools ready, or 1 on failure.
awt_require_install_tools() {
  printf 'awt_require_install_tools parameters=none\n' >&2
  command -v glib-compile-schemas >/dev/null 2>&1 || {
    printf 'glib-compile-schemas is required (package: libglib2.0-bin).\n' >&2
    printf 'awt_require_install_tools return=1\n' >&2
    return 1
  }
  ensure_awt_bin || {
    printf 'awt_require_install_tools return=1\n' >&2
    return 1
  }
  printf 'awt_require_install_tools return=0\n' >&2
  return 0
}

# Deploy, compile and enable core only after prerequisites and enabled-list preparation succeed.
# Parameters: none. Returns: 0 on success; 1 when preparation or installation fails;
#   2 when DISABLE_USER_EXTENSIONS has an invalid value.
awt_install_core() {
  printf 'awt_install_core parameters=none\n' >&2
  local enabled enabled_with_extension rc
  awt_require_install_tools || { printf 'awt_install_core return=1\n' >&2; return 1; }
  enabled="$(run_as_target gsettings get org.gnome.shell enabled-extensions)" || {
    printf 'awt_install_core return=1\n' >&2; return 1;
  }
  enabled_with_extension="$(AWT_CURRENT="$enabled" awt_bin "$EXTENSION_ID")" || {
    printf 'awt_install_core return=1\n' >&2; return 1;
  }
  installer_log "installing extension files to $TARGET_DIR"
  if ! install -d "$TARGET_DIR/schemas" || ! install -m 0644 \
    "$SCRIPT_DIR/extension.js" \
    "$SCRIPT_DIR/layout.js" \
    "$SCRIPT_DIR/preferences.js" \
    "$SCRIPT_DIR/tiling.js" \
    "$SCRIPT_DIR/metadata.json" \
    "$SCRIPT_DIR/windows.js" \
    "$TARGET_DIR/" || ! install -m 0644 \
    "$SCRIPT_DIR/schemas/org.gnome.shell.extensions.automatic-window-tiling.gschema.xml" \
    "$TARGET_DIR/schemas/"; then
    printf 'awt_install_core return=1\n' >&2; return 1
  fi
  installer_log "compiling gsettings schema"
  glib-compile-schemas --strict "$TARGET_DIR/schemas" || {
    printf 'awt_install_core return=1\n' >&2; return 1;
  }
  if [[ "$(id -u)" -eq 0 ]]; then
    installer_log "setting extension ownership to $TARGET_USER:$TARGET_USER"
    chown -R "$TARGET_USER:$TARGET_USER" "$TARGET_DIR" || {
      printf 'awt_install_core return=1\n' >&2; return 1;
    }
  fi

  installer_log "ensuring user extensions stay enabled"
  due_write_disable_user_extensions || {
    rc=$?
    printf 'awt_install_core return=%s\n' "$rc" >&2; return "$rc";
  }

  installer_log "adding $EXTENSION_ID to enabled extensions"
  run_as_target gsettings set org.gnome.shell enabled-extensions "$enabled_with_extension" || {
    printf 'awt_install_core return=1\n' >&2; return 1;
  }

  # Best-effort in-place enable, dispatched in the BACKGROUND so it can never
  # block the installer. `gnome-extensions enable` is a synchronous D-Bus call
  # into GNOME Shell; against the session bus this runs under it can hang for
  # minutes on a fresh install (the running Shell has not loaded the just-copied
  # extension, or this is not the live session's bus). The enabled-extensions
  # write above already persists the choice — a live Shell auto-loads it on that
  # change, otherwise it activates on next login — so fire the live enable
  # detached and time-boxed purely as a convenience and continue immediately.
  # stdin/out/err are redirected so the backgrounded job never holds the
  # installer's pipe open.
  installer_log "dispatching background in-place extension enable (non-blocking)"
  run_as_target sh -c 'timeout 5 gnome-extensions enable "$1" >/dev/null 2>&1 </dev/null &' _ "$EXTENSION_ID" || true
  AWT_CORE_INSTALLED=1
  printf 'awt_install_core return=0\n' >&2
  return 0
}

# Install the extension and all default-on tunings without an external component runtime.
# Parameters: none; tunings come from parsed AWT_* values and existing defaults.
# Returns: 0 after installation, or the first failed operation's status.
awt_install_standalone() {
  printf 'awt_install_standalone parameters=none\n' >&2
  local operation result
  for operation in awt_install_core awt_configure_keybinding awt_configure_app_widths awt_configure_portrait_stacking awt_configure_kitty_tile_gap; do
    if "$operation"; then
      :
    else
      result=$?
      printf 'awt_install_standalone return=%s\n' "$result" >&2
      return "$result"
    fi
  done
  printf 'awt_install_standalone return=0\n' >&2
  return 0
}

# Match either modifier order in a GNOME accelerator list.
AWT_ALT_T_PATTERN='(^| )(<super><(alt|mod1)>|<(alt|mod1)><super>)t( |$)'

# Release the tiling shortcut from GNOME's terminal launcher without resetting other keys.
# Parameters: none. Returns: zero if absent or unchanged, otherwise the write status.
awt_release_terminal_shortcut() {
  printf 'awt_release_terminal_shortcut parameters=none\n' >&2
  local schema=org.gnome.settings-daemon.plugins.media-keys current item result=0
  local conflict=0 separator="', '"
  local -a retained=()
  if current="$(run_as_target gsettings get "$schema" terminal 2>/dev/null)" &&
     [[ "$current" == "['"*"']" ]]; then
    # GNOME prints accelerator names as a flat array of quoted strings.
    current="${current:2:-2}"
    while :; do
      item="${current%%"$separator"*}"
      if [[ "${item,,}" =~ $AWT_ALT_T_PATTERN ]]; then
        conflict=1
      else
        retained+=("$item")
      fi
      [[ "$current" != "$item" ]] || break
      current="${current#*"$separator"}"
    done
    if (( conflict )); then
      run_as_target gsettings set "$schema" terminal "$(gsettings_array "${retained[@]}")" || result=$?
    fi
  fi
  printf 'awt_release_terminal_shortcut return=%s\n' "$result" >&2
  return "$result"
}

# Write the chosen accelerator, its Ctrl variant and its Alt variant for one tiling scope.
#
# The Ctrl variant opts into including minimized windows. The Alt variant is the
# free-modifier combo (Alt is the one modifier the live keymap leaves free with
# Super+T); it selects the legacy focus-anchored cycling order, while every
# plain combo always sorts windows by their ID from top-left to top-right.
# Parameters: $1 - GSettings key; $2 - configured accelerator.
# Returns: the GSettings write status.
awt_set_tiling_accelerators() {
  printf 'awt_set_tiling_accelerators parameters key=%s accelerator=%s\n' "$1" "$2" >&2
  local key="$1" accelerator="$2" result=0
  local -a accelerators=("$accelerator")
  local lower="${accelerator,,}"
  local has_ctrl=0 has_alt=0
  case "$lower" in
    *'<control>'*|*'<ctrl>'*|*'<primary>'*) has_ctrl=1 ;;
  esac
  case "$lower" in
    *'<alt>'*|*'<mod1>'*) has_alt=1 ;;
  esac
  if [[ -n "$accelerator" && "$accelerator" != "disabled" ]]; then
    [[ "$has_ctrl" -eq 0 ]] && accelerators+=("<Control>$accelerator")
    if [[ "$has_alt" -eq 0 ]]; then
      local prefix="" key_token="$accelerator"
      if [[ "$accelerator" == *">"* ]]; then
        prefix="${accelerator%>*}>"
        key_token="${accelerator##*>}"
      fi
      local alt_accelerator="${prefix}<Alt>${key_token}"
      accelerators+=("$alt_accelerator")
      [[ "$has_ctrl" -eq 0 ]] && accelerators+=("<Control>$alt_accelerator")
    fi
  fi
  if [[ "${accelerators[*],,}" =~ $AWT_ALT_T_PATTERN ]]; then
    awt_release_terminal_shortcut || result=$?
  fi
  if (( result == 0 )); then
    awt_set_strv "$key" "${accelerators[@]}" || result=$?
  fi
  printf 'awt_set_tiling_accelerators return=%s\n' "$result" >&2
  return "$result"
}

# Apply the focused-app and monitor-wide accelerators through the shared capture
# helper when no scripted value was supplied; write both GSettings keys.
# Parameters: none; values come from AWT_BINDING, AWT_ALL_BINDING and the shared
# capture helper. Returns: the status from the final GSettings write.
awt_configure_keybinding() {
  printf 'awt_configure_keybinding parameters=none\n' >&2
  local result
  if [[ -z "${AWT_BINDING_EXPLICIT:-}" ]] && declare -F isc_capture_hotkey >/dev/null 2>&1; then
    AWT_BINDING="$(isc_capture_hotkey TILING_HOTKEY "$AWT_BINDING" "automatic window tiling")"
  elif [[ -t 0 && -z "${AWT_BINDING_EXPLICIT:-}" ]]; then
    local typed
    read -r -p "Tiling accelerator [${AWT_BINDING}]: " typed || typed=""
    [[ -n "$typed" ]] && AWT_BINDING="$typed"
  fi
  if [[ -z "${AWT_ALL_BINDING_EXPLICIT:-}" ]] && declare -F isc_capture_hotkey >/dev/null 2>&1; then
    AWT_ALL_BINDING="$(isc_capture_hotkey TILING_ALL_HOTKEY "$AWT_ALL_BINDING" "monitor-wide window tiling")"
  elif [[ -t 0 && -z "${AWT_ALL_BINDING_EXPLICIT:-}" ]]; then
    local typed_all
    read -r -p "Monitor-wide tiling accelerator [${AWT_ALL_BINDING}]: " typed_all || typed_all=""
    [[ -n "$typed_all" ]] && AWT_ALL_BINDING="$typed_all"
  fi
  installer_log "applying accelerator $AWT_BINDING for $BINDING_KEY"
  awt_set_tiling_accelerators "$BINDING_KEY" "$AWT_BINDING" || {
    result=$?
    printf 'awt_configure_keybinding return=%s\n' "$result" >&2
    return "$result"
  }
  installer_log "applying accelerator $AWT_ALL_BINDING for $ALL_BINDING_KEY"
  awt_set_tiling_accelerators "$ALL_BINDING_KEY" "$AWT_ALL_BINDING"
  result=$?
  printf 'awt_configure_keybinding return=%s\n' "$result" >&2
  return "$result"
}

# awt_configure_app_widths — set per-application preferred tile widths from the
# comma/space-separated AWT_APP_WIDTHS list (entries of the form name:width).
# Returns: the gsettings exit status.
awt_configure_app_widths() {
  local -a widths=()
  local entry
  for entry in ${AWT_APP_WIDTHS//,/ }; do
    [[ -n "$entry" ]] && widths+=("$entry")
  done
  installer_log "applying per-application preferred widths: ${widths[*]:-<none>}"
  awt_set_strv "$APP_WIDTHS_KEY" "${widths[@]}"
}

# awt_configure_portrait_stacking — set the portrait minimum tile height from
# AWT_PORTRAIT_MIN_HEIGHT (0 or less means pure single-column vertical stacking).
# Returns: the gsettings exit status.
awt_configure_portrait_stacking() {
  installer_log "applying portrait minimum tile height: $AWT_PORTRAIT_MIN_HEIGHT"
  run_as_target gsettings --schemadir "$TARGET_DIR/schemas" set \
    "$SCHEMA_ID" "$PORTRAIT_MIN_HEIGHT_KEY" "$AWT_PORTRAIT_MIN_HEIGHT"
}

# Set the Kitty console tile gap from AWT_KITTY_TILE_GAP (default 6px; 0/off disables).
# Parameters: none; reads AWT_KITTY_TILE_GAP from the environment.
# Returns: 0 on success; 2 when AWT_KITTY_TILE_GAP has an invalid value; otherwise gsettings status.
awt_configure_kitty_tile_gap() {
  printf 'awt_configure_kitty_tile_gap parameters=none\n' >&2
  local raw="${AWT_KITTY_TILE_GAP:-6}" normalized gap result=0
  normalized="${raw,,}"
  case "$normalized" in
    off|false|no) gap=0 ;;
    on|true|yes) gap=6 ;;
    *)
      if [[ "$normalized" =~ ^[0-9]+$ ]]; then
        gap="$normalized"
      else
        installer_log "invalid AWT_KITTY_TILE_GAP value '$raw' (expected non-negative integer, on, or off); nothing written"
        printf 'awt_configure_kitty_tile_gap: invalid AWT_KITTY_TILE_GAP value %s (expected non-negative integer, on, or off)\n' "$raw" >&2
        printf 'awt_configure_kitty_tile_gap return=2\n' >&2
        return 2
      fi
      ;;
  esac
  installer_log "applying Kitty console tile gap: ${gap}px"
  run_as_target gsettings --schemadir "$TARGET_DIR/schemas" set \
    "$SCHEMA_ID" "$KITTY_TILE_GAP_KEY" "$gap" || result=$?
  printf 'awt_configure_kitty_tile_gap return=%s\n' "$result" >&2
  return "$result"
}

###############################################################################
# Detection and uninstall (component lifecycle)
###############################################################################
# Each component writes one key on the bundled extension's GSettings schema. A
# component is "installed" when that schema is present (so the key applies);
# uninstalling resets the key to the schema default. The mandatory extension
# deploy/enable is core and is never removed by a component uninstall.

# awt_schema_dir: resolve the deployed extension schema dir without relying on
# globals that are only set during the core install pass.
awt_schema_dir() {
  printf '%s\n' "${TARGET_HOME:-$HOME}/.local/share/gnome-shell/extensions/$EXTENSION_ID/schemas"
}

# awt_schema_present: true when the bundled extension schema is readable.
awt_schema_present() {
  run_as_target gsettings --schemadir "$(awt_schema_dir)" \
    get "$SCHEMA_ID" "$BINDING_KEY" >/dev/null 2>&1
}

# awt_reset: reset one extension schema key to its default. Best-effort.
awt_reset() {
  run_as_target gsettings --schemadir "$(awt_schema_dir)" \
    reset "$SCHEMA_ID" "$1" 2>/dev/null || true
}

detect_awt_keybinding()        { awt_schema_present; }
detect_awt_app_widths()        { awt_schema_present; }
detect_awt_portrait_stacking() { awt_schema_present; }
# Detect whether the kitty_tile_gap component schema is present.
# Parameters: none. Returns: 0 when schema is readable, nonzero otherwise.
detect_awt_kitty_tile_gap() {
  printf 'detect_awt_kitty_tile_gap parameters=none\n' >&2
  local result=0
  awt_schema_present || result=$?
  printf 'detect_awt_kitty_tile_gap return=%s\n' "$result" >&2
  return "$result"
}

uninstall_awt_keybinding()        { installer_log "resetting $BINDING_KEY and $ALL_BINDING_KEY"; awt_reset "$BINDING_KEY"; awt_reset "$ALL_BINDING_KEY"; }
uninstall_awt_app_widths()        { installer_log "resetting $APP_WIDTHS_KEY";        awt_reset "$APP_WIDTHS_KEY"; }
uninstall_awt_portrait_stacking() { installer_log "resetting $PORTRAIT_MIN_HEIGHT_KEY"; awt_reset "$PORTRAIT_MIN_HEIGHT_KEY"; }
# Reset the Kitty console tile gap key to its schema default.
# Parameters: none. Returns: 0.
uninstall_awt_kitty_tile_gap() {
  printf 'uninstall_awt_kitty_tile_gap parameters=none\n' >&2
  installer_log "resetting $KITTY_TILE_GAP_KEY"
  awt_reset "$KITTY_TILE_GAP_KEY"
  printf 'uninstall_awt_kitty_tile_gap return=0\n' >&2
  return 0
}
