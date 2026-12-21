<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

import type { Axis } from '@/api/types';
import HelpButton from '@/components/HelpButton.vue';
import { useErrorText } from '@/composables/useErrorText';
import { useMachineStore } from '@/stores/machine';
import { useRecipeStore } from '@/stores/recipe';
import { formatMm } from '@/utils/format';
import type { ZeroChoice } from '@/viewport/scene';

const i18n = useI18n();
const { t, locale } = i18n;
const errorText = useErrorText();
const recipe = useRecipeStore();
const { activeProfile } = storeToRefs(useMachineStore());

const DIMENSIONS: { axis: Axis; key: 'stock.length' | 'stock.width' | 'stock.thickness' }[] = [
  { axis: 'x', key: 'stock.length' },
  { axis: 'y', key: 'stock.width' },
  { axis: 'z', key: 'stock.thickness' },
];

const materialOptions = computed(() =>
  recipe.materials.map((material) => ({
    value: material.id,
    label: i18n.te(`materials.${material.id}`) ? t(`materials.${material.id}`) : material.id,
  })),
);

const maxLegend = computed(() => {
  const travel = activeProfile.value?.travel;
  if (!travel) return '';
  return t('stock.max', {
    x: formatMm(travel.x, locale.value),
    y: formatMm(travel.y, locale.value),
  });
});

const zeroOptions = computed(() =>
  (['corner', 'center'] as const).map((value) => ({
    value,
    label: value === 'corner' ? t('stock.zeroCorner') : t('stock.zeroCenter'),
    attrs: { 'aria-pressed': String(recipe.zero === value) },
  })),
);

function toNumber(value: string | number | null): number | null {
  if (value === null || value === '') return null;
  const number = typeof value === 'number' ? value : Number(String(value).replace(',', '.'));
  return Number.isFinite(number) ? number : null;
}

function onZero(value: ZeroChoice): void {
  recipe.setZero(value);
}
</script>

<template>
  <div class="stock-form column">
    <div class="column stock-form__group">
      <div class="row no-wrap items-center">
        <label for="stock-material" class="ds-field-label">{{ t('stock.material') }}</label>
        <HelpButton :label="t('stock.helpMaterial')" :text="t('stock.helpMaterialText')" />
      </div>
      <q-select
        for="stock-material"
        class="ds-field"
        outlined
        emit-value
        map-options
        :model-value="recipe.materialId"
        :options="materialOptions"
        :error="recipe.materialError !== null"
        :error-message="errorText(recipe.materialError)"
        :hide-bottom-space="recipe.materialError === null"
        @update:model-value="recipe.setMaterial"
      />
    </div>

    <fieldset class="ds-fieldset column stock-form__group">
      <legend class="ds-field-label stock-form__legend">
        {{ t('stock.dimensions') }}
        <span class="stock-form__max" :class="recipe.stockError ? 'ds-error' : 'ds-muted'">
          {{ maxLegend }}
        </span>
      </legend>
      <div class="stock-form__grid">
        <div v-for="dimension in DIMENSIONS" :key="dimension.axis" class="column stock-form__cell">
          <label :for="`stock-${dimension.axis}`" class="stock-form__dim-label">
            {{ t(dimension.key) }}
          </label>
          <q-input
            :for="`stock-${dimension.axis}`"
            class="ds-field"
            outlined
            type="number"
            inputmode="decimal"
            min="0"
            step="any"
            placeholder="—"
            :suffix="t('stock.unit')"
            :model-value="recipe.dimensions[dimension.axis]"
            :error="recipe.invalidAxis === dimension.axis"
            :aria-invalid="recipe.invalidAxis === dimension.axis ? 'true' : undefined"
            :aria-describedby="recipe.invalidAxis === dimension.axis ? 'stock-error' : undefined"
            no-error-icon
            hide-bottom-space
            @update:model-value="(value) => recipe.setDimension(dimension.axis, toNumber(value))"
          />
        </div>
      </div>
      <p
        v-if="recipe.stockError"
        id="stock-error"
        role="alert"
        class="ds-error row no-wrap q-ma-none"
      >
        <q-icon name="warning_amber" size="18px" class="q-mr-xs" />
        <span>{{ errorText(recipe.stockError) }}</span>
      </p>
    </fieldset>

    <fieldset class="ds-fieldset column stock-form__group">
      <legend class="ds-field-label row no-wrap items-center">
        {{ t('stock.zero') }}
        <HelpButton :label="t('stock.helpZero')" :text="t('stock.helpZeroText')" />
      </legend>
      <q-btn-toggle
        :model-value="recipe.zero"
        :options="zeroOptions"
        spread
        no-caps
        unelevated
        class="stock-form__zero"
        toggle-color="primary"
        @update:model-value="onZero"
      />
    </fieldset>
  </div>
</template>

<style scoped>
.stock-form {
  gap: 12px;
}
.stock-form__group {
  gap: 6px;
}
.stock-form__legend {
  padding: 0;
  margin-bottom: 2px;
}
.stock-form__max {
  font-size: var(--ds-font-small);
  font-weight: 400;
}
.stock-form__grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}
.stock-form__cell {
  gap: 4px;
  min-width: 0;
}
.stock-form__dim-label {
  font-size: var(--ds-font-small);
  color: var(--ds-text-2);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.stock-form__zero :deep(.q-btn) {
  min-height: 48px;
  font-size: var(--ds-font-label);
}
.stock-form__zero {
  border: 1px solid var(--ds-field-border);
}
</style>
