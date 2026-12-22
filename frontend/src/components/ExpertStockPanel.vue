<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import type { PartPlacement, Rotation } from '@/api/types';
import { useErrorText } from '@/composables/useErrorText';
import { useRecipeStore } from '@/stores/recipe';
import { parseDecimal } from '@/utils/format';
import { turnAroundCentre } from '@/viewport/scene';

const { t } = useI18n();
const errorText = useErrorText();
const recipe = useRecipeStore();

const ROTATIONS: Rotation[] = [0, 90, 180, 270];

const draft = reactive<PartPlacement>({
  offset_x_mm: 0,
  offset_y_mm: 0,
  rotation_deg: 0,
  margin_mm: null,
});

const nameDraft = ref(recipe.name);
const nameError = ref<string | null>(null);
const renaming = ref(false);

watch(
  () => recipe.name,
  (value) => {
    if (!renaming.value) nameDraft.value = value;
  },
);

function onNameInput(value: string | number | null): void {
  nameDraft.value = value === null ? '' : String(value);
  nameError.value = null;
}

/** Enregistre le nom saisi s'il a changé ; un nom vide est signalé sans appel au serveur. */
async function commitName(): Promise<void> {
  if (renaming.value) return;
  const typed = nameDraft.value.trim();
  if (typed === '') {
    nameError.value = t('stock.nameEmpty');
    return;
  }
  if (typed === recipe.name) {
    nameDraft.value = recipe.name;
    nameError.value = null;
    return;
  }
  renaming.value = true;
  const result = await recipe.rename(typed);
  renaming.value = false;
  nameDraft.value = recipe.name;
  if (result.saved) nameError.value = null;
  else nameError.value = result.rejected ? t('stock.nameRejected') : errorText(result.error);
}

const applied = computed(() => recipe.part?.effective_placement ?? null);
const busy = computed(() => recipe.placing || recipe.importing);

function resetDraft(): void {
  const placement = applied.value ?? recipe.part?.placement ?? null;
  if (placement) Object.assign(draft, placement);
}

watch(applied, resetDraft, { immediate: true });

/** Axe du décalage refusé par le serveur (pièce hors du brut), ou `null`. */
const invalidOffset = computed<'x' | 'y' | null>(() => {
  const error = recipe.partError;
  if (error?.code !== 'part.exceeds_stock') return null;
  const axis = error.params.axis;
  return axis === 'x' || axis === 'y' ? axis : null;
});

const OFFSETS = [
  { axis: 'x', field: 'offset_x_mm', key: 'stock.offsetX' },
  { axis: 'y', field: 'offset_y_mm', key: 'stock.offsetY' },
] as const;

const rotationOptions = computed(() =>
  ROTATIONS.map((deg) => ({
    value: deg,
    label: t('stock.rotationValue', { deg }),
    attrs: { 'aria-pressed': String(draft.rotation_deg === deg) },
  })),
);

async function send(change: Partial<PartPlacement>): Promise<void> {
  Object.assign(draft, change);
  if (!(await recipe.updatePlacement({ ...draft }))) resetDraft();
}

function setOffset(field: 'offset_x_mm' | 'offset_y_mm', value: string | number | null): void {
  const number = parseDecimal(value);
  if (number !== null) void send({ [field]: number });
}

function setRotation(rotation: Rotation): void {
  const geometry = recipe.part?.geometry;
  if (geometry) void send(turnAroundCentre(geometry, { ...draft }, rotation));
}

function setMargin(value: string | number | null): void {
  const number = parseDecimal(value);
  void send({ margin_mm: number !== null && number >= 0 ? number : null });
}
</script>

<template>
  <div class="expert-stock column q-pa-md">
    <q-input
      for="recipe-name"
      class="ds-field"
      outlined
      :label="t('stock.recipeName')"
      :model-value="nameDraft"
      :disable="!recipe.recipeId"
      :error="nameError !== null"
      :error-message="nameError ?? undefined"
      :aria-invalid="nameError !== null ? 'true' : undefined"
      hide-bottom-space
      @update:model-value="onNameInput"
      @blur="commitName"
      @keydown.enter.prevent="commitName"
    />

    <p v-if="!recipe.part" class="ds-muted q-ma-none">{{ t('stock.placementNeedsPart') }}</p>
    <p v-else-if="!applied" class="ds-muted q-ma-none">{{ t('stock.placementNeedsStock') }}</p>
    <template v-else>
      <div class="expert-stock__row">
        <q-input
          v-for="offset in OFFSETS"
          :key="offset.axis"
          :for="`placement-${offset.axis}`"
          class="ds-field"
          outlined
          type="number"
          inputmode="decimal"
          step="any"
          debounce="600"
          :label="t(offset.key)"
          :suffix="t('stock.unit')"
          :model-value="draft[offset.field]"
          :disable="busy"
          :error="invalidOffset === offset.axis"
          :aria-invalid="invalidOffset === offset.axis ? 'true' : undefined"
          :aria-describedby="invalidOffset === offset.axis ? 'placement-error' : undefined"
          no-error-icon
          hide-bottom-space
          @update:model-value="(value) => setOffset(offset.field, value)"
        />
      </div>
      <p
        v-if="invalidOffset"
        id="placement-error"
        class="ds-error row no-wrap q-ma-none expert-stock__error"
      >
        <q-icon name="warning_amber" size="18px" class="q-mr-xs" />
        <span>{{ errorText(recipe.partError) }}</span>
      </p>
      <fieldset class="ds-fieldset column expert-stock__group">
        <legend class="ds-field-label q-mb-xs">{{ t('stock.rotation') }}</legend>
        <q-btn-toggle
          :model-value="draft.rotation_deg"
          :options="rotationOptions"
          spread
          no-caps
          unelevated
          toggle-color="primary"
          class="expert-stock__rotation"
          :disable="busy"
          @update:model-value="setRotation"
        />
      </fieldset>
      <q-input
        class="ds-field"
        outlined
        type="number"
        inputmode="decimal"
        min="0"
        step="any"
        debounce="600"
        :label="t('stock.margin')"
        :placeholder="t('stock.marginAuto')"
        :suffix="t('stock.unit')"
        :model-value="draft.margin_mm"
        :disable="busy"
        @update:model-value="setMargin"
      />
      <q-btn
        flat
        no-caps
        icon="filter_center_focus"
        class="ds-outline-btn self-start"
        :label="t('stock.recentre')"
        :disable="busy || recipe.part.placement === null"
        @click="recipe.updatePlacement(null)"
      />
    </template>
  </div>
</template>

<style scoped>
.expert-stock {
  gap: 12px;
}
.expert-stock__row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
.expert-stock__group {
  gap: 4px;
}
.expert-stock__rotation {
  border: 1px solid var(--ds-field-border);
}
.expert-stock__rotation :deep(.q-btn) {
  min-height: 48px;
}
</style>
