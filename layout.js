/**
 * Pure grid layout calculations for automatic window tiling.
 *
 * This module has no GNOME Shell dependencies so its geometry can be tested
 * independently from the extension runtime.
 */

/**
 * Classify a positive value used by grid dimensions and size preferences.
 * Parameters: value - converted dimension or optional preference.
 * Returns: whether a positive value was supplied.
 */
export function isPositive(value) {
  console.log('isPositive parameters', { value });
  const result = value != null && value > 0;
  console.log(result);
  return result;
}

/**
 * Accept a nonempty window set and usable work area before placement.
 * Parameters: windowCount - selected window count; workArea - monitor rectangle.
 * Returns: whether the count and both work-area dimensions are positive.
 */
export function canTileWorkArea(windowCount, workArea) {
  console.log('canTileWorkArea parameters', { windowCount, workArea });
  const result = isPositive(windowCount) && isPositive(workArea.width) && isPositive(workArea.height);
  console.log(result);
  return result;
}

/**
 * Compute the portrait-monitor grid: one full-width column stacking windows
 * top to bottom, wrapping into a column to the right once a positive minimum
 * tile height would be violated.
 *
 * The per-application preferred width is a density hint for wide (landscape)
 * monitors only; portrait stacking is governed solely by this configurable
 * minimum.
 * Parameters: windowCount - number of windows; workArea - usable rectangle;
 * portraitMinimumTileHeight - configured portrait wrapping height.
 * Returns: the selected row and column counts.
 */
function portraitGrid(windowCount, workArea, portraitMinimumTileHeight) {
  console.log('portraitGrid parameters', { windowCount, workArea, portraitMinimumTileHeight });
  if (isPositive(portraitMinimumTileHeight)) {
    // Soft minimum tile height (physical pixels): a window is never made
    // shorter than this, so once a column would drop below it the next window
    // wraps into a column to the right. A non-positive minimum (the default)
    // keeps every window in a single, full-width column stacked top to
    // bottom, matching the portrait orientation.
    const maxRows = Math.max(1, Math.floor(workArea.height / portraitMinimumTileHeight));
    const rows = Math.min(windowCount, maxRows);
    const columns = Math.ceil(windowCount / rows);
    const result = { rows, columns };
    console.log(result);
    return result;
  }
  // No minimum: stack every window top-to-bottom in one full-height column.
  const result = { rows: windowCount, columns: 1 };
  console.log(result);
  return result;
}

/**
 * Compute the grid from a configured preferred tile width: the column count
 * follows the target density while cells still divide the full work area,
 * except perfect-square counts which stay balanced.
 * Parameters: windowCount - number of windows; workArea - usable rectangle;
 * preferredWidth - target cell width.
 * Returns: the selected row and column counts.
 */
function preferredWidthGrid(windowCount, workArea, preferredWidth) {
  console.log('preferredWidthGrid parameters', { windowCount, workArea, preferredWidth });
  // Force balanced grid for perfect-square window counts regardless of preferred width.
  const sqrt = Math.round(Math.sqrt(windowCount));
  if (sqrt * sqrt === windowCount && sqrt > 1) {
    const result = { rows: sqrt, columns: sqrt };
    console.log(result);
    return result;
  }

  const maxColumns = Math.max(1, Math.ceil(workArea.width / preferredWidth));
  const columns = Math.min(windowCount, maxColumns);
  const rows = Math.ceil(windowCount / columns);
  const result = { rows, columns };
  console.log(result);
  return result;
}

/**
 * Compute a balanced grid by scoring each candidate row count on empty cells
 * and cell aspect ratio, with fixed layouts for one and two windows.
 * Parameters: windowCount - number of windows; workArea - usable rectangle.
 * Returns: the selected row and column counts.
 */
