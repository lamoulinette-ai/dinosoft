import { defineStore } from 'pinia';
import { computed, reactive, ref } from 'vue';

import { FAILED, api, isValidationRefusal, toErrorInfo } from '@/api/client';
import type {
  Axes,
  Axis,
  ErrorInfo,
  Material,
  PartPlacement,
  PartView,
  RecipeSummary,
  Stock,
  StoredRecipe,
  WorkZero,
} from '@/api/types';
import { useMachineStore } from '@/stores/machine';
import { MAX_FILE_NAME_CHARS, fileExtension, isFileNameTooLong } from '@/utils/partFiles';
import { useWorkflowStore } from '@/stores/workflow';
import type { ZeroChoice } from '@/viewport/scene';

/** Matière proposée par défaut à l'arrivée sur l'étape Brut. */
export const DEFAULT_MATERIAL_ID = 'wood.pine';

/** Point zéro envoyé au serveur pour chaque choix proposé (toujours sur le dessus du brut). */
export const WORK_ZEROS: Record<ZeroChoice, WorkZero> = {
  corner: { x: 'left', y: 'front', z: 'top' },
  center: { x: 'center', y: 'center', z: 'top' },
};

/** Délai entre la dernière saisie du brut et son enregistrement automatique (ms). */
export const STOCK_SAVE_DELAY_MS = 600;

/** Issue d'un renommage : refus de validation du serveur (`rejected`) ou autre échec. */
export type RenameResult = { saved: true } | { saved: false; rejected: boolean; error: ErrorInfo };

const AXES: readonly Axis[] = ['x', 'y', 'z'];
const PART_UNREADABLE = 'part.unreadable';
const STOCK_FIELD_CODES = new Set(['stock.exceeds_travel', 'stock.below_minimum']);

function isAxis(value: unknown): value is Axis {
  return typeof value === 'string' && (AXES as readonly string[]).includes(value);
}

function isFinitePlacement(placement: PartPlacement): boolean {
  return [placement.offset_x_mm, placement.offset_y_mm, placement.margin_mm ?? 0].every((n) =>
    Number.isFinite(n),
  );
}

