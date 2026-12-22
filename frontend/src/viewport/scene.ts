/** Calculs de la vue 3D de l'étape Brut, en coordonnées machine (mm, Z vers le haut). */

import type {
  Axes,
  Axis,
  PartGeometry,
  PartPlacement,
  PartView,
  Point,
  Rotation,
} from '@/api/types';

export type CameraView = 'top' | 'front' | 'iso';
export type Framing = 'bed' | 'content';
export type ZeroChoice = 'corner' | 'center';

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export interface Size2 {
  x: number;
  y: number;
}

export interface Box3 {
  min: Vec3;
  max: Vec3;
}

export interface Overflow {
  axis: Axis;
  excessMm: number;
}

export interface SceneInput {
  travel: Axes | null;
  stock: Axes | null;
  zero: ZeroChoice;
  part: PartView | null;
  overflow: Overflow | null;
  partOverflow: boolean;
}

export interface PlacedPolyline {
  points: Point[];
  closed: boolean;
}

export interface SceneModel {
  bed: Size2 | null;
  stock: Box3 | null;
  contours: PlacedPolyline[];
  partSize: Size2 | null;
  placement: PartPlacement | null;
  partCentred: boolean;
  zero: Vec3 | null;
  overflow: (Overflow & { anchor: Vec3; zone: Box3 }) | null;
  partOverflow: boolean;
}

export interface ViewBasis {
  right: Vec3;
  up: Vec3;
  toCamera: Vec3;
}

export interface Frame {
  target: Vec3;
  halfWidth: number;
  halfHeight: number;
  basis: ViewBasis;
}

export interface SummaryItem {
  key: string;
  params: Record<string, string | number>;
}

const SQRT2 = Math.SQRT2;
const SQRT3 = Math.sqrt(3);
const SQRT6 = Math.sqrt(6);

/** Repères caméra (droite, haut, vers la caméra) de chaque point de vue. */
export const VIEW_BASES: Record<CameraView, ViewBasis> = {
  top: { right: { x: 1, y: 0, z: 0 }, up: { x: 0, y: 1, z: 0 }, toCamera: { x: 0, y: 0, z: 1 } },
  front: {
    right: { x: 1, y: 0, z: 0 },
    up: { x: 0, y: 0, z: 1 },
    toCamera: { x: 0, y: -1, z: 0 },
  },
  iso: {
    right: { x: 1 / SQRT2, y: 1 / SQRT2, z: 0 },
    up: { x: -1 / SQRT6, y: 1 / SQRT6, z: 2 / SQRT6 },
    toCamera: { x: 1 / SQRT3, y: -1 / SQRT3, z: 1 / SQRT3 },
  },
};

function dot(a: Vec3, b: Vec3): number {
  return a.x * b.x + a.y * b.y + a.z * b.z;
}

/** Tourne un point dans le sens trigonométrique autour de l'origine. */
export function rotatePoint(point: Point, rotation: Rotation): Point {
  switch (rotation) {
    case 90:
      return { x: -point.y, y: point.x };
    case 180:
      return { x: -point.x, y: -point.y };
    case 270:
      return { x: point.y, y: -point.x };
    default:
      return { x: point.x, y: point.y };
  }
}

/** Dimensions de la boîte englobante de la pièce après rotation. */
export function rotatedSize(geometry: PartGeometry, rotation: Rotation): Size2 {
  const box = geometry.bounding_box;
  const width = box.max_x - box.min_x;
  const depth = box.max_y - box.min_y;
  return rotation === 90 || rotation === 270 ? { x: depth, y: width } : { x: width, y: depth };
}

/** Placement qui tourne la pièce en gardant le centre de sa boîte englobante au même endroit. */
export function turnAroundCentre(
  geometry: PartGeometry,
  placement: PartPlacement,
  rotation: Rotation,
): PartPlacement {
  const before = rotatedSize(geometry, placement.rotation_deg);
  const after = rotatedSize(geometry, rotation);
  return {
    ...placement,
    offset_x_mm: placement.offset_x_mm + (before.x - after.x) / 2,
    offset_y_mm: placement.offset_y_mm + (before.y - after.y) / 2,
    rotation_deg: rotation,
  };
}

/** Coin avant gauche de la boîte englobante de la pièce après rotation. */
function rotatedBoxMin(geometry: PartGeometry, rotation: Rotation): Point {
  const box = geometry.bounding_box;
  let minX = Infinity;
  let minY = Infinity;
  for (const x of [box.min_x, box.max_x]) {
    for (const y of [box.min_y, box.max_y]) {
      const corner = rotatePoint({ x, y }, rotation);
      minX = Math.min(minX, corner.x);
      minY = Math.min(minY, corner.y);
    }
  }
  return { x: minX, y: minY };
}