function balancedGrid(windowCount, workArea) {
  console.log('balancedGrid parameters', { windowCount, workArea });
  if (windowCount === 1) {
    const result = { rows: 1, columns: 1 };
    console.log(result);
    return result;
  }
  if (windowCount === 2) {
    const result = { rows: 1, columns: 2 };
    console.log(result);
    return result;
  }

  // Perfect-square counts should always produce balanced grids.
  const sqrt = Math.round(Math.sqrt(windowCount));
  if (sqrt * sqrt === windowCount && sqrt > 1) {
    const result = { rows: sqrt, columns: sqrt };
    console.log(result);
    return result;
  }

  let best = null;
  for (let rows = 1; rows <= windowCount; rows++) {
    const columns = Math.ceil(windowCount / rows);
    const emptyCells = rows * columns - windowCount;
    const cellWidth = workArea.width / columns;
    const cellHeight = workArea.height / rows;
    const shapePenalty = Math.abs(Math.log(cellWidth / cellHeight));
    const score = emptyCells * 2 + shapePenalty;

    if (!best || score < best.score) {
      best = { rows, columns, score };
    }
  }

  const result = { rows: best.rows, columns: best.columns };
  console.log(result);
  return result;
}

/**
 * Compute the grid layout (rows and columns) for a set of windows.
 *
 * When a preferred tile width is configured, the column count is derived from
 * that target density; otherwise a balanced grid is chosen by scoring each
 * candidate row count on empty cells and cell aspect ratio.
 *
 * @param {number} windowCount - Number of windows to place (>= 1).
 * @param {{x: number, y: number, width: number, height: number}} workArea -
 *   Available work area in physical pixels.
 * @param {?number} preferredWidth - Optional target cell width, or null.
 * @param {number} [portraitMinimumTileHeight=0] - Minimum tile height
 *   (physical pixels) used to wrap windows into columns on portrait monitors.
 *   A non-positive value (the default) keeps every window in a single full-
 *   height column stacked top to bottom; a positive value lets a window keep
 *   at least that height before the next window wraps onto a column to the
 *   right.
 * @returns {{rows: number, columns: number}} The chosen grid dimensions.
 * Parameters: windowCount - number of windows; workArea - usable rectangle;
 * preferredWidth - optional target width; portraitMinimumTileHeight - configured portrait wrapping height.
 * Returns: the selected row and column counts.
 */
export function chooseGrid(windowCount, workArea, preferredWidth, portraitMinimumTileHeight = 0) {
  console.log('chooseGrid parameters', { windowCount, workArea, preferredWidth, portraitMinimumTileHeight });
  // Portrait monitors (taller than wide) stack windows top-to-bottom in a
  // single full-width column, matching the natural vertical orientation.
  if (workArea.height > workArea.width) {
    return portraitGrid(windowCount, workArea, portraitMinimumTileHeight);
  }

  // The preferred width determines how many columns to target, while the
  // resulting cells still divide and consume the full work area. On a 4K
  // display (3840px), a 1300px preference yields three columns.
  if (isPositive(preferredWidth)) {
    return preferredWidthGrid(windowCount, workArea, preferredWidth);
  }

  return balancedGrid(windowCount, workArea);
}

/**
 * Record minimum dimensions revealed when a client refuses a smaller cell.
 * Parameters: frame - accepted frame or null; tile - requested cell; minimumSize - limits already observed.
 * Returns: the accumulated width and height lower bounds.
 */
export function minimumSizeAfterPlacement(frame, tile, minimumSize) {
  console.log('minimumSizeAfterPlacement parameters', { frame, tile, minimumSize });
  const result = {
    width: frame && frame.width > tile.width + 1
      ? Math.max(minimumSize.width, frame.width) : minimumSize.width,
    height: frame && frame.height > tile.height + 1
      ? Math.max(minimumSize.height, frame.height) : minimumSize.height,
  };
  console.log(result);
  return result;
}

/**
 * Return the usable pixel gap for a grid, or zero when disabled or too large for the work area.
 * Parameters: rows - grid row count; columns - grid column count; workArea - usable rectangle; tileGap - requested gap in pixels.
 * Returns: non-negative integer gap that leaves positive tile dimensions.
 */