export const useRecipeStore = defineStore('recipe', () => {
  const machine = useMachineStore();
  const workflow = useWorkflowStore();

  const recipeId = ref<string | null>(null);
  const name = ref('');
  const startName = ref('');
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
  const removing = ref(false);
  const partBroken = ref(false);
  const brokenFileName = ref<string | null>(null);

  const stockError = ref<ErrorInfo | null>(null);
  const materialError = ref<ErrorInfo | null>(null);
  const partError = ref<ErrorInfo | null>(null);
  const generalError = ref<ErrorInfo | null>(null);
  const savedStockKey = ref<string | null>(null);

  let saveTimer: ReturnType<typeof setTimeout> | null = null;
  let saveInFlight: Promise<void> | null = null;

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

  const stockKey = computed<string | null>(() =>
    stock.value ? JSON.stringify({ stock: stock.value, work_zero: workZero.value }) : null,
  );

  /** Vrai quand le brut et le point zéro saisis sont ceux que le serveur a enregistrés. */
  const stockSaved = computed(
    () => stockKey.value !== null && stockKey.value === savedStockKey.value,
  );

  /** Vrai quand l'échec général vient du démarrage (recette brouillon non créée). */
  const startFailed = computed(() => recipeId.value === null && generalError.value !== null);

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
      partBroken.value,
  );

  /** Vrai pendant un import, un placement ou un retrait de la pièce. */
  const partBusy = computed(() => importing.value || placing.value || removing.value);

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
    () => blockingReason.value === null && !placing.value && !removing.value,
  );

  function assignError(error: unknown): void {
    const info = toErrorInfo(error);
    if (STOCK_FIELD_CODES.has(info.code)) stockError.value = info;
    else if (info.code === 'material.unknown') materialError.value = info;
    else if (info.code.startsWith('part.')) partError.value = info;
    else generalError.value = info;
  }

  /** Signale que le fichier de la pièce enregistrée est illisible ou absent. */
  function markPartBroken(): void {
    brokenFileName.value = part.value?.file_name ?? brokenFileName.value;
    part.value = null;
    partBroken.value = true;
  }

  function clearBrokenPart(): void {
    partBroken.value = false;
    brokenFileName.value = null;
  }

  /** Range une erreur venue de la pièce enregistrée : fichier illisible, ou autre erreur. */
  function assignStoredPartError(error: unknown): void {
    if (toErrorInfo(error).code === PART_UNREADABLE) markPartBroken();
    else assignError(error);
  }

  function edited(): void {
    generalError.value = null;
    workflow.invalidateFrom('stock');
  }

  function cancelScheduledSave(): void {
    if (saveTimer !== null) clearTimeout(saveTimer);
    saveTimer = null;
  }

  function scheduleSave(): void {
    cancelScheduledSave();
    if (!recipeId.value || !stock.value) return;
    saveTimer = setTimeout(() => {
      saveTimer = null;
      void flushStock();
    }, STOCK_SAVE_DELAY_MS);
  }

  async function sendStock(
    id: string,
    sent: Stock,
    zeroSent: WorkZero,
    key: string,
  ): Promise<void> {
    saving.value = true;
    try {
      await api.updateStock(id, sent, zeroSent);
      savedStockKey.value = key;
      if (part.value) part.value = await api.getPart(id);
    } catch (error) {
      if (toErrorInfo(error).code === PART_UNREADABLE) markPartBroken();
      else if (stockKey.value === key) assignError(error);
    } finally {
      saving.value = false;
    }
  }

  /**
   * Enregistre sans attendre le brut saisi s'il ne l'est pas encore, après l'envoi en cours.
   * Renvoie `true` si le serveur a enregistré la dernière valeur saisie.
   */
  async function flushStock(): Promise<boolean> {
    cancelScheduledSave();
    while (saveInFlight) await saveInFlight;
    const id = recipeId.value;
    const key = stockKey.value;
    if (!id || !stock.value || key === null) return false;
    if (key === savedStockKey.value) return true;
    saveInFlight = sendStock(id, stock.value, workZero.value, key);
    await saveInFlight;
    saveInFlight = null;
    return stockKey.value === savedStockKey.value;
  }

  async function loadMaterials(): Promise<void> {
    materials.value = await api.listMaterials();
    const first = materials.value[0];
    if (first && !materials.value.some((m) => m.id === materialId.value)) {
      materialId.value = first.id;
    }
  }

  /** Recette la plus récente si elle est vide (ni brut ni pièce) et sur le profil actif. */
  async function emptyDraft(
    summaries: RecipeSummary[],
    profileId: string,
  ): Promise<StoredRecipe | null> {
    const latest = summaries[0];
    if (!latest || latest.has_stock !== false || latest.has_part !== false) return null;
    try {
      const stored = await api.getRecipe(latest.id);
      const { recipe } = stored;
      const empty = recipe.stock === null && recipe.part === null;
      return empty && recipe.machine_profile_id === profileId ? stored : null;
    } catch {
      return null;
    }
  }

  /**
   * Charge matières et profils, puis reprend la dernière recette brouillon vide ou en crée une
   * sur le profil actif ; une liste des recettes indisponible mène à la création.
   */
  async function start(defaultName: string): Promise<void> {
    if (recipeId.value || starting.value) return;
    startName.value = defaultName;
    starting.value = true;
    generalError.value = null;
    try {
      const [, loaded, summaries] = await Promise.all([
        loadMaterials(),
        machine.loadProfiles(),
        api.listRecipes().catch((): RecipeSummary[] => []),
      ]);
      if (!loaded || !machine.activeId) {
        generalError.value = machine.profileError ?? { code: FAILED, params: {} };
        return;
      }
      const stored =
        (await emptyDraft(summaries, machine.activeId)) ??
        (await api.createRecipe(defaultName, machine.activeId));
      recipeId.value = stored.id;
      name.value = stored.recipe.name;
      scheduleSave();
    } catch (error) {
      generalError.value = toErrorInfo(error);
    } finally {
      starting.value = false;
    }
  }

  /** Relance le démarrage après un échec, avec le même nom de recette. */
  async function retryStart(): Promise<void> {
    await start(startName.value);
  }

  /** Renomme la recette ; le nom gardé est celui que renvoie le serveur. */
  async function rename(newName: string): Promise<RenameResult> {
    const id = recipeId.value;
    if (!id) return { saved: false, rejected: false, error: { code: FAILED, params: {} } };
    try {
      const stored = await api.renameRecipe(id, newName);
      name.value = stored.recipe.name;
      return { saved: true };
    } catch (error) {
      return { saved: false, rejected: isValidationRefusal(error), error: toErrorInfo(error) };
    }
  }

  /** Change une dimension (une valeur non finie compte comme vide) et planifie l'enregistrement. */
  function setDimension(axis: Axis, value: number | null): void {
    dimensions[axis] = value !== null && Number.isFinite(value) ? value : null;
    stockError.value = null;
    if (partError.value?.code === 'part.exceeds_stock') partError.value = null;
    edited();
    scheduleSave();
  }

  function setMaterial(id: string): void {
    materialId.value = id;
    materialError.value = null;
    edited();
    scheduleSave();
  }

  function setZero(choice: ZeroChoice): void {
    zero.value = choice;
    edited();
    scheduleSave();
  }

  /** Signale un fichier refusé avant l'envoi (extension hors de SVG et DXF). */
  function rejectFile(fileName: string): void {
    partError.value = {
      code: 'part.unsupported_format',
      params: { extension: fileExtension(fileName) },
    };
  }

  function dismissPartError(): void {
    partError.value = null;
  }

  function dismissGeneralError(): void {
    generalError.value = null;
  }

  /** Enregistre la dernière saisie du brut ; renvoie `true` si l'étape peut être validée. */
  async function validateStock(): Promise<boolean> {
    if (!canValidate.value) return false;
    const saved = await flushStock();
    return saved && canValidate.value;
  }

  /** Envoie le dessin de la pièce dès qu'il est choisi ; un nom trop long est refusé avant. */
  async function importPart(file: File): Promise<void> {
    const id = recipeId.value;
    if (!id || partBusy.value) return;
    if (isFileNameTooLong(file.name)) {
      partError.value = {
        code: 'part.file_name_too_long',
        params: { max_chars: MAX_FILE_NAME_CHARS },
      };
      return;
    }
    importing.value = true;
    pendingFileName.value = file.name;
    partError.value = null;
    generalError.value = null;
    try {
      part.value = await api.uploadPart(id, file);
      clearBrokenPart();
      edited();
    } catch (error) {
      assignError(error);
    } finally {
      importing.value = false;
      pendingFileName.value = null;
    }
  }

  /**
   * Change le placement de la pièce ; `null` revient au centrage automatique.
   * Renvoie `true` si le serveur l'accepte.
   */
  async function updatePlacement(placement: PartPlacement | null): Promise<boolean> {
    const id = recipeId.value;
    if (!id || !part.value || partBusy.value) return false;
    if (placement && !isFinitePlacement(placement)) return false;
    placing.value = true;
    partError.value = null;
    generalError.value = null;
    try {
      part.value = await api.updatePlacement(id, placement);
      edited();
      return true;
    } catch (error) {
      assignStoredPartError(error);
      return false;
    } finally {
      placing.value = false;
    }
  }

  /**
   * Retire la pièce de la recette (une recette déjà sans pièce compte comme retirée), puis
   * enregistre le brut saisi. Renvoie `true` si la pièce est retirée.
   */
  async function removePart(): Promise<boolean> {
    const id = recipeId.value;
    if (!id || partBusy.value) return false;
    removing.value = true;
    partError.value = null;
    generalError.value = null;
    try {
      await api.removePart(id);
    } catch (error) {
      if (toErrorInfo(error).code !== 'part.not_found') {
        assignError(error);
        return false;
      }
    } finally {
      removing.value = false;
    }
    part.value = null;
    clearBrokenPart();
    edited();
    await flushStock();
    return true;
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
    removing,
    partBusy,
    partBroken,
    brokenFileName,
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
    stockSaved,
    startFailed,
    blockingReason,
    canValidate,
    start,
    retryStart,
    rename,
    setDimension,
    setMaterial,
    setZero,
    rejectFile,
    dismissPartError,
    dismissGeneralError,
    cancelScheduledSave,
    flushStock,
    validateStock,
    importPart,
    updatePlacement,
    removePart,
  };
});
