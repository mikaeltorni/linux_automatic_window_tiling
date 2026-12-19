"""Grid, tile-rect and tiling-order checks (split from test_install.py)."""

from install_harness import (
    _calculate_tile_rect,
    _choose_grid,
    _choose_grid_portrait,
    _detect_tiled_order,
    _run_layout_module,
)

def test_portrait_minimum_height_is_configurable():
    # The default (non-positive minimum) keeps every window in a single,
    # full-height column stacked top to bottom on a portrait monitor.
    assert _choose_grid_portrait(3, 2160, 3840, 0) == {"rows": 3, "columns": 1}
    # Two windows stack as top and bottom, never side by side.
    assert _choose_grid_portrait(2, 2160, 3840, None) == {"rows": 2, "columns": 1}
    # A positive minimum wraps windows into side-by-side columns once a column
    # would fall below that height: 1080px fits 3 rows on a 3840px-tall monitor,
    # so the 4th window wraps to the right.
    assert _choose_grid_portrait(4, 2160, 3840, 1080) == {"rows": 3, "columns": 2}


def test_preferred_width_drives_three_columns_on_4k():
    # 4K width (3840px) with a 1300px preferred width places three windows
    # side by side: ceil(3840 / 1300) == 3.
    assert _choose_grid(3, 3840, 2160, 1300) == {"rows": 1, "columns": 3}


def test_preferred_width_wraps_extra_windows_to_new_rows():
    # Perfect-square counts stay balanced even when preferred width would allow
    # a wider grid with empty cells.
    assert _choose_grid(4, 3840, 2160, 1300) == {"rows": 2, "columns": 2}
    # Non-square counts keep the preferred column density and wrap rows.
    assert _choose_grid(7, 3840, 2160, 1300) == {"rows": 3, "columns": 3}


def test_preferred_width_never_exceeds_window_count():
    # Two windows use two columns, not three columns with an empty cell.
    assert _choose_grid(2, 3840, 2160, 1300) == {"rows": 1, "columns": 2}


def test_two_tiles_expand_to_fill_available_width():
    left = _calculate_tile_rect(0, 1, 2, 3840, 2160)
    right = _calculate_tile_rect(1, 1, 2, 3840, 2160)

    assert left == {"x": 0, "y": 0, "width": 1920, "height": 2160}
    assert right == {"x": 1920, "y": 0, "width": 1920, "height": 2160}
    assert left["width"] + right["width"] == 3840


def test_portrait_monitor_stacks_vertically_by_default():
    # On a portrait monitor windows stack top to bottom in one full-height
    # column; they are never placed side by side unless a positive minimum is set.
    assert _choose_grid_portrait(2, 2160, 3840, None) == {"rows": 2, "columns": 1}
    assert _choose_grid_portrait(3, 2160, 3840, None) == {"rows": 3, "columns": 1}
    # A third window continues below rather than being cut in half: three equal
    # rows, no side-by-side wrap.
    assert _choose_grid_portrait(3, 2160, 3840, 0) == {"rows": 3, "columns": 1}


def test_portrait_monitor_wraps_into_columns_only_with_positive_minimum():
    # With a positive minimum, a column wraps to the right once it would drop
    # below that height, so many windows stay usable instead of becoming slivers.
    assert _choose_grid_portrait(4, 2160, 3840, 1080) == {"rows": 3, "columns": 2}
    assert _choose_grid_portrait(5, 2160, 3840, 1080) == {"rows": 3, "columns": 2}
    assert _choose_grid_portrait(6, 2160, 3840, 1080) == {"rows": 3, "columns": 2}


def test_narrow_portrait_monitor_keeps_single_column():
    # With no minimum a narrow portrait monitor stacks windows vertically.
    assert _choose_grid_portrait(2, 1200, 1920, None) == {"rows": 2, "columns": 1}
    # A positive minimum taller than the monitor allows only one row, so the
    # windows fall back to side by side rather than being squeezed in height.
    assert _choose_grid_portrait(2, 1200, 1920, 1080) == {"rows": 1, "columns": 2}


