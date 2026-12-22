import { describe, expect, it } from 'vitest';

import type { PartView } from '@/api/types';
import {
  ORBIT_LIMITS,
  VIEW_BASES,
  buildSceneModel,
  describeScene,
  frameBox,
  framingBox,
  mmPerPixel,
  orbitDirection,
  placePolylines,
  rotatedSize,
  stockOrigin,
  turnAroundCentre,
  zeroPosition,
} from '@/viewport/scene';

import { partView } from './support/setup';

const TRAVEL = { x: 600, y: 400, z: 100 };
const STOCK = { x: 300, y: 200, z: 18 };
const fmt = (n: number): string => String(n);
const CENTRED = { offset_x_mm: 60, offset_y_mm: 40, rotation_deg: 0 as const, margin_mm: null };

function boundsOf(points: { x: number; y: number }[]) {
  const box = { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity };
  for (const p of points) {
    box.minX = Math.min(box.minX, p.x);
    box.minY = Math.min(box.minY, p.y);
    box.maxX = Math.max(box.maxX, p.x);
    box.maxY = Math.max(box.maxY, p.y);
  }
  return box;
}

describe('scène de l’étape Brut', () => {
  it('une rotation de 90° échange largeur et longueur', () => {
    const geometry = partView().geometry;
    expect(rotatedSize(geometry, 0)).toEqual({ x: 180, y: 120 });
    expect(rotatedSize(geometry, 90)).toEqual({ x: 120, y: 180 });
    expect(rotatedSize(geometry, 270)).toEqual({ x: 120, y: 180 });
    const placed = placePolylines(geometry, {
      offset_x_mm: 10,
      offset_y_mm: 5,
      rotation_deg: 90,
      margin_mm: null,
    });
    const box = boundsOf(placed.flatMap((p) => p.points));
    expect(box).toEqual({ minX: 10, minY: 5, maxX: 130, maxY: 185 });
  });

  it('tourne la pièce en gardant le centre de sa boîte englobante', () => {
    const geometry = partView().geometry;
    const turned = turnAroundCentre(geometry, CENTRED, 90);
    expect(turned).toEqual({ offset_x_mm: 90, offset_y_mm: 10, rotation_deg: 90, margin_mm: null });
    expect(turnAroundCentre(geometry, turned, 180)).toEqual({ ...CENTRED, rotation_deg: 180 });
    expect(turnAroundCentre(geometry, turned, 270)).toEqual({ ...turned, rotation_deg: 270 });
  });

  it('dessine un dessin de 200 000 points sans dépasser la pile d’appels', () => {
    const count = 200_000;
    const points = Array.from({ length: count }, (_, i) => ({
      x: 100 + 100 * Math.cos((2 * Math.PI * i) / count),
      y: 50 + 50 * Math.sin((2 * Math.PI * i) / count),
    }));
    const geometry = {
      polylines: [{ points, closed: true }],
      bounding_box: { min_x: 0, min_y: 0, max_x: 200, max_y: 100 },
      source_unit: 'mm',
    };
    const placed = placePolylines(geometry, { ...CENTRED, rotation_deg: 90 });
    expect(placed[0]?.points).toHaveLength(count);
    const box = boundsOf(placed[0]?.points ?? []);
    expect(box.minX).toBeCloseTo(60, 6);
    expect(box.maxX).toBeCloseTo(160, 6);
    expect(box.minY).toBeCloseTo(40, 6);
    expect(box.maxY).toBeCloseTo(240, 6);
  });

  it('n’affiche le contour qu’au placement renvoyé par le serveur', () => {
    const pending = buildSceneModel({
      travel: TRAVEL,
      stock: STOCK,
      zero: 'corner',
      part: partView(),
      overflow: null,
      partOverflow: false,
    });
    expect(pending.contours).toEqual([]);
    expect(pending.partSize).toEqual({ x: 180, y: 120 });
    const model = buildSceneModel({
      travel: TRAVEL,
      stock: STOCK,
      zero: 'corner',
      part: partView({ effective_placement: CENTRED }),
      overflow: null,
      partOverflow: false,
    });
    expect(model.stock?.min).toEqual({ x: 150, y: 100, z: 0 });
    const box = boundsOf(model.contours.flatMap((p) => p.points));
    expect(box).toEqual({ minX: 210, minY: 140, maxX: 390, maxY: 260 });
    expect(model.partCentred).toBe(true);
  });

  it('suit le placement du serveur quand il est choisi', () => {
    const placement = { offset_x_mm: 0, offset_y_mm: 0, rotation_deg: 180 as const, margin_mm: 3 };
    const part: PartView = partView({ placement, effective_placement: placement });
    const model = buildSceneModel({
      travel: TRAVEL,
      stock: STOCK,
      zero: 'corner',
      part,
      overflow: null,
      partOverflow: false,
    });
    const box = boundsOf(model.contours.flatMap((p) => p.points));
    expect(box).toEqual({ minX: 150, minY: 100, maxX: 330, maxY: 220 });
    expect(model.partCentred).toBe(false);
  });

  it('cale à l’origine un brut qui dépasse le plateau et chiffre le dépassement', () => {
    expect(stockOrigin({ x: 300, y: 435, z: 18 }, TRAVEL)).toEqual({ x: 150, y: 0, z: 0 });
    const model = buildSceneModel({
      travel: TRAVEL,
      stock: { x: 300, y: 435, z: 18 },
      zero: 'corner',
      part: null,
      overflow: { axis: 'y', excessMm: 35 },
      partOverflow: false,
    });
    expect(model.overflow?.zone.min.y).toBe(400);
    expect(model.overflow?.anchor).toEqual({ x: 300, y: 435, z: 18 });
  });

  it('place le point zéro au coin avant gauche ou au centre du dessus', () => {
    const box = { min: { x: 150, y: 100, z: 0 }, max: { x: 450, y: 300, z: 18 } };
    expect(zeroPosition(box, 'corner')).toEqual({ x: 150, y: 100, z: 18 });
    expect(zeroPosition(box, 'center')).toEqual({ x: 300, y: 200, z: 18 });
  });

  it('cadre le plateau entier ou seulement le brut', () => {
    const model = buildSceneModel({
      travel: TRAVEL,
      stock: STOCK,
      zero: 'corner',
      part: null,
      overflow: null,
      partOverflow: false,
    });
    expect(framingBox(model, 'bed')?.max).toEqual({ x: 600, y: 400, z: 18 });
    expect(framingBox(model, 'content')).toEqual(model.stock);
    const top = frameBox({ min: { x: 0, y: 0, z: 0 }, max: { x: 600, y: 400, z: 0 } }, 'top', 2, 0);
    expect(top.halfWidth).toBe(400);
    expect(top.halfHeight).toBe(200);
    expect(top.target).toEqual({ x: 300, y: 200, z: 0 });
  });

  it('résume la scène en phrases traduisibles', () => {
    expect(
      describeScene(
        buildSceneModel({
          travel: TRAVEL,
          stock: null,
          zero: 'corner',
          part: null,
          overflow: null,
          partOverflow: false,
        }),
        { materialLabel: 'Pin', zero: 'corner', reading: false, format: fmt, formatExcess: fmt },
      ),
    ).toEqual([{ key: 'viewport.summaryEmpty', params: {} }]);

    const items = describeScene(
      buildSceneModel({
        travel: TRAVEL,
        stock: STOCK,
        zero: 'center',
        part: partView(),
        overflow: null,
        partOverflow: false,
      }),
      { materialLabel: 'Pin', zero: 'center', reading: false, format: fmt, formatExcess: fmt },
    );
    expect(items).toEqual([
      { key: 'viewport.summary', params: { x: '300', y: '200', z: '18', material: 'Pin' } },
      { key: 'viewport.summaryPart', params: { x: '180', y: '120' } },
      { key: 'viewport.summaryZeroCenter', params: {} },
    ]);
  });
});

