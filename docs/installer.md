# GNOME Shell window tiling installer reference

[Back to the README](../README.md)

## Standalone installation

From the repository directory, install as the desktop user without sudo:

```bash
bash install.sh --standalone
```

Select both shortcuts independently during installation:

```bash
bash install.sh --standalone --binding '<Super>t' --all-binding '<Super><Shift>t'
```

Standalone mode deploys the complete extension and configures both shortcuts,
application widths, and portrait wrapping. It accepts the `AWT_*` [environment variables](configuration.md#environment-variable-reference), and `--default` / `--all` are optional aliases for
that complete installation. On a terminal, omitted shortcuts can be typed at
the prompts; non-interactive runs use defaults or supplied values.
Use `bash install.sh --standalone --help` for usage.

## Component-menu installation

Omit `--standalone` to use the included component menu and
selection/configuration controls. The core is installed when applying
a selection, including an empty selection; queries and uninstall never deploy
or enable the extension. The legacy positional accelerator installs defaults:

```bash
bash install.sh '<Super>t'
bash install.sh --binding '<Control><Alt>t'
bash install.sh --binding '<Super>t' --all-binding '<Super><Shift>t'
```

The equivalent `--binding=<accelerator>` and
`--all-binding=<accelerator>` forms are also accepted. The legacy positional
accelerator remains an alias for `--binding`.

The same choices work in scripted standalone or bundle installs through
environment overrides:

```bash
AWT_BINDING='<Super>t' AWT_ALL_BINDING='<Super><Shift>t' bash install.sh --default
```

For press-to-capture on a terminal, enable the shared capture UI for this
component install through the shared framework:

```bash
ISC_HOTKEY_INTERACTIVE=1 bash install.sh --select keybinding
```

The master bundle passes `AWT_BINDING` / `AWT_ALL_BINDING` overrides through to
this installer. Explicit values bypass interactive capture.

Component-framework flags select exactly what to configure:

```bash
bash install.sh                      # interactive component menu on a TTY
bash install.sh --default            # all default-on components, no prompts
bash install.sh --all                # every component, no prompts
bash install.sh --select keybinding  # only the listed component ids
bash install.sh --list-components    # id<TAB>label<TAB>default, for tooling
bash install.sh --export-selection   # export current component selection
bash install.sh --help              # print installer help
```

`--select`, `--reconfigure`, `--uninstall`, `--config`, and
`--configure-component` also accept `--option=value` syntax. Framework controls
are intentionally separate from `--standalone`; combining them is rejected
before changing the desktop.

Advanced framework queries include `--list-configurable-components`,
`--list-select-configure-components`, and `--list-component-config-values`.
`--configure-component ID` opens a component's registered configuration screen
when one exists; this repository currently exposes its tunings through the
environment and shortcut capture. Use `--config NAME.json` to select an
`installation_configs/` profile, `--export-selection` to export its selection,
and `--auth` to enable the framework's authentication option.

## Reconfigure and uninstall components

Framework modes track component configuration and support reapplying or
resetting it:

```bash
bash install.sh --detect            # show each component as installed|absent
bash install.sh --reconfigure a,b   # re-apply (idempotent) these component ids
bash install.sh --uninstall a,b     # uninstall these component ids
```

Component uninstall resets its settings to schema defaults; it does not remove
the mandatory extension core. This applies only to the framework/menu path.
To disable or remove the user extension itself, including a standalone install:

```bash
gnome-extensions disable automatic-window-tiling@local
gnome-extensions uninstall automatic-window-tiling@local
```

In the interactive menu (run `bash install.sh` on a terminal, or via the master
installer), already-installed components show a green `✓`. Select one with
**space** to **reconfigure** it (`~`), press **`u`** to mark it for **uninstall**
(`✗`), or press **`r`** to reconfigure every installed component at once. Detection
uses a live check where deterministic and otherwise an install receipt under
`${XDG_STATE_HOME:-~/.local/state}/isc/receipts/`; a component without a reversal
step simply clears that receipt on uninstall.

## Mt_stack bundle installation

The `installation_scripts` master installer clones this repository and runs it
directly before `linux_hotkey_setup`. It exposes this installer's
`keybinding` component in the repository selection menu. Configure both hotkeys
for the bundle with:

```bash
sudo env AWT_BINDING='<Super>t' AWT_ALL_BINDING='<Super><Shift>t' bash install.sh
```

The same accelerator options are available without the bundle through
`bash install.sh --standalone`.
## Installer command reference

Run these commands from this checkout. The component IDs printed by discovery
are the same IDs used by the terminal menu and programmatic actions.

| Command | Behavior |
| --- | --- |
| `bash install.sh` | Open component selection on a terminal; use the default/config selection otherwise. |
| `bash install.sh --help` | Show accepted options (`-h` is equivalent). |
| `bash install.sh --list-components` | Print component IDs, labels and defaults. |
| `bash install.sh --default` | Apply default-on components. |
| `bash install.sh --all` | Apply every component. |
| `bash install.sh --select ID,...` | Apply exactly the named components. |
| `bash install.sh --reconfigure ID,...` | Reapply those components through the same install operations. |
| `bash install.sh --uninstall ID,...` | Run the selected removal operations. |
| `bash install.sh --detect` | Print `ID<TAB>installed` or `ID<TAB>absent`. |
| `bash install.sh --export-selection` | Print selection JSON without applying it. |

The shared interface also accepts `--config NAME` (an installation JSON name
or path) and `--auth` (explicit permission for authenticated component actions).
`--config=NAME`, `--select=ID,...`, `--reconfigure=ID,...`,
`--uninstall=ID,...` and `--configure-component=ID` are equivalent forms.
Advanced discovery is available through `--list-configurable-components`,
`--list-select-configure-components` and `--list-component-config-values`;
`--configure-component ID` opens an available nested screen. Atomic owners
return empty advanced listings and reject unavailable nested configuration.

Explicit `--select ""` selects no optional components; a defined mandatory core
or installation preflight still runs. `--uninstall ""` is a no-op. Unknown or
duplicate IDs, missing operands and conflicting modes reject before component
installation/removal. Help, discovery, detection and export perform no installation.
Cancelling the component menu performs no install/removal. Configuration screens
may save their own settings when explicitly accepted.

The shared terminal screen uses arrows to move, Space to toggle, Enter to
apply and `q`/Escape to cancel; installed components support `u` for removal.
A right-arrow detail action appears where the owner provides configuration.
Removal-only selections skip core installation.

The licensed `.installer-support/` package is generated by
`linux_installation_scripts_functions`; `manifest.json` records provenance and
SHA-256 hashes, and `LICENSE.md` retains the MIT grant. It is a shared library
subset, not an application checkout. The default bootstrap requires no private
download or sibling repository. Explicit `ISC_COMPONENT_LIB_DIR` /
`ISC_FUNCTIONS_DIR` overrides remain available for development and the old setup
chain. Regenerate support from its owner rather than editing copies. Bash and
Python 3 are needed for this library; project build/runtime requirements above
still apply.

For example, inspect IDs first, then use the same ID with either interface:

```bash
bash install.sh --list-components
bash install.sh --select keybinding
bash install.sh --detect
bash install.sh --uninstall keybinding
```

## Installer support package

This project's root `install.sh` is also used by the public `mt_stack` hub from
a separate checkout. The installer carries its required MIT menu/runtime support
in `.installer-support/`, so a standalone install needs no private framework
repository, private credentials, populated framework cache or hub checkout.
Keep that directory with the source when installing from an archive.

```bash
bash install.sh --list-components
bash install.sh --export-selection
bash install.sh
```

The component interface and options documented above work the same way from the hub;
`ISC_FUNCTIONS_DIR` is an explicit support override. Run
`python3 tests/check_standalone_public.py` to check discovery and selection JSON
with downloads blocked.
