import { defineStore } from 'pinia';
import { computed, reactive, ref } from 'vue';

import { FAILED, api, toErrorInfo } from '@/api/client';
import type {
  Axes,
  Axis,
  ErrorInfo,
  Material,
  PartPlacement,
  PartView,
  Stock,
  WorkZero,
} from '@/api/types';
import { useMachineStore } from '@/stores/machine';
import { useWorkflowStore } from '@/stores/workflow';
import type { ZeroChoice } from '@/viewport/scene';

/** Matière proposée par défaut à l'arrivée sur l'étape Brut. */
export const DEFAULT_MATERIAL_ID = 'wood.pine';

/** Point zéro envoyé au serveur pour chaque choix proposé (toujours sur le dessus du brut). */
export const WORK_ZEROS: Record<ZeroChoice, WorkZero> = {
  corner: { x: 'left', y: 'front', z: 'top' },
  center: { x: 'center', y: 'center', z: 'top' },
};

const AXES: readonly Axis[] = ['x', 'y', 'z'];
const STOCK_FIELD_CODES = new Set(['stock.exceeds_travel', 'stock.below_minimum']);

function isAxis(value: unknown): value is Axis {
  return typeof value === 'string' && (AXES as readonly string[]).includes(value);
}

export const useRecipeStore = defineStore('recipe', () => {
  const machine = useMachineStore();
  const workflow = useWorkflowStore();

  const recipeId = ref<string | null>(null);
  const name = ref('');
  const starting = ref(false);
  const materials = ref<Material[]>([]);
  const materialId = ref(DEFAULT_MATERIAL_ID);
  const dimensions = reactive<Record<Axis, number | null>>({ x: null, y: null, z: null });
  const zero = ref<ZeroChoice>('corner');
  const part = ref<PartView | null>(null);
  const pendingFileName = ref<string | null>(null);
  const importing = ref(false);
  const saving = ref(false);
  const placing = ref(false);

  const stockError = ref<ErrorInfo | null>(null);
  const materialError = ref<ErrorInfo | null>(null);
  const partError = ref<ErrorInfo | null>(null);
  const generalError = ref<ErrorInfo | null>(null);

  const hasDimensions = computed(() =>
    AXES.every((axis) => {
      const value = dimensions[axis];
      return typeof value === 'number' && Number.isFinite(value) && value > 0;
    }),
  );

  const stockSize = computed<Axes | null>(() =>
    hasDimensions.value
      ? { x: dimensions.x as number, y: dimensions.y as number, z: dimensions.z as number }
      : null,
  );

  const stock = computed<Stock | null>(() =>
    stockSize.value ? { kind: 'block', ...stockSize.value, material_id: materialId.value } : null,
  );

  const workZero = computed<WorkZero>(() => WORK_ZEROS[zero.value]);

  /** Axe du champ de dimension à signaler, d'après l'erreur du brut. */
  const invalidAxis = computed<Axis | null>(() => {
    const axis = stockError.value?.params.axis;
    return isAxis(axis) ? axis : null;
  });

  const hasError = computed(
    () =>
      stockError.value !== null ||
      materialError.value !== null ||
      partError.value !== null ||
      generalError.value !== null,
  );

  /** Clé i18n de la raison qui empêche de valider l'étape, ou `null` si elle est valide. */
  const blockingReason = computed<string | null>(() => {
    if (!recipeId.value)
      return generalError.value ? 'workflow.reasonServer' : 'workflow.reasonStarting';
    if (importing.value) return 'workflow.reasonReading';
    if (!hasDimensions.value) return 'workflow.reasonDimensions';
    if (hasError.value) return 'workflow.reasonFix';
    return null;
  });

  const canValidate = computed(
    () => blockingReason.value === null && !saving.value && !placing.value,
  );

  function assignError(error: unknown): void {
    const info = toErrorInfo(error);
    if (STOCK_FIELD_CODES.has(info.code)) stockError.value = info;
    else if (info.code === 'material.unknown') materialError.value = info;
    else if (info.code.startsWith('part.')) partError.value = info;
    else generalError.value = info;
  }

  function edited(): void {
    workflow.invalidateFrom('stock');
  }

  async function loadMaterials(): Promise<void> {
    materials.value = await api.listMaterials();
    const first = materials.value[0];
    if (first && !materials.value.some((m) => m.id === materialId.value)) {
      materialId.value = first.id;
    }
  }

  /** Charge matières et profils, puis crée la recette brouillon sur le profil actif. */
  async function start(defaultName: string): Promise<void> {
    if (recipeId.value || starting.value) return;
    starting.value = true;
    generalError.value = null;
    try {
      const [, loaded] = await Promise.all([loadMaterials(), machine.loadProfiles()]);
      if (!loaded || !machine.activeId) {
        generalError.value = machine.profileError ?? { code: FAILED, params: {} };
        return;
      }
      const stored = await api.createRecipe(defaultName, machine.activeId);
      recipeId.value = stored.id;
      name.value = stored.recipe.name;
    } catch (error) {
      generalError.value = toErrorInfo(error);
    } finally {
      starting.value = false;
    }
  }

  function setDimension(axis: Axis, value: number | null): void {
    dimensions[axis] = value;
    stockError.value = null;
    if (partError.value?.code === 'part.exceeds_stock') partError.value = null;
    edited();
  }

  function setMaterial(id: string): void {
    materialId.value = id;
    materialError.value = null;
    edited();
  }

  function setZero(choice: ZeroChoice): void {
    zero.value = choice;
    edited();
  }

  /** Signale un fichier refusé avant l'envoi (extension hors de SVG et DXF). */
  function rejectFile(fileName: string): void {
    const dot = fileName.lastIndexOf('.');
    const extension = dot >= 0 ? fileName.slice(dot).toLowerCase() : fileName;
    partError.value = { code: 'part.unsupported_format', params: { extension } };
  }

  function dismissPartError(): void {
    partError.value = null;
  }

  /** Enregistre brut et point zéro ; renvoie `true` si le serveur les accepte. */
  async function saveStock(): Promise<boolean> {
    const id = recipeId.value;
    if (!id || !stock.value || !canValidate.value) return false;
    saving.value = true;
    generalError.value = null;
    try {
      await api.updateStock(id, stock.value, workZero.value);
      if (part.value) part.value = await api.getPart(id);
      return true;
    } catch (error) {
      assignError(error);
      return false;
    } finally {
      saving.value = false;
    }
  }

  /** Envoie le dessin de la pièce dès qu'il est choisi. */
  async function importPart(file: File): Promise<void> {
    const id = recipeId.value;
    if (!id || importing.value) return;
    importing.value = true;
    pendingFileName.value = file.name;
    partError.value = null;
    try {
      part.value = await api.uploadPart(id, file);
      edited();
    } catch (error) {
      assignError(error);
    } finally {
      importing.value = false;
      pendingFileName.value = null;
    }
  }

  /** Change le placement de la pièce ; `null` revient au centrage automatique. */
  async function updatePlacement(placement: PartPlacement | null): Promise<void> {
    const id = recipeId.value;
    if (!id || !part.value) return;
    placing.value = true;
    partError.value = null;
    try {
      part.value = await api.updatePlacement(id, placement);
      edited();
    } catch (error) {
      assignError(error);
    } finally {
      placing.value = false;
    }
  }

  return {
    recipeId,
    name,
    starting,
    materials,
    materialId,
    dimensions,
    zero,
    part,
    pendingFileName,
    importing,
    saving,
    placing,
    stockError,
    materialError,
    partError,
    generalError,
    hasDimensions,
    stockSize,
    stock,
    workZero,
    invalidAxis,
    hasError,
    blockingReason,
    canValidate,
    start,
    setDimension,
    setMaterial,
    setZero,
    rejectFile,
    dismissPartError,
    saveStock,
    importPart,
    updatePlacement,
  };
});
