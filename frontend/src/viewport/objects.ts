/** Construction des objets three.js de la vue 3D à partir du modèle de scène. */

import {
  BoxGeometry,
  BufferGeometry,
  CanvasTexture,
  CircleGeometry,
  Color,
  DoubleSide,
  EdgesGeometry,
  Float32BufferAttribute,
  Group,
  Line,
  LineBasicMaterial,
  LineDashedMaterial,
  LineLoop,
  LineSegments,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  SRGBColorSpace,
  Sprite,
  SpriteMaterial,
  Vector3,
  type Material,
  type Object3D,
} from 'three';

import { LABEL_FONT_PX, VIEWPORT_PALETTE as P } from './palette';
import type { Box3, SceneModel, Vec3 } from './scene';

/** Textes déjà traduits affichés dans la vue. */
export interface SceneLabels {
  bed: string | null;
  length: string | null;
  width: string | null;
  excess: string | null;
}

const LABEL_KIND = 'dinosoft-label';
const GRID_STEP_MM = 100;
const LIFT_MM = 0.3;

/** Passe des coordonnées machine (Z vers le haut, Y vers l'arrière) à celles de three.js. */
export function toThree(p: Vec3): Vector3 {
  return new Vector3(p.x, p.z, -p.y);
}

function segments(pairs: [Vec3, Vec3][], material: Material): LineSegments {
  const positions = pairs.flatMap(([a, b]) => [...toThree(a).toArray(), ...toThree(b).toArray()]);
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  return new LineSegments(geometry, material);
}

function polyline(points: Vec3[], closed: boolean, material: Material): Line {
  const geometry = new BufferGeometry().setFromPoints(points.map(toThree));
  return closed ? new LineLoop(geometry, material) : new Line(geometry, material);
}

function boxMesh(box: Box3, material: Material | Material[]): Mesh {
  const size = { x: box.max.x - box.min.x, y: box.max.y - box.min.y, z: box.max.z - box.min.z };
  const mesh = new Mesh(new BoxGeometry(size.x, size.z, size.y), material);
  mesh.position.copy(
    toThree({
      x: (box.min.x + box.max.x) / 2,
      y: (box.min.y + box.max.y) / 2,
      z: (box.min.z + box.max.z) / 2,
    }),
  );
  return mesh;
}

/** Texte toujours lisible (halo sombre), dimensionné en pixels d'écran par `scaleLabels`. */
export function makeLabel(text: string, color: string, fontPx: number): Sprite | null {
  if (typeof document === 'undefined') return null;
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('2d');
  if (!context) return null;
  const ratio = 2;
  const font = `700 ${fontPx * ratio}px Roboto, system-ui, sans-serif`;
  context.font = font;
  const width = Math.ceil(context.measureText(text).width + 12 * ratio);
  const height = Math.ceil(fontPx * ratio * 1.6);
  canvas.width = width;
  canvas.height = height;
  context.font = font;
  context.textBaseline = 'middle';
  context.lineJoin = 'round';
  context.lineWidth = 4 * ratio;
  context.strokeStyle = P.halo;
  context.strokeText(text, 6 * ratio, height / 2);
  context.fillStyle = color;
  context.fillText(text, 6 * ratio, height / 2);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  const sprite = new Sprite(
    new SpriteMaterial({ map: texture, depthTest: false, depthWrite: false, transparent: true }),
  );
  sprite.renderOrder = 10;
  sprite.center.set(0, 0.5);
  sprite.userData = { kind: LABEL_KIND, width: width / ratio, height: height / ratio };
  return sprite;
}

/** Met chaque texte de la vue à sa taille en pixels pour l'échelle donnée (mm par pixel). */
export function scaleLabels(root: Object3D, mmPerPixel: number): void {
  root.traverse((object) => {
    const data = object.userData as { kind?: string; width?: number; height?: number };
    if (data.kind === LABEL_KIND && data.width && data.height) {
      object.scale.set(data.width * mmPerPixel, data.height * mmPerPixel, 1);
    }
  });
}

function addLabel(
  group: Group,
  text: string | null,
  color: string,
  at: Vec3,
  fontPx: number,
): void {
  if (!text) return;
  const label = makeLabel(text, color, fontPx);
  if (!label) return;
  label.position.copy(toThree(at));
  group.add(label);
}

