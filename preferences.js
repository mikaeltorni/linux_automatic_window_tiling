/** Parse application-width and Kitty gap settings and resolve the tiler's effective preferences. */

import GLib from 'gi://GLib';
import { isPositive } from './layout.js';
import { getTileGroupKey } from './windows.js';

const APP_WIDTHS_KEY = 'application-preferred-widths';
const PORTRAIT_MIN_HEIGHT_KEY = 'portrait-minimum-tile-height';
const KITTY_TILE_GAP_KEY = 'kitty-tile-gap';
const KITTY_TILE_GAP_ENV = 'AWT_KITTY_TILE_GAP';
const DEFAULT_APPLICATION_PREFERRED_WIDTHS = ['kitty:1300'];
const DEFAULT_KITTY_TILE_GAP = 6;

/**
 * Parse raw application-width entries into normalized names and numeric widths.
 * Parameters: entries - raw GSettings string-array entries.
 * Returns: converted entries; invalid numeric values remain for the operation to reject.
 */
export function parseApplicationPreferredWidths(entries) {
  console.log('parseApplicationPreferredWidths parameters', { entries });
  const result = [];
  if (!Array.isArray(entries)) {
    console.log(result);
    return result;
  }
  for (const entry of entries) {
    if (typeof entry !== 'string') continue;
    const separator = entry.lastIndexOf(':');
    if (separator <= 0) continue;
    const match = entry.slice(0, separator).trim();
    const preferredWidth = Number.parseInt(entry.slice(separator + 1), 10);
    if (match) result.push({ match, preferredWidth });
  }
  console.log(result);
  return result;
}

/**
 * Accept the finite positive widths supported by application preferences.
 * Parameters: value - converted numeric width.
 * Returns: whether the preference can be used.
 */
function isApplicationWidthValid(value) {
  console.log('isApplicationWidthValid parameters', { value });
  const result = Number.isFinite(value) && isPositive(value);
  console.log(result);
  return result;
}

/**
 * Accept non-negative integer pixel gaps for Kitty tiling.
 * Parameters: value - converted gap value.
 * Returns: whether the gap value is a non-negative integer.
 */
function isValidKittyTileGap(value) {
  console.log('isValidKittyTileGap parameters', { value });
  const result = Number.isInteger(value) && value >= 0;
  console.log(result);
  return result;
}

/**
 * Parse a raw AWT_KITTY_TILE_GAP environment string into a non-negative pixel gap.
 * Parameters: rawValue - raw environment string or null; fallback - pixel gap used when unset or invalid.
 * Returns: effective pixel gap in pixels.
 */
export function parseKittyTileGap(rawValue, fallback = DEFAULT_KITTY_TILE_GAP) {
  console.log('parseKittyTileGap parameters', { rawValue, fallback });
  const defaultFallback = isValidKittyTileGap(fallback) ? fallback : 0;
  let result = defaultFallback;
  if (typeof rawValue === 'string') {
    const normalized = rawValue.trim().toLowerCase();
    if (normalized === 'off' || normalized === 'false' || normalized === 'no') {
      result = 0;
    } else if (normalized === 'on' || normalized === 'true' || normalized === 'yes') {
      result = DEFAULT_KITTY_TILE_GAP;
    } else if (/^\d+$/.test(normalized)) {
      const parsed = Number.parseInt(normalized, 10);
      if (isValidKittyTileGap(parsed)) {
        result = parsed;
      }
    }
  }
  console.log(result);
  return result;
}

/**
 * Read and validate effective preferences from the live settings object and environment.
 * Parameters: settings - extension GSettings instance or null for compatibility defaults.
 * Returns: accepted width matchers, configured portrait wrapping height, and Kitty tile gap in pixels.
 */
export function readTilingPreferences(settings) {
  print(`readTilingPreferences parameters settings=${settings}`);
  const entries = settings ? settings.get_strv(APP_WIDTHS_KEY) : DEFAULT_APPLICATION_PREFERRED_WIDTHS;
  const widthMatchers = parseApplicationPreferredWidths(entries)
    .filter(entry => isApplicationWidthValid(entry.preferredWidth));
  const portraitMinimumTileHeight = settings ? settings.get_int(PORTRAIT_MIN_HEIGHT_KEY) : 1080;
  const configuredGap = settings ? settings.get_int(KITTY_TILE_GAP_KEY) : DEFAULT_KITTY_TILE_GAP;
  const envGap = typeof GLib !== 'undefined' && typeof GLib.getenv === 'function'
    ? GLib.getenv(KITTY_TILE_GAP_ENV)
    : null;
  const kittyTileGap = parseKittyTileGap(envGap, isValidKittyTileGap(configuredGap) ? configuredGap : 0);
  const result = { widthMatchers, portraitMinimumTileHeight, kittyTileGap };
  print(result);
  return result;
}

/**
 * Look up a configured width using the same application grouping as selection.
 * Parameters: applicationId - normalized application identity; matchers - accepted width entries.
 * Returns: its configured width, or null when no application preference matches.
 */
export function getApplicationPreferredWidth(applicationId, matchers) {
  console.log('getApplicationPreferredWidth parameters', { applicationId, matchers });
  const groupKey = getTileGroupKey(applicationId);
  if (groupKey) {
    for (const preference of matchers) {
      if (groupKey === preference.match) {
        console.log(preference.preferredWidth);
        return preference.preferredWidth;
      }
    }
  }
  console.log(null);
  return null;
}