/** Contours de la pièce tournés puis posés selon le placement, relatifs au coin avant gauche du brut. */
export function placePolylines(geometry: PartGeometry, placement: PartPlacement): PlacedPolyline[] {
  const rotation = placement.rotation_deg;
  const min = rotatedBoxMin(geometry, rotation);
  const shiftX = placement.offset_x_mm - min.x;
  const shiftY = placement.offset_y_mm - min.y;
  return geometry.polylines.map((polyline) => ({
    closed: polyline.closed,
    points: polyline.points.map((point) => {
      const turned = rotatePoint(point, rotation);
      return { x: turned.x + shiftX, y: turned.y + shiftY };
    }),
  }));
}

/** Position du brut sur le plateau : centré sur chaque axe où il tient, sinon calé à l'origine. */
export function stockOrigin(stock: Axes, travel: Axes | null): Vec3 {
  const along = (size: number, limit: number | undefined): number =>
    limit !== undefined && size <= limit ? (limit - size) / 2 : 0;
  return { x: along(stock.x, travel?.x), y: along(stock.y, travel?.y), z: 0 };
}

/** Position du point zéro sur le dessus du brut. */
export function zeroPosition(stock: Box3, zero: ZeroChoice): Vec3 {
  if (zero === 'center') {
    return {
      x: (stock.min.x + stock.max.x) / 2,
      y: (stock.min.y + stock.max.y) / 2,
      z: stock.max.z,
    };
  }
  return { x: stock.min.x, y: stock.min.y, z: stock.max.z };
}

function overflowGeometry(stock: Box3, overflow: Overflow): { anchor: Vec3; zone: Box3 } {
  const { min, max } = stock;
  const mid = { x: (min.x + max.x) / 2, y: (min.y + max.y) / 2, z: max.z };
  if (overflow.axis === 'x') {
    return {
      anchor: { x: max.x, y: mid.y, z: max.z },
      zone: { min: { ...min, x: max.x - overflow.excessMm }, max },
    };
  }
  if (overflow.axis === 'y') {
    return {
      anchor: { x: mid.x, y: max.y, z: max.z },
      zone: { min: { ...min, y: max.y - overflow.excessMm }, max },
    };
  }
  return {
    anchor: { x: max.x, y: min.y, z: max.z },
    zone: { min: { ...min, z: max.z - overflow.excessMm }, max },
  };
}

/** Assemble tout ce que la vue 3D dessine. */
export function buildSceneModel(input: SceneInput): SceneModel {
  const bed = input.travel ? { x: input.travel.x, y: input.travel.y } : null;
  if (!input.stock) {
    return {
      bed,
      stock: null,
      contours: [],
      partSize: null,
      placement: null,
      partCentred: false,
      zero: null,
      overflow: null,
      partOverflow: false,
    };
  }
  const origin = stockOrigin(input.stock, input.travel);
  const stock: Box3 = {
    min: origin,
    max: { x: origin.x + input.stock.x, y: origin.y + input.stock.y, z: input.stock.z },
  };
  const placement = input.part?.effective_placement ?? null;
  const contours =
    input.part && placement
      ? placePolylines(input.part.geometry, placement).map((polyline) => ({
          closed: polyline.closed,
          points: polyline.points.map((p) => ({ x: p.x + origin.x, y: p.y + origin.y })),
        }))
      : [];
  return {
    bed,
    stock,
    contours,
    partSize: input.part
      ? rotatedSize(
          input.part.geometry,
          placement?.rotation_deg ?? input.part.placement?.rotation_deg ?? 0,
        )
      : null,
    placement,
    partCentred: input.part?.placement === null,
    zero: zeroPosition(stock, input.zero),
    overflow: input.overflow
      ? { ...input.overflow, ...overflowGeometry(stock, input.overflow) }
      : null,
    partOverflow: input.partOverflow,
  };
}

/** Boîte à cadrer : le plateau et le brut, ou seulement le brut. */
export function framingBox(model: SceneModel, framing: Framing): Box3 | null {
  const bedBox: Box3 | null = model.bed
    ? { min: { x: 0, y: 0, z: 0 }, max: { x: model.bed.x, y: model.bed.y, z: 0 } }
    : null;
  if (framing === 'content' && model.stock) return model.stock;
  if (!bedBox) return model.stock;
  if (!model.stock) return bedBox;
  return {
    min: {
      x: Math.min(bedBox.min.x, model.stock.min.x),
      y: Math.min(bedBox.min.y, model.stock.min.y),
      z: 0,
    },
    max: {
      x: Math.max(bedBox.max.x, model.stock.max.x),
      y: Math.max(bedBox.max.y, model.stock.max.y),
      z: model.stock.max.z,
    },
  };
}