function addBed(group: Group, model: SceneModel, labels: SceneLabels): void {
  if (!model.bed) return;
  const { x, y } = model.bed;
  const plane = new Mesh(
    new PlaneGeometry(x, y),
    new MeshBasicMaterial({ color: new Color(P.bedFill), side: DoubleSide }),
  );
  plane.rotation.x = -Math.PI / 2;
  plane.position.copy(toThree({ x: x / 2, y: y / 2, z: -LIFT_MM }));
  group.add(plane);

  const grid: [Vec3, Vec3][] = [];
  for (let gx = GRID_STEP_MM; gx < x; gx += GRID_STEP_MM)
    grid.push([
      { x: gx, y: 0, z: 0 },
      { x: gx, y, z: 0 },
    ]);
  for (let gy = GRID_STEP_MM; gy < y; gy += GRID_STEP_MM)
    grid.push([
      { x: 0, y: gy, z: 0 },
      { x, y: gy, z: 0 },
    ]);
  group.add(segments(grid, new LineBasicMaterial({ color: new Color(P.grid) })));

  const outline = polyline(
    [
      { x: 0, y: 0, z: 0 },
      { x, y: 0, z: 0 },
      { x, y, z: 0 },
      { x: 0, y, z: 0 },
    ],
    true,
    new LineDashedMaterial({ color: new Color(P.bedEdge), dashSize: 12, gapSize: 8 }),
  );
  outline.computeLineDistances();
  group.add(outline);
  addLabel(group, labels.bed, P.bedLabel, { x: -x * 0.06, y: y * 0.55, z: 0 }, LABEL_FONT_PX.small);
}

