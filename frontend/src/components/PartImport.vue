<script setup lang="ts">
import type { QFile } from 'quasar';
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { useErrorText } from '@/composables/useErrorText';
import { useRecipeStore } from '@/stores/recipe';
import { formatMm } from '@/utils/format';
import { rotatedSize } from '@/viewport/scene';

const { t, locale } = useI18n();
const errorText = useErrorText();
const recipe = useRecipeStore();

const picker = ref<QFile | null>(null);
const selected = ref<File | null>(null);

const fileName = computed(() =>
  recipe.importing ? recipe.pendingFileName : (recipe.part?.file_name ?? null),
);

const details = computed(() => {
  if (recipe.importing) return t('stock.reading');
  const part = recipe.part;
  if (!part) return '';
  const rotation = part.effective_placement?.rotation_deg ?? part.placement?.rotation_deg ?? 0;
  const size = rotatedSize(part.geometry, rotation);
  const params = { x: formatMm(size.x, locale.value), y: formatMm(size.y, locale.value) };
  return part.placement === null ? t('stock.partCentred', params) : t('stock.partPlaced', params);
});

async function onFile(value: File | File[] | null): Promise<void> {
  const file = Array.isArray(value) ? value[0] : value;
  selected.value = null;
  if (file) await recipe.importPart(file);
}

function onRejected(entries: { file: File }[]): void {
  const entry = entries[0];
  if (entry) recipe.rejectFile(entry.file.name);
}

function replace(): void {
  picker.value?.pickFiles();
}
</script>

<template>
  <div class="part-import column">
    <label for="part-file" class="ds-field-label">{{ t('stock.part') }}</label>
    <q-file
      v-show="!fileName"
      ref="picker"
      v-model="selected"
      for="part-file"
      class="part-import__drop"
      accept=".svg,.dxf"
      borderless
      :label="t('stock.importPart')"
      :disable="!recipe.recipeId"
      @update:model-value="onFile"
      @rejected="onRejected"
    >
      <template #prepend>
        <q-icon name="upload" />
      </template>
    </q-file>

    <q-item v-if="fileName" class="part-import__card">
      <q-item-section avatar>
        <q-spinner v-if="recipe.importing" size="24px" class="part-import__icon" />
        <q-icon v-else name="description" size="24px" class="part-import__icon" />
      </q-item-section>
      <q-item-section>
        <q-item-label class="part-import__name ellipsis">{{ fileName }}</q-item-label>
        <q-item-label caption class="ds-muted" :role="recipe.importing ? 'status' : undefined">
          {{ details }}
        </q-item-label>
      </q-item-section>
      <q-item-section side>
        <q-btn
          no-caps
          flat
          class="ds-outline-btn"
          :label="t('stock.replace')"
          :disable="recipe.importing"
          @click="replace"
        />
      </q-item-section>
    </q-item>

    <div v-if="recipe.partError" role="alert" class="ds-error row no-wrap items-center">
      <q-icon name="warning_amber" size="18px" class="q-mr-xs" />
      <span class="col">{{ errorText(recipe.partError) }}</span>
      <q-btn
        flat
        no-caps
        dense
        class="part-import__dismiss"
        :label="t('stock.dismissError')"
        @click="recipe.dismissPartError"
      />
    </div>
  </div>
</template>

<style scoped>
.part-import {
  gap: 6px;
}
.part-import__drop {
  min-height: 64px;
  padding: 0 12px;
  border: 2px dashed var(--ds-accent-icon);
  border-radius: var(--ds-radius);
  background: var(--ds-accent-soft);
}
.part-import__drop :deep(.q-field__label),
.part-import__drop :deep(.q-icon) {
  color: var(--ds-accent-text);
  font-size: var(--ds-font-body);
  font-weight: 500;
}
.part-import__drop :deep(.q-field__control) {
  min-height: 60px;
}
.part-import__card {
  border: 1px solid var(--ds-border);
  border-radius: var(--ds-radius);
}
.part-import__icon {
  color: var(--ds-accent-icon);
}
.part-import__name {
  font-size: var(--ds-font-body);
  font-weight: 500;
}
.part-import__dismiss {
  min-width: 48px;
  color: var(--ds-error-text);
}
</style>
