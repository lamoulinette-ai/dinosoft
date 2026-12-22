import { LineLoop, Mesh, type LineBasicMaterial, type Object3D } from 'three';
import { describe, expect, it } from 'vitest';

import { buildSceneObjects, disposeSceneObjects, toThree } from '@/viewport/objects';
import { VIEWPORT_PALETTE } from '@/viewport/palette';
import { buildSceneModel } from '@/viewport/scene';

import { partView } from './support/setup';

const CENTRED = { offset_x_mm: 60, offset_y_mm: 40, rotation_deg: 0 as const, margin_mm: null };
const LABELS = { bed: 'Plateau', length: '300 mm', width: '435 mm', excess: '+35 mm' };

function all(root: Object3D): Object3D[] {
  const found: Object3D[] = [];
  root.traverse((object) => found.push(object));
  return found;
}

describe('objets three.js de la vue', () => {
  it('passe l’axe Y machine (vers l’arrière) en profondeur three.js', () => {
    expect(toThree({ x: 1, y: 2, z: 3 }).toArray()).toEqual([1, 3, -2]);
  });

  it('dessine le contour de la pièce et le dépassement en rouge', () => {
    const model = buildSceneModel({
      travel: { x: 600, y: 400, z: 100 },
      stock: { x: 300, y: 435, z: 18 },
      zero: 'corner',
      part: partView({ effective_placement: CENTRED }),
      overflow: { axis: 'y', excessMm: 35 },
      partOverflow: false,
    });
    const group = buildSceneObjects(model, LABELS);
    const objects = all(group);
    expect(objects.filter((o) => o instanceof LineLoop)).toHaveLength(2);
    const red = objects.filter(
      (o) =>
        o instanceof Mesh &&
        !Array.isArray(o.material) &&
        'color' in o.material &&
        (o.material as { color: { getHexString(): string } }).color.getHexString() ===
          VIEWPORT_PALETTE.errorEdge.slice(1),
    );
    expect(red).toHaveLength(1);
    expect(() => disposeSceneObjects(group)).not.toThrow();
  });

  it('dessine en rouge le contour d’une pièce qui sort du brut (part.exceeds_stock)', () => {
    const lineColours = (partOverflow: boolean): string[] => {
      const model = buildSceneModel({
        travel: { x: 600, y: 400, z: 100 },
        stock: { x: 150, y: 200, z: 18 },
        zero: 'corner',
        part: partView({ effective_placement: CENTRED }),
        overflow: null,
        partOverflow,
      });
      return all(buildSceneObjects(model, { ...LABELS, excess: null }))
        .filter((o): o is LineLoop => o instanceof LineLoop)
        .map((o) => (o.material as LineBasicMaterial).color.getHexString());
    };
    const red = VIEWPORT_PALETTE.errorEdge.slice(1);
    expect(lineColours(false)).not.toContain(red);
    expect(lineColours(true)).toContain(red);
  });

  it('ne dessine que le plateau tant qu’il n’y a pas de brut', () => {
    const model = buildSceneModel({
      travel: { x: 600, y: 400, z: 100 },
      stock: null,
      zero: 'corner',
      part: null,
      overflow: null,
      partOverflow: false,
    });
    const meshes = all(buildSceneObjects(model, { ...LABELS, excess: null })).filter(
      (o) => o instanceof Mesh,
    );
    expect(meshes).toHaveLength(1);
  });
});
