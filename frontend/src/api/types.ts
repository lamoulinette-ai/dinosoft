/** Types des échanges avec le serveur, alignés sur les modèles Pydantic. */

export type Axis = 'x' | 'y' | 'z';

export interface Axes {
  x: number;
  y: number;
  z: number;
}

export interface ChipLoad {
  diameter_mm: number;
  chip_load_mm: number;
}

export interface Material {
  id: string;
  family: 'wood' | 'panel' | 'plastic' | 'metal';
  cutting_speed_m_per_min: number;
  depth_factor: number;
  chip_loads: ChipLoad[];
}

export interface SpindleProfile {
  kind: 'pwm' | 'relay' | 'vfd' | 'manual';
  min_rpm: number | null;
  max_rpm: number | null;
}

export interface MachineProfile {
  id: string;
  name: string;
  controller: 'fluidnc' | 'grbl' | 'grblhal';
  travel: Axes;
  max_rate_mm_per_min: Axes;
  acceleration_mm_per_s2: Axes;
  spindle: SpindleProfile;
  has_probe: boolean;
  has_homing: boolean;
  rigidity: number;
}

export interface ProfileList {
  active_id: string;
  active_is_example: boolean;
  profiles: MachineProfile[];
}

export interface Stock {
  kind: 'block';
  x: number;
  y: number;
  z: number;
  material_id: string;
}

export interface WorkZero {
  x: 'left' | 'center' | 'right';
  y: 'front' | 'center' | 'back';
  z: 'top' | 'bottom';
}

export interface Point {
  x: number;
  y: number;
}

export interface Polyline {
  points: Point[];
  closed: boolean;
}

export interface BoundingBox {
  min_x: number;
  min_y: number;
  max_x: number;
  max_y: number;
}

export interface PartGeometry {
  polylines: Polyline[];
  bounding_box: BoundingBox;
  source_unit: string;
}

export type Rotation = 0 | 90 | 180 | 270;

export interface PartPlacement {
  offset_x_mm: number;
  offset_y_mm: number;
  rotation_deg: Rotation;
  margin_mm: number | null;
}

export interface PartSource {
  format: 'step' | 'stl' | 'obj' | '3mf' | 'svg' | 'dxf' | 'template';
  path: string | null;
  file_name: string | null;
  template: Record<string, unknown> | null;
  placement: PartPlacement | null;
}

export interface PartView {
  file_name: string;
  format: 'svg' | 'dxf';
  geometry: PartGeometry;
  placement: PartPlacement | null;
  effective_placement: PartPlacement | null;
}

export interface Recipe {
  schema_version: 1;
  name: string;
  machine_profile_id: string;
  stock: Stock | null;
  work_zero: WorkZero;
  part: PartSource | null;
  tools: unknown[];
  preparation: unknown;
  roughing: unknown;
  finishing: unknown;
}

export interface StoredRecipe {
  id: string;
  updated_at: string;
  recipe: Recipe;
}

export interface RecipeSummary {
  id: string;
  name: string;
  updated_at: string;
  has_stock: boolean;
  has_part: boolean;
}

export type ErrorParams = Record<string, string | number>;

/** Erreur à afficher : clé `errors.<code>` et ses paramètres. */
export interface ErrorInfo {
  code: string;
  params: ErrorParams;
}
