"""Shared Node harness helpers for the split install and extension test modules.

These helpers evaluate the real extension and window/layout modules with
caller-supplied GNOME fakes; they hold no test cases themselves.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from js_runtime import GJS_PRINT_SHIM, collect_modules


ROOT = Path(__file__).resolve().parent.parent
WINDOW_MODULE = ROOT / "windows.js"

def _extract_function(source, function_name):
    """Slice a named JavaScript function out of source by brace matching.

    Tests evaluate only the pure function body so they do not depend on Node's
    module handling matching the GNOME Shell runtime.
    """
    marker = f"function {function_name}("
    start = source.index(marker)
    brace = source.index("{", start)
    depth = 0
    for end in range(brace, len(source)):
        if source[end] == "{":
            depth += 1
        elif source[end] == "}":
            depth -= 1
            if depth == 0:
                return source[start : end + 1]
    raise AssertionError(f"could not locate end of {function_name}")


def _run_javascript(source, body):
    """Evaluate JavaScript and parse the final result after diagnostic prints.

    Parameters: source - runtime functions; body - public invocation and final JSON output.
    Returns: the independently asserted JSON result.
    """
    print(f"source={source}, body={body}")
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to evaluate JavaScript helpers")

    completed = subprocess.run(
        [node, "-e", f"{source}\n{body}"],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(completed.stdout.strip().splitlines()[-1])
    print(result)
    return result


def _run_window_helpers(function_names, body):
    """Evaluate the window module graph with named helpers and GNOME fakes.

    Parameters: function_names - requested window helpers; body - caller-provided JS invocation.
    Returns: the parsed JSON result.
    """
    print(f"function_names={function_names}, body={body}")
    source = WINDOW_MODULE.read_text()
    for name in function_names:
        assert f"function {name}(" in source, name
    functions = "\n".join(collect_modules(WINDOW_MODULE, set()))
    result = _run_javascript(GJS_PRINT_SHIM + functions, body)
    print(result)
    return result


def _choose_grid(window_count, width, height, preferred_width):
    """Run the actual grid module with a landscape or portrait work area.

    Parameters: window_count - window count; width - work-area width; height - work-area height; preferred_width - optional width preference.
    Returns: the selected grid dimensions.
    """
    print(f"window_count={window_count}, width={width}, height={height}, preferred_width={preferred_width}")
    result = _run_layout_module(
        f"console.log(JSON.stringify(chooseGrid({window_count}, "
        f"{{ x: 0, y: 0, width: {width}, height: {height} }}, {json.dumps(preferred_width)})));"
    )
    print(result)
    return result


def _calculate_tile_rect(index, rows, columns, width, height, x=0, y=0, tile_gap=0):
    """Run the extension's calculateTileRect via node and return its result.

    Parameters: index - cell index; rows - grid rows; columns - grid columns;
    width - work-area width; height - work-area height; x - work-area x origin;
    y - work-area y origin; tile_gap - optional pixel gap between tiles and edges.
    Returns: calculated tile bounds dictionary.
    """
    print(f"index={index}, rows={rows}, columns={columns}, width={width}, height={height}, x={x}, y={y}, tile_gap={tile_gap}")
    result = _run_layout_module(
        f"console.log(JSON.stringify(calculateTileRect({index}, {rows}, {columns}, "
        f"{{ x: {x}, y: {y}, width: {width}, height: {height} }}, {tile_gap})));"
    )
    print(result)
    return result


def _choose_grid_portrait(window_count, width, height, portrait_min_height):
    """Read portrait wrapping from the actual grid module.

    Parameters: window_count - window count; width - work-area width; height - work-area height; portrait_min_height - optional wrapping height.
    Returns: the selected grid dimensions.
    """
    print(f"window_count={window_count}, width={width}, height={height}, portrait_min_height={portrait_min_height}")
    result = _run_layout_module(
        f"console.log(JSON.stringify(chooseGrid({window_count}, "
        f"{{ x: 0, y: 0, width: {width}, height: {height} }}, null, {json.dumps(portrait_min_height)})));"
    )
    print(result)
    return result


def _run_layout_module(body):
    """Evaluate the layout module with a GJS print shim.
    Parameters: body - JavaScript test invocation.
    Returns: decoded result.
    """
    print(f"body={body}")
    source = (ROOT / "layout.js").read_text(encoding="utf-8").replace("export function", "function")
    result = _run_javascript(GJS_PRINT_SHIM + source, body)
    print(result)
    return result


def _detect_tiled_order(frames, rows, columns, width, height):
    """Run detectTiledOrder against the given frames and grid."""
    return _run_layout_module(
        f"console.log(JSON.stringify(detectTiledOrder("
        f"{json.dumps(frames)}, {rows}, {columns},"
        f" {{ x: 0, y: 0, width: {width}, height: {height} }})));"
    )