function effectiveTileGap(rows, columns, workArea, tileGap = 0) {
  console.log('effectiveTileGap parameters', { rows, columns, workArea, tileGap });
  let result = 0;
  if (Number.isFinite(tileGap) && isPositive(tileGap)) {
    const candidate = Math.floor(tileGap);
    if (workArea.width - (columns + 1) * candidate >= columns
      && workArea.height - (rows + 1) * candidate >= rows) {
      result = candidate;
    }
  }
  console.log(result);
  return result;
}

/**
 * Check whether every window can occupy a cell with the observed size limits.
 * Parameters: grid - candidate dimensions; windowCount - windows to place; workArea - usable rectangle; minimumSize - observed size lower bounds; tileGap - optional gap in pixels.
 * Returns: whether the grid has enough cells of sufficient size.
 */
function gridFitsWindowSize(grid, windowCount, workArea, minimumSize, tileGap = 0) {
  console.log('gridFitsWindowSize parameters', { grid, windowCount, workArea, minimumSize, tileGap });
  const gap = effectiveTileGap(grid.rows, grid.columns, workArea, tileGap);
  const availableWidth = workArea.width - (grid.columns + 1) * gap;
  const availableHeight = workArea.height - (grid.rows + 1) * gap;
  const result = grid.rows > 0 && grid.columns > 0
    && grid.rows * grid.columns >= windowCount
    && Math.floor(availableWidth / grid.columns) >= minimumSize.width
    && Math.floor(availableHeight / grid.rows) >= minimumSize.height;
  console.log(result);
  return result;
}

/**
 * Retain the preferred density while making cells fit observed client limits.
 * Parameters: windowCount - windows to place; workArea - usable rectangle; grid - preferred dimensions; minimumSize - observed size lower bounds; tileGap - optional gap in pixels.
 * Returns: feasible grid dimensions, or null when the windows cannot all fit.
 */
export function constrainGridToWindowSize(windowCount, workArea, grid, minimumSize, tileGap = 0) {
  console.log('constrainGridToWindowSize parameters', { windowCount, workArea, grid, minimumSize, tileGap });
  if (gridFitsWindowSize(grid, windowCount, workArea, minimumSize, tileGap)) {
    console.log(grid);
    return grid;
  }
  const maxColumns = isPositive(minimumSize.width)
    ? Math.max(1, Math.floor(workArea.width / minimumSize.width)) : windowCount;
  const maxRows = isPositive(minimumSize.height)
    ? Math.max(1, Math.floor(workArea.height / minimumSize.height)) : windowCount;
  let columns = Math.min(grid.columns, maxColumns);
  let rows = Math.ceil(windowCount / columns);
  if (rows > maxRows) {
    rows = maxRows;
    columns = Math.ceil(windowCount / rows);
  }
  const candidate = { rows, columns };
  const result = gridFitsWindowSize(candidate, windowCount, workArea, minimumSize, tileGap) ? candidate : null;
  console.log(result);
  return result;
}

/**
 * Compute the grid cell assigned to one tiled window, optionally inset by a uniform gap.
 *
 * Integer boundaries are calculated from the work-area edges so adjacent
 * cells have exact spacing without rounding drift.
 *
 * Parameters: index - zero-based cell index; rows - number of grid rows; columns - number of grid columns; workArea - available work area in physical pixels; tileGap - optional pixel gap between adjacent tiles and monitor edges.
 * Returns: tile bounds rectangle with x, y, width and height.
 */
export function calculateTileRect(index, rows, columns, workArea, tileGap = 0) {
  console.log('calculateTileRect parameters', { index, rows, columns, workArea, tileGap });
  const row = Math.floor(index / columns);
  const column = index % columns;
  const gap = effectiveTileGap(rows, columns, workArea, tileGap);
  const availableWidth = workArea.width - (columns + 1) * gap;
  const availableHeight = workArea.height - (rows + 1) * gap;
  const x1 = workArea.x + gap * (column + 1) + Math.floor(column * availableWidth / columns);
  const x2 = workArea.x + gap * (column + 1) + Math.floor((column + 1) * availableWidth / columns);
  const y1 = workArea.y + gap * (row + 1) + Math.floor(row * availableHeight / rows);
  const y2 = workArea.y + gap * (row + 1) + Math.floor((row + 1) * availableHeight / rows);

  const result = {
    x: x1,
    y: y1,
    width: x2 - x1,
    height: y2 - y1,
  };
  console.log(result);
  return result;
}

