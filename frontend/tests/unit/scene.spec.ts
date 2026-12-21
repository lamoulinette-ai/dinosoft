import { describe, expect, it } from 'vitest';

import type { PartView } from '@/api/types';
import {
  buildSceneModel,
  centeredPlacement,
  describeScene,
  frameBox,
  framingBox,
  placePolylines,
  rotatedSize,
  stockOrigin,
  zeroPosition,
} from '@/viewport/scene';

import { partView } from './support/setup';

const TRAVEL = { x: 600, y: 400, z: 100 };
const STOCK = { x: 300, y: 200, z: 18 };
const fmt = (n: number): string => String(n);

function boundsOf(points: { x: number; y: number }[]) {
  return {
    minX: Math.min(...points.map((p) => p.x)),
    minY: Math.min(...points.map((p) => p.y)),
    maxX: Math.max(...points.map((p) => p.x)),
    maxY: Math.max(...points.map((p) => p.y)),
  };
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

  it('centre la pièce sur le brut quand aucun placement n’est choisi', () => {
    expect(centeredPlacement(partView().geometry, STOCK)).toEqual({
      offset_x_mm: 60,
      offset_y_mm: 40,
      rotation_deg: 0,
      margin_mm: null,
    });
    const model = buildSceneModel({
      travel: TRAVEL,
      stock: STOCK,
      zero: 'corner',
      part: partView(),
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
        { materialLabel: 'Pin', zero: 'corner', reading: false, format: fmt },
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
      { materialLabel: 'Pin', zero: 'center', reading: false, format: fmt },
    );
    expect(items).toEqual([
      { key: 'viewport.summary', params: { x: '300', y: '200', z: '18', material: 'Pin' } },
      { key: 'viewport.summaryPart', params: { x: '180', y: '120' } },
      { key: 'viewport.summaryZeroCenter', params: {} },
    ]);
  });
});
