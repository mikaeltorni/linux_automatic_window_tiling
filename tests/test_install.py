"""Thin facade re-exporting the split install/extension test modules.

Every public name that used to live in this file is re-exported from the
sibling install_harness / install_*_cases modules, so pytest still collects
the same tests under tests/test_install.py and existing callers keep working.
"""

from install_harness import (
    ROOT,
    WINDOW_MODULE,
    _calculate_tile_rect,
    _choose_grid,
    _choose_grid_portrait,
    _detect_tiled_order,
    _extract_function,
    _run_javascript,
    _run_layout_module,
    _run_window_helpers,
)

from install_window_cases import (
    test_get_focus_window_rejects_missing_and_taskbar_skipping_windows,
    test_can_tile_window_requires_move_and_resize_capabilities,
    test_window_application_id_uses_priority_normalization_and_app_fallback,
    test_tile_candidate_enforces_application_monitor_workspace_and_window_type,
    test_tile_group_key_maps_kitty_family_and_preserves_other_apps,
    test_kitty_family_co_tiles_across_provider_icons_and_excludes_others,
    test_prepare_window_clears_blocking_states,
    test_raise_window_prefers_workspace_api_and_supports_fallback,
)

from install_extension_cases import (
    test_extension_filters_by_application_workspace_and_monitor,
    test_background_group_tiling_uses_anchor_workspace_without_focus_change,
    test_background_batch_groups_actual_workspaces_and_monitors_once,
    test_extension_cycles_order_when_windows_are_already_tiled,
)

from install_installer_cases import (
    test_schema_binding_default_matches_installer_default,
    test_schema_exposes_customizable_keys,
    test_all_window_binding_is_applied_with_the_existing_binding_component,
    test_installer_parses_binding_and_routes_through_component_framework,
    test_bare_binding_runs_default_components_non_interactively,
    test_setup_library_deploys_and_applies_settings,
    test_component_manifest_lists_customizable_features,
    test_installer_logs_meaningful_install_phases,
    test_in_place_enable_is_non_blocking,
)

from install_preferences_cases import (
    test_parse_application_preferred_widths_skips_malformed_entries,
    test_get_application_preferred_width_matches_identifier_suffix,
)

from install_layout_cases import (
    test_portrait_minimum_height_is_configurable,
    test_preferred_width_drives_three_columns_on_4k,
    test_preferred_width_wraps_extra_windows_to_new_rows,
    test_preferred_width_never_exceeds_window_count,
    test_two_tiles_expand_to_fill_available_width,
    test_portrait_monitor_stacks_vertically_by_default,
    test_portrait_monitor_wraps_into_columns_only_with_positive_minimum,
    test_narrow_portrait_monitor_keeps_single_column,
    test_without_preferred_width_falls_back_to_aspect_grid,
    test_non_positive_preferred_width_uses_balanced_grid,
    test_tile_rect_preserves_work_area_offset,
    test_tile_rects_cover_uneven_work_area_without_gaps,
    test_calculate_tile_rect_applies_uniform_outer_and_inner_gap,
    test_detect_tiled_order_maps_windows_to_their_cells,
    test_detect_tiled_order_tolerates_small_size_deviations,
    test_detect_tiled_order_returns_null_for_untiled_windows,
    test_detect_tiled_order_returns_null_when_two_windows_share_a_cell,
    test_cycle_tiled_order_rotates_windows_by_one_cell,
    test_repeated_cycles_return_to_the_original_order,
)

from install_hotkey_cases import (
    test_super_t_tiles_maximized_windows_and_preserves_selection_and_cycling,
)