/** Cadre orthographique qui contient la boîte vue depuis le point de vue, avec une marge relative. */
export function frameBox(box: Box3, view: CameraView, aspect: number, padding = 0.12): Frame {
  const basis = VIEW_BASES[view];
  const corners: Vec3[] = [];
  for (const x of [box.min.x, box.max.x])
    for (const y of [box.min.y, box.max.y])
      for (const z of [box.min.z, box.max.z]) corners.push({ x, y, z });
  const rights = corners.map((c) => dot(c, basis.right));
  const ups = corners.map((c) => dot(c, basis.up));
  const depths = corners.map((c) => dot(c, basis.toCamera));
  const midRight = (Math.min(...rights) + Math.max(...rights)) / 2;
  const midUp = (Math.min(...ups) + Math.max(...ups)) / 2;
  const midDepth = (Math.min(...depths) + Math.max(...depths)) / 2;
  const spanRight = Math.max(...rights) - Math.min(...rights);
  const spanUp = Math.max(...ups) - Math.min(...ups);
  const safeAspect = aspect > 0 ? aspect : 1;
  const halfWidth = (Math.max(spanRight, spanUp * safeAspect, 1) / 2) * (1 + padding);
  const target = {
    x: basis.right.x * midRight + basis.up.x * midUp + basis.toCamera.x * midDepth,
    y: basis.right.y * midRight + basis.up.y * midUp + basis.toCamera.y * midDepth,
    z: basis.right.z * midRight + basis.up.z * midUp + basis.toCamera.z * midDepth,
  };
  return { target, halfWidth, halfHeight: halfWidth / safeAspect, basis };
}

/**
 * Bornes de la rotation libre de la vue : angle depuis la verticale (radians), du dessus
 * presque vertical jusqu'à l'horizon (jamais sous le plateau), et facteur de zoom.
 */
export const ORBIT_LIMITS = {
  minPolar: 0.01,
  maxPolar: Math.PI / 2,
  minZoom: 0.5,
  maxZoom: 8,
} as const;

/**
 * Direction vers la caméra pour un point de vue, ramenée dans les bornes de la rotation
 * libre : la vue de dessus est inclinée de `minPolar` vers l'avant.
 */
export function orbitDirection(view: CameraView): Vec3 {
  const direction = VIEW_BASES[view].toCamera;
  const polar = Math.acos(Math.min(1, Math.max(-1, direction.z)));
  const bounded = Math.min(ORBIT_LIMITS.maxPolar, Math.max(ORBIT_LIMITS.minPolar, polar));
  if (bounded === polar) return direction;
  const horizontal = Math.hypot(direction.x, direction.y);
  const hx = horizontal > 0 ? direction.x / horizontal : 0;
  const hy = horizontal > 0 ? direction.y / horizontal : -1;
  return {
    x: hx * Math.sin(bounded),
    y: hy * Math.sin(bounded),
    z: Math.cos(bounded),
  };
}

/** Millimètres de scène par pixel d'écran, pour garder les étiquettes à taille fixe. */
export function mmPerPixel(halfHeight: number, zoom: number, heightPx: number): number {
  return (2 * halfHeight) / (Math.max(zoom, Number.EPSILON) * Math.max(heightPx, 1));
}

/** Phrases du résumé textuel de la vue (clés i18n et paramètres), dans l'ordre de lecture. */
export function describeScene(
  model: SceneModel,
  options: {
    materialLabel: string;
    zero: ZeroChoice;
    reading: boolean;
    format: (n: number) => string;
    formatExcess: (n: number) => string;
  },
): SummaryItem[] {
  const { stock } = model;
  if (!stock) return [{ key: 'viewport.summaryEmpty', params: {} }];
  const f = options.format;
  const items: SummaryItem[] = [
    {
      key: 'viewport.summary',
      params: {
        x: f(stock.max.x - stock.min.x),
        y: f(stock.max.y - stock.min.y),
        z: f(stock.max.z - stock.min.z),
        material: options.materialLabel,
      },
    },
  ];
  if (model.overflow) {
    items.push({
      key: 'viewport.summaryExceeds',
      params: {
        axis: model.overflow.axis.toUpperCase(),
        excess_mm: options.formatExcess(model.overflow.excessMm),
      },
    });
  }
  if (options.reading) {
    items.push({ key: 'viewport.summaryReading', params: {} });
  } else if (model.partSize) {
    const size = { x: f(model.partSize.x), y: f(model.partSize.y) };
    items.push(
      model.partCentred
        ? { key: 'viewport.summaryPart', params: size }
        : { key: 'viewport.summaryPartPlaced', params: size },
    );
  }
  items.push({
    key: options.zero === 'center' ? 'viewport.summaryZeroCenter' : 'viewport.summaryZeroCorner',
    params: {},
  });
  return items;
}
