/** Couleurs de la vue 3D, identiques en thème clair et sombre (fond toujours sombre). */
export const VIEWPORT_PALETTE = {
  background: '#17201c',
  bedFill: '#1f2b27',
  bedEdge: '#4d5e57',
  grid: '#2b3933',
  bedLabel: '#a9b7b1',
  woodTop: '#e6cfa8',
  woodFront: '#b88f5f',
  woodSide: '#c9a77c',
  woodGrain: '#d2b385',
  woodEdge: '#7a5a35',
  shadow: '#000000',
  contour: '#1f6f5c',
  error: '#ff6b6b',
  errorEdge: '#ef5350',
  dimension: '#8fa19a',
  dimensionText: '#e8eeeb',
  halo: '#17201c',
  axisX: '#ef5350',
  axisY: '#42a5f5',
  axisZ: '#66bb6a',
  zeroDot: '#ffffff',
  hintBackground: 'rgba(23, 32, 28, 0.85)',
  dropFrame: 'rgba(92, 192, 163, 0.45)',
  dropFrameActive: '#5cc0a3',
  dropFrameFill: 'rgba(92, 192, 163, 0.12)',
} as const;

/** Taille des textes de la vue, en pixels d'écran. */
export const LABEL_FONT_PX = { small: 14, axis: 15, error: 17 } as const;