/**
 * Relative geometry tolerance when deciding whether a window already fills a
 * tile. Window managers and applications with size increments (terminals in
 * particular) land a few pixels off the requested rectangle.
 */
const TILE_MATCH_RELATIVE_TOLERANCE = 0.2;

/** Minimum absolute geometry tolerance in pixels for tile matching. */
const TILE_MATCH_MINIMUM_TOLERANCE = 24;

/**
 * Find the grid cell a window frame currently occupies.
 *
 * A frame matches a cell when its origin and size are within tolerance of the
 * cell rectangle, so windows that only approximate the requested size (size
 * increments, minimum sizes) still count as tiled.
 *
 * Parameters: frame - window bounds; cellCount - occupied cells; rows - row count; columns - column count; workArea - usable bounds; cellIndex - occupied slot to grid index; tileGap - optional pixel gap.
 * Returns: matched cell index or -1.
 */
function findTileCell(frame, cellCount, rows, columns, workArea, cellIndex = index => index, tileGap = 0) {
  print(`findTileCell parameters frame=${frame} cellCount=${cellCount} rows=${rows} columns=${columns} workArea=${workArea} cellIndex=${cellIndex} tileGap=${tileGap}`);
  for (let cell = 0; cell < cellCount; cell++) {
    const tile = calculateTileRect(cellIndex(cell), rows, columns, workArea, tileGap);
    const toleranceX = Math.max(TILE_MATCH_MINIMUM_TOLERANCE, tile.width * TILE_MATCH_RELATIVE_TOLERANCE);
    const toleranceY = Math.max(TILE_MATCH_MINIMUM_TOLERANCE, tile.height * TILE_MATCH_RELATIVE_TOLERANCE);

    if (
      Math.abs(frame.x - tile.x) <= toleranceX
      && Math.abs(frame.y - tile.y) <= toleranceY
      && Math.abs(frame.width - tile.width) <= toleranceX
      && Math.abs(frame.height - tile.height) <= toleranceY
    ) {
      print(cell);
      return cell;
    }
  }

  print(-1);
  return -1;
}

/**
 * Detect the cell order of windows that are already tiled into the grid.
 *
 * Parameters: frames - current window bounds; rows - row count; columns - column count; workArea - usable bounds; cellIndex - occupied slot to grid index; tileGap - optional pixel gap.
 * Returns: window indices in cell order, or null for an unmatched grid.
 */
export function detectTiledOrder(frames, rows, columns, workArea, cellIndex = index => index, tileGap = 0) {
  print(`detectTiledOrder parameters frames=${frames} rows=${rows} columns=${columns} workArea=${workArea} cellIndex=${cellIndex} tileGap=${tileGap}`);
  const count = frames.length;
  if (count === 0 || rows * columns < count) {
    print(null);
    return null;
  }

  const order = new Array(count).fill(-1);
  for (let index = 0; index < count; index++) {
    const frame = frames[index];
    if (!frame || !Number.isFinite(frame.x) || !Number.isFinite(frame.y)
      || !Number.isFinite(frame.width) || !Number.isFinite(frame.height)) {
      print(null);
      return null;
    }

    const cell = findTileCell(frame, count, rows, columns, workArea, cellIndex, tileGap);
    if (cell < 0 || order[cell] !== -1) {
      print(null);
      return null;
    }
    order[cell] = index;
  }

  print(order);
  return order;
}

/**
 * Rotate an existing tile order by one cell.
 *
 * Every window moves into the previous cell and the first window wraps around
 * to the last cell, so repeated triggers cycle through all arrangements.
 *
 * @param {Array<number>} order - Window indices keyed by cell index.
 * @returns {Array<number>} The rotated order.
 */
export function cycleTiledOrder(order) {
  return order.map((_ignored, cell) => order[(cell + 1) % order.length]);
}
