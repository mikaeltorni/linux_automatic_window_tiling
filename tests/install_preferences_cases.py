"""Tiling-preferences parsing checks (split from test_install.py)."""

from js_runtime import GJS_PRINT_SHIM, run_extension

from install_harness import ROOT, WINDOW_MODULE, _extract_function, _run_javascript

def test_parse_application_preferred_widths_skips_malformed_entries():
    """Preserve effective width preferences when malformed entries are rejected by the operation.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    result = run_extension("const Extension = class {};", """
const settings = {
  get_strv: () => ['kitty:1300', 'firefox:900', 'nocolon', 'zero:0', 'negative:-5', 'bad:width'],
  get_int: () => 0,
};
console.log(JSON.stringify(readTilingPreferences(settings).widthMatchers));
""")
    assert result == [
        {"match": "kitty", "preferredWidth": 1300},
        {"match": "firefox", "preferredWidth": 900},
    ]
    print(None)


def test_get_application_preferred_width_matches_identifier_suffix():
    """Use the shared kitty group for effective width lookup.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    window_source = WINDOW_MODULE.read_text(encoding="utf-8")
    extension_source = (ROOT / "preferences.js").read_text(encoding="utf-8")
    functions = "\n".join(
        [
            _extract_function(window_source, "getTileGroupKey"),
            _extract_function(extension_source, "getApplicationPreferredWidth"),
        ]
    )
    result = _run_javascript(
        GJS_PRINT_SHIM + functions,
        """
const matchers = [{ match: 'kitty', preferredWidth: 1300 }];
console.log(JSON.stringify({
  prefixed: getApplicationPreferredWidth('wm-class:kitty', matchers),
  bare: getApplicationPreferredWidth('kitty', matchers),
  agentCca: getApplicationPreferredWidth('wm-class:kitty-agent-cca', matchers),
  agentGa: getApplicationPreferredWidth('wm-class:kitty-agent-ga', matchers),
  other: getApplicationPreferredWidth('wm-class:firefox', matchers),
  nonString: getApplicationPreferredWidth(null, matchers),
}));
""",
    )

    assert result == {
        "prefixed": 1300,
        "bare": 1300,
        "agentCca": 1300,
        "agentGa": 1300,
        "other": None,
        "nonString": None,
    }
    print(None)