def test_without_preferred_width_falls_back_to_aspect_grid():
    # No preferred width: two windows tile side by side.
    assert _choose_grid(2, 3840, 2160, None) == {"rows": 1, "columns": 2}


def test_non_positive_preferred_width_uses_balanced_grid():
    assert _choose_grid(4, 3840, 2160, 0) == {"rows": 2, "columns": 2}
    assert _choose_grid(4, 3840, 2160, -1) == {"rows": 2, "columns": 2}


def test_tile_rect_preserves_work_area_offset():
    assert _calculate_tile_rect(1, 1, 2, 1000, 800, x=50, y=30) == {
        "x": 550,
        "y": 30,
        "width": 500,
        "height": 800,
    }


def test_tile_rects_cover_uneven_work_area_without_gaps():
    tiles = [
        _calculate_tile_rect(index, 1, 3, 1000, 800)
        for index in range(3)
    ]

    assert [tile["width"] for tile in tiles] == [333, 333, 334]
    assert tiles[0]["x"] == 0
    assert tiles[1]["x"] == tiles[0]["x"] + tiles[0]["width"]
    assert tiles[2]["x"] == tiles[1]["x"] + tiles[1]["width"]
    assert tiles[2]["x"] + tiles[2]["width"] == 1000


def test_calculate_tile_rect_applies_uniform_outer_and_inner_gap():
    """Reserve uniform monitor-edge and inter-tile gaps when tile_gap is positive.

    Parameters: none.
    Returns: None.
    """
    print("parameters=none")
    single = _calculate_tile_rect(0, 1, 1, 1000, 800, x=10, y=20, tile_gap=6)
    assert single == {"x": 16, "y": 26, "width": 988, "height": 788}

    grid = [_calculate_tile_rect(i, 2, 2, 1000, 800, x=10, y=20, tile_gap=6) for i in range(4)]
    assert grid[0]["x"] == 16
    assert grid[0]["y"] == 26
    assert grid[1]["x"] - (grid[0]["x"] + grid[0]["width"]) == 6
    assert grid[1]["x"] + grid[1]["width"] == 1004
    assert grid[2]["y"] - (grid[0]["y"] + grid[0]["height"]) == 6
    assert grid[2]["y"] + grid[2]["height"] == 814
    assert grid[3]["x"] == grid[1]["x"]
    assert grid[3]["y"] == grid[2]["y"]
    print(None)


def test_detect_tiled_order_maps_windows_to_their_cells():
    frames = [
        {"x": 500, "y": 0, "width": 500, "height": 800},
        {"x": 0, "y": 0, "width": 500, "height": 800},
    ]

    assert _detect_tiled_order(frames, 1, 2, 1000, 800) == [1, 0]


def test_detect_tiled_order_tolerates_small_size_deviations():
    frames = [
        {"x": 0, "y": 0, "width": 490, "height": 792},
        {"x": 500, "y": 8, "width": 500, "height": 790},
    ]

    assert _detect_tiled_order(frames, 1, 2, 1000, 800) == [0, 1]


def test_detect_tiled_order_returns_null_for_untiled_windows():
    frames = [
        {"x": 0, "y": 0, "width": 1000, "height": 800},
        {"x": 120, "y": 60, "width": 700, "height": 400},
    ]

    assert _detect_tiled_order(frames, 1, 2, 1000, 800) is None


def test_detect_tiled_order_returns_null_when_two_windows_share_a_cell():
    frames = [
        {"x": 0, "y": 0, "width": 500, "height": 800},
        {"x": 0, "y": 0, "width": 500, "height": 800},
    ]

    assert _detect_tiled_order(frames, 1, 2, 1000, 800) is None


def test_cycle_tiled_order_rotates_windows_by_one_cell():
    assert _run_layout_module(
        "console.log(JSON.stringify(cycleTiledOrder([2, 0, 1])));"
    ) == [0, 1, 2]


def test_repeated_cycles_return_to_the_original_order():
    assert _run_layout_module(
        "let order = [0, 1, 2];\n"
        "for (let i = 0; i < 3; i++) { order = cycleTiledOrder(order); }\n"
        "console.log(JSON.stringify(order));"
    ) == [0, 1, 2]
