<script setup lang="ts">
import { computed, reactive, watch } from 'vue';
import { useI18n } from 'vue-i18n';

import type { PartPlacement, Rotation } from '@/api/types';
import { useRecipeStore } from '@/stores/recipe';

const { t } = useI18n();
const recipe = useRecipeStore();

const ROTATIONS: Rotation[] = [0, 90, 180, 270];

const draft = reactive<PartPlacement>({
  offset_x_mm: 0,
  offset_y_mm: 0,
  rotation_deg: 0,
  margin_mm: null,
});

const applied = computed(() => recipe.part?.effective_placement ?? null);

watch(
  applied,
  (placement) => {
    if (placement) Object.assign(draft, placement);
  },
  { immediate: true },
);

const rotationOptions = computed(() =>
  ROTATIONS.map((deg) => ({
    value: deg,
    label: t('stock.rotationValue', { deg }),
    attrs: { 'aria-pressed': String(draft.rotation_deg === deg) },
  })),
);

function toNumber(value: string | number | null): number | null {
  if (value === null || value === '') return null;
  const number = typeof value === 'number' ? value : Number(String(value).replace(',', '.'));
  return Number.isFinite(number) ? number : null;
}

function send(change: Partial<PartPlacement>): void {
  Object.assign(draft, change);
  void recipe.updatePlacement({ ...draft });
}

function setOffset(axis: 'offset_x_mm' | 'offset_y_mm', value: string | number | null): void {
  const number = toNumber(value);
  if (number !== null) send({ [axis]: number });
}

function setMargin(value: string | number | null): void {
  const number = toNumber(value);
  send({ margin_mm: number !== null && number >= 0 ? number : null });
}
</script>

<template>
  <div class="expert-stock column q-pa-md">
    <q-input
      class="ds-field"
      outlined
      readonly
      :label="t('stock.recipeName')"
      :model-value="recipe.name"
    />

    <p v-if="!recipe.part" class="ds-muted q-ma-none">{{ t('stock.placementNeedsPart') }}</p>
    <p v-else-if="!applied" class="ds-muted q-ma-none">{{ t('stock.placementNeedsStock') }}</p>
    <template v-else>
      <div class="expert-stock__row">
        <q-input
          class="ds-field"
          outlined
          type="number"
          inputmode="decimal"
          step="any"
          debounce="600"
          :label="t('stock.offsetX')"
          :suffix="t('stock.unit')"
          :model-value="draft.offset_x_mm"
          :disable="recipe.placing"
          @update:model-value="(value) => setOffset('offset_x_mm', value)"
        />
        <q-input
          class="ds-field"
          outlined
          type="number"
          inputmode="decimal"
          step="any"
          debounce="600"
          :label="t('stock.offsetY')"
          :suffix="t('stock.unit')"
          :model-value="draft.offset_y_mm"
          :disable="recipe.placing"
          @update:model-value="(value) => setOffset('offset_y_mm', value)"
        />
      </div>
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
          :disable="recipe.placing"
          @update:model-value="(deg: Rotation) => send({ rotation_deg: deg })"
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
        :disable="recipe.placing"
        @update:model-value="setMargin"
      />
      <q-btn
        flat
        no-caps
        icon="filter_center_focus"
        class="ds-outline-btn self-start"
        :label="t('stock.recentre')"
        :disable="recipe.placing || recipe.part.placement === null"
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
