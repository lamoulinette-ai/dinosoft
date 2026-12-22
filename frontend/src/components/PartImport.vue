<script setup lang="ts">
import type { QFile } from 'quasar';
import { computed, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { useErrorText } from '@/composables/useErrorText';
import { useRecipeStore } from '@/stores/recipe';
import { formatMm } from '@/utils/format';
import { PART_ACCEPT } from '@/utils/partFiles';
import { rotatedSize } from '@/viewport/scene';

const { t, locale } = useI18n();
const errorText = useErrorText();
const recipe = useRecipeStore();

const picker = ref<QFile | null>(null);
const selected = ref<File | null>(null);

const fileName = computed(() => {
  if (recipe.importing) return recipe.pendingFileName;
  if (recipe.part) return recipe.part.file_name;
  if (recipe.partBroken) return recipe.brokenFileName ?? t('stock.partFileUnknown');
  return null;
});

const broken = computed(() => !recipe.importing && recipe.partBroken);
const hasStoredPart = computed(() => recipe.part !== null || recipe.partBroken);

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
    <div class="part-import__bar row no-wrap items-center">
      <label for="part-file" class="part-import__label ds-field-label">{{ t('stock.part') }}</label>
      <q-file
        v-show="!fileName"
        ref="picker"
        v-model="selected"
        for="part-file"
        class="part-import__drop col"
        :accept="PART_ACCEPT"
        borderless
        dense
        :label="t('stock.importPart')"
        :disable="!recipe.recipeId || recipe.placing || recipe.removing"
        @update:model-value="onFile"
        @rejected="onRejected"
      >
        <template #prepend>
          <q-icon name="upload" />
        </template>
        <template #append>
          <span class="part-import__or-drop">{{ t('stock.orDrop') }}</span>
        </template>
      </q-file>

      <div v-if="fileName" class="part-import__card col row no-wrap items-center">
        <q-spinner v-if="recipe.importing" size="22px" class="part-import__icon" />
        <q-icon
          v-else-if="broken"
          name="error_outline"
          size="22px"
          class="part-import__icon part-import__icon--broken"
        />
        <q-icon v-else name="description" size="22px" class="part-import__icon" />
        <span class="part-import__name ellipsis" :title="fileName">{{ fileName }}</span>
        <span v-if="broken" role="alert" class="part-import__broken ds-error ellipsis">
          {{ t('stock.partBroken') }}
        </span>
        <span
          v-else
          class="part-import__details ds-muted ellipsis"
          :role="recipe.importing ? 'status' : undefined"
        >
          {{ details }}
        </span>
      </div>
      <q-btn
        v-if="hasStoredPart"
        no-caps
        flat
        icon="delete_outline"
        class="ds-outline-btn part-import__action part-import__remove"
        :label="t('stock.removePart')"
        :disable="recipe.partBusy"
        @click="recipe.removePart"
      />
      <q-btn
        v-if="fileName"
        no-caps
        flat
        icon="upload"
        class="ds-outline-btn part-import__action part-import__replace"
        :label="t('stock.replace')"
        :disable="recipe.partBusy"
        @click="replace"
      />
    </div>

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
  padding: 8px 8px 8px 16px;
  border-top: 1px solid var(--ds-divider);
}
.part-import__bar {
  gap: 12px;
  min-height: 48px;
}
.part-import__label {
  flex-shrink: 0;
  margin: 0;
}
.part-import__drop {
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
  min-height: 44px;
}
.part-import__or-drop {
  font-size: var(--ds-font-small);
  color: var(--ds-muted);
}
.part-import__card {
  min-width: 0;
  gap: 10px;
}
.part-import__icon {
  flex-shrink: 0;
  color: var(--ds-accent-icon);
}
.part-import__name {
  min-width: 0;
  font-size: var(--ds-font-body);
  font-weight: 500;
}
.part-import__details {
  flex-shrink: 0;
  max-width: 60%;
  font-size: var(--ds-font-small);
}
.part-import__icon--broken {
  color: var(--ds-error-text);
}
.part-import__broken {
  flex-shrink: 0;
  max-width: 60%;
  font-weight: 500;
}
.part-import__action {
  flex-shrink: 0;
  min-height: 48px;
}
.part-import__dismiss {
  min-width: 48px;
  color: var(--ds-error-text);
}
</style>