function addStock(group: Group, model: SceneModel, labels: SceneLabels): void {
  const stock = model.stock;
  if (!stock) return;
  const { min, max } = stock;
  const length = max.x - min.x;
  const width = max.y - min.y;
  const shift = Math.min(length, width) * 0.05;

  const shadow = new Mesh(
    new PlaneGeometry(length, width),
    new MeshBasicMaterial({ color: new Color(P.shadow), transparent: true, opacity: 0.35 }),
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.copy(
    toThree({ x: (min.x + max.x) / 2 + shift, y: (min.y + max.y) / 2 - shift, z: -LIFT_MM / 2 }),
  );
  group.add(shadow);

  const face = (color: string): MeshBasicMaterial =>
    new MeshBasicMaterial({ color: new Color(color) });
  const side = face(P.woodSide);
  const front = face(P.woodFront);
  const mesh = boxMesh(stock, [side, side, face(P.woodTop), side, front, front]);
  group.add(mesh);

  const edgeColor = model.overflow ? P.errorEdge : P.woodEdge;
  const edges = new LineSegments(
    new EdgesGeometry(mesh.geometry),
    new LineBasicMaterial({ color: new Color(edgeColor) }),
  );
  edges.position.copy(mesh.position);
  group.add(edges);

  const grain: [Vec3, Vec3][] = [];
  for (let j = 1; j < 7; j += 1) {
    const gy = min.y + (width * j) / 7;
    grain.push([
      { x: min.x + length * 0.02, y: gy + width * 0.01 * Math.sin(j * 1.7), z: max.z + LIFT_MM },
      { x: max.x - length * 0.02, y: gy - width * 0.01 * Math.sin(j * 2.3), z: max.z + LIFT_MM },
    ]);
  }
  group.add(segments(grain, new LineBasicMaterial({ color: new Color(P.woodGrain) })));

  const gap = Math.max(length, width) * 0.08;
  const tick = gap / 3;
  const dimensionLines: [Vec3, Vec3][] = [
    [
      { x: min.x, y: min.y - gap, z: 0 },
      { x: max.x, y: min.y - gap, z: 0 },
    ],
    [
      { x: min.x, y: min.y - gap - tick, z: 0 },
      { x: min.x, y: min.y - gap + tick, z: 0 },
    ],
    [
      { x: max.x, y: min.y - gap - tick, z: 0 },
      { x: max.x, y: min.y - gap + tick, z: 0 },
    ],
    [
      { x: max.x + gap, y: min.y, z: 0 },
      { x: max.x + gap, y: max.y, z: 0 },
    ],
    [
      { x: max.x + gap - tick, y: min.y, z: 0 },
      { x: max.x + gap + tick, y: min.y, z: 0 },
    ],
    [
      { x: max.x + gap - tick, y: max.y, z: 0 },
      { x: max.x + gap + tick, y: max.y, z: 0 },
    ],
  ];
  group.add(segments(dimensionLines, new LineBasicMaterial({ color: new Color(P.dimension) })));
  addLabel(
    group,
    labels.length,
    model.overflow?.axis === 'x' ? P.error : P.dimensionText,
    { x: (min.x + max.x) / 2, y: min.y - gap * 1.6, z: 0 },
    LABEL_FONT_PX.small,
  );
  addLabel(
    group,
    labels.width,
    model.overflow?.axis === 'y' ? P.error : P.dimensionText,
    { x: max.x + gap * 1.3, y: (min.y + max.y) / 2, z: 0 },
    LABEL_FONT_PX.small,
  );

  if (model.overflow) {
    group.add(
      boxMesh(
        model.overflow.zone,
        new MeshBasicMaterial({ color: new Color(P.errorEdge), transparent: true, opacity: 0.45 }),
      ),
    );
    addLabel(group, labels.excess, P.error, model.overflow.anchor, LABEL_FONT_PX.error);
  }
}

function addContours(group: Group, model: SceneModel): void {
  if (!model.stock || model.contours.length === 0) return;
  const z = model.stock.max.z + LIFT_MM * 2;
  const material = new LineBasicMaterial({
    color: new Color(model.partOverflow ? P.errorEdge : P.contour),
  });
  for (const contour of model.contours) {
    group.add(
      polyline(
        contour.points.map((p) => ({ x: p.x, y: p.y, z })),
        contour.closed,
        material,
      ),
    );
  }
}

function addZero(group: Group, model: SceneModel): void {
  const zero = model.zero;
  const stock = model.stock;
  if (!zero || !stock) return;
  const reach = Math.min(
    80,
    Math.max(20, Math.min(stock.max.x - stock.min.x, stock.max.y - stock.min.y) * 0.35),
  );
  const axes: [Vec3, string, string][] = [
    [{ x: zero.x + reach, y: zero.y, z: zero.z }, P.axisX, 'X'],
    [{ x: zero.x, y: zero.y + reach, z: zero.z }, P.axisY, 'Y'],
    [{ x: zero.x, y: zero.y, z: zero.z + reach }, P.axisZ, 'Z'],
  ];
  for (const [end, color, letter] of axes) {
    const line = polyline(
      [zero, end],
      false,
      new LineBasicMaterial({ color: new Color(color), depthTest: false }),
    );
    line.renderOrder = 5;
    group.add(line);
    addLabel(group, letter, color, end, LABEL_FONT_PX.axis);
  }
  const dot = new Mesh(
    new CircleGeometry(reach * 0.08, 24),
    new MeshBasicMaterial({ color: new Color(P.zeroDot), depthTest: false }),
  );
  dot.rotation.x = -Math.PI / 2;
  dot.position.copy(toThree({ ...zero, z: zero.z + LIFT_MM * 3 }));
  dot.renderOrder = 6;
  group.add(dot);
}

/** Groupe three.js complet : plateau, brut, contour de la pièce, repère du zéro, textes. */
export function buildSceneObjects(model: SceneModel, labels: SceneLabels): Group {
  const group = new Group();
  addBed(group, model, labels);
  addStock(group, model, labels);
  addContours(group, model);
  addZero(group, model);
  return group;
}

/** Libère géométries, matériaux et textures d'un groupe construit par `buildSceneObjects`. */
export function disposeSceneObjects(root: Object3D): void {
  root.traverse((object) => {
    const item = object as Partial<Mesh>;
    item.geometry?.dispose();
    const materials = item.material ? ([] as Material[]).concat(item.material) : [];
    for (const material of materials) {
      (material as SpriteMaterial).map?.dispose();
      material.dispose();
    }
  });
}