describe('rotation libre de la vue', () => {
  it('incline à peine la vue de dessus pour pouvoir tourner autour de Z', () => {
    const top = orbitDirection('top');
    expect(Math.acos(top.z)).toBeCloseTo(ORBIT_LIMITS.minPolar, 6);
    expect(top.x).toBeCloseTo(0, 6);
    expect(top.y).toBeLessThan(0);
    expect(Math.hypot(top.x, top.y, top.z)).toBeCloseTo(1, 6);
  });

  it('garde la vue de face et la vue 3/4 telles quelles', () => {
    expect(orbitDirection('front')).toEqual(VIEW_BASES.front.toCamera);
    expect(orbitDirection('iso')).toEqual(VIEW_BASES.iso.toCamera);
  });

  it('ne descend jamais sous le plateau', () => {
    expect(ORBIT_LIMITS.maxPolar).toBeLessThanOrEqual(Math.PI / 2);
    for (const view of ['top', 'front', 'iso'] as const) {
      expect(orbitDirection(view).z).toBeGreaterThanOrEqual(-1e-9);
    }
  });

  it('garde les étiquettes à taille fixe quand on zoome', () => {
    expect(mmPerPixel(400, 1, 800)).toBeCloseTo(1, 9);
    expect(mmPerPixel(400, 2, 800)).toBeCloseTo(0.5, 9);
    expect(mmPerPixel(400, 0, 0)).toBeGreaterThan(0);
  });
});
