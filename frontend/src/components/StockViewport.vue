<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { computed, defineAsyncComponent, ref } from 'vue';
import { useI18n } from 'vue-i18n';

import { useMachineStore } from '@/stores/machine';
import { useRecipeStore } from '@/stores/recipe';
import { formatExcessMm, formatMm } from '@/utils/format';
import type { SceneLabels } from '@/viewport/objects';
import PartImport from '@/components/PartImport.vue';
import { isPartFile } from '@/utils/partFiles';
import { VIEWPORT_PALETTE } from '@/viewport/palette';
import {
  buildSceneModel,
  describeScene,
  type CameraView,
  type Framing,
  type Overflow,
} from '@/viewport/scene';

const StockCanvas = defineAsyncComponent(() => import('@/components/StockCanvas.vue'));

const i18n = useI18n();
const { t, locale } = i18n;
const recipe = useRecipeStore();
const { activeProfile } = storeToRefs(useMachineStore());

const view = ref<CameraView>('iso');
const framing = ref<Framing>('bed');
const resetToken = ref(0);
const dragging = ref(false);

const canDrop = computed(() => recipe.recipeId !== null && !recipe.partBusy);
const showDropFrame = computed(() => canDrop.value && recipe.part === null);

function carriesFiles(event: DragEvent): boolean {
  return Array.from(event.dataTransfer?.types ?? []).includes('Files');
}

function onDragOver(event: DragEvent): void {
  if (!canDrop.value || !carriesFiles(event)) return;
  event.preventDefault();
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy';
  dragging.value = true;
}

function onDragLeave(): void {
  dragging.value = false;
}

async function onDrop(event: DragEvent): Promise<void> {
  dragging.value = false;
  const file = event.dataTransfer?.files[0];
  if (!canDrop.value || !file) return;
  event.preventDefault();
  if (isPartFile(file.name)) await recipe.importPart(file);
  else recipe.rejectFile(file.name);
}

const CAMERAS: {
  view: CameraView;
  key: 'viewport.cameraTop' | 'viewport.cameraFront' | 'viewport.camera34';
}[] = [
  { view: 'top', key: 'viewport.cameraTop' },
  { view: 'front', key: 'viewport.cameraFront' },
  { view: 'iso', key: 'viewport.camera34' },
];

const mm = (value: number): string => formatMm(value, locale.value);
const excessMm = (value: number): string => formatExcessMm(value, locale.value);

const overflow = computed<Overflow | null>(() => {
  const error = recipe.stockError;
  if (error?.code !== 'stock.exceeds_travel') return null;
  const { axis, excess_mm: excess } = error.params;
  if ((axis !== 'x' && axis !== 'y' && axis !== 'z') || typeof excess !== 'number') return null;
  return { axis, excessMm: excess };
});

const model = computed(() =>
  buildSceneModel({
    travel: activeProfile.value?.travel ?? null,
    stock: recipe.stockSize,
    zero: recipe.zero,
    part: recipe.part,
    overflow: overflow.value,
    partOverflow: recipe.partError?.code === 'part.exceeds_stock',
  }),
);

const labels = computed<SceneLabels>(() => {
  const { bed, stock } = model.value;
  return {
    bed: bed ? t('viewport.bed', { x: mm(bed.x), y: mm(bed.y) }) : null,
    length: stock ? t('viewport.dimension', { value: mm(stock.max.x - stock.min.x) }) : null,
    width: stock ? t('viewport.dimension', { value: mm(stock.max.y - stock.min.y) }) : null,
    excess: overflow.value
      ? t('viewport.excess', { excess_mm: excessMm(overflow.value.excessMm) })
      : null,
  };
});

const materialLabel = computed(() =>
  i18n.te(`materials.${recipe.materialId}`)
    ? t(`materials.${recipe.materialId}`)
    : recipe.materialId,
);

const summary = computed(() => {
  const items = describeScene(model.value, {
    materialLabel: materialLabel.value,
    zero: recipe.zero,
    reading: recipe.importing,
    format: mm,
    formatExcess: excessMm,
  });
  const text = items.map((item) => t(item.key, item.params)).join(', ');
  return text.endsWith('.') ? text : `${text}.`;
});

const hasScene = computed(() => model.value.bed !== null || model.value.stock !== null);

function choose(value: CameraView): void {
  view.value = value;
  framing.value = 'bed';
  resetToken.value += 1;
}

function fit(): void {
  framing.value = 'content';
  resetToken.value += 1;
}
</script>

<template>
  <section class="stock-viewport ds-panel column no-wrap" :aria-label="t('viewport.label')">
    <div class="stock-viewport__bar row no-wrap items-center">
      <h2 class="stock-viewport__title col q-my-none">{{ t('viewport.label') }}</h2>
      <div
        role="group"
        class="stock-viewport__cameras row no-wrap"
        :aria-label="t('viewport.camera')"
      >
        <q-btn
          v-for="camera in CAMERAS"
          :key="camera.view"
          flat
          no-caps
          class="stock-viewport__camera"
          :class="{ 'stock-viewport__camera--on': view === camera.view }"
          :aria-pressed="String(view === camera.view)"
          :label="t(camera.key)"
          @click="choose(camera.view)"
        />
      </div>
      <q-btn
        flat
        no-caps
        icon="fit_screen"
        class="ds-outline-btn stock-viewport__fit"
        :label="t('viewport.fit')"
        @click="fit"
      />
    </div>

    <div
      class="stock-viewport__stage col relative-position"
      @dragover="onDragOver"
      @dragleave="onDragLeave"
      @drop="onDrop"
    >
      <div class="stock-viewport__image" role="img" :aria-label="summary">
        <StockCanvas
          v-if="hasScene"
          :model="model"
          :labels="labels"
          :view="view"
          :framing="framing"
          :reset-token="resetToken"
        />
      </div>
      <div
        v-if="showDropFrame || dragging"
        aria-hidden="true"
        class="stock-viewport__drop-frame"
        :class="{ 'stock-viewport__drop-frame--active': dragging }"
      />
      <p v-if="hasScene" class="stock-viewport__orbit-hint q-ma-none">
        {{ t('viewport.orbitHint') }}
      </p>
      <p v-if="!model.stock" class="stock-viewport__hint absolute-center q-ma-none">
        {{ t('viewport.emptyHint') }}
      </p>
      <div
        v-if="recipe.importing"
        role="status"
        class="stock-viewport__pill absolute-top row no-wrap items-center"
      >
        <q-spinner size="20px" class="stock-viewport__spinner" />
        <span>{{ t('viewport.computing') }}</span>
      </div>
    </div>

    <PartImport />
    <p class="stock-viewport__summary q-ma-none">{{ summary }}</p>
  </section>
</template>

<style scoped>
.stock-viewport__drop-frame {
  position: absolute;
  inset: 12px;
  border: 2px dashed v-bind('VIEWPORT_PALETTE.dropFrame');
  border-radius: var(--ds-radius);
  pointer-events: none;
}
.stock-viewport__drop-frame--active {
  border-color: v-bind('VIEWPORT_PALETTE.dropFrameActive');
  background: v-bind('VIEWPORT_PALETTE.dropFrameFill');
}
.stock-viewport__orbit-hint {
  position: absolute;
  right: 24px;
  bottom: 22px;
  padding: 4px 10px;
  border-radius: 6px;
  background: v-bind('VIEWPORT_PALETTE.hintBackground');
  font-size: var(--ds-font-small);
  color: v-bind('VIEWPORT_PALETTE.bedLabel');
  pointer-events: none;
}
.stock-viewport {
  overflow: hidden;
  min-height: 360px;
}
.stock-viewport__bar {
  gap: 8px;
  padding: 8px 8px 8px 16px;
  border-bottom: 1px solid var(--ds-divider);
}
.stock-viewport__title {
  font-size: var(--ds-font-label);
  font-weight: 500;
  line-height: 1.4;
  color: var(--ds-text-2);
}
.stock-viewport__cameras {
  gap: 2px;
  padding: 3px;
  border-radius: var(--ds-radius);
  background: var(--ds-surface-3);
}
.stock-viewport__camera {
  min-height: 48px;
  padding: 0 18px;
  border-radius: 6px;
  font-size: var(--ds-font-label);
  color: var(--ds-text-2);
}
.stock-viewport__camera--on {
  background: var(--ds-cam-on);
  color: var(--ds-accent-text);
  box-shadow: var(--ds-cam-shadow);
}
.stock-viewport__fit {
  font-size: var(--ds-font-label);
}
.stock-viewport__stage {
  min-height: 0;
  background: var(--ds-viewport-bg);
}
.stock-viewport__image {
  position: absolute;
  inset: 0;
}
.stock-viewport__hint {
  padding: 12px 16px;
  max-width: 80%;
  text-align: center;
  background: var(--ds-surface);
  border: 1px solid var(--ds-border);
  border-radius: var(--ds-radius);
  font-size: var(--ds-font-body);
  color: var(--ds-muted);
}
.stock-viewport__pill {
  top: 16px;
  left: 50%;
  right: auto;
  transform: translateX(-50%);
  gap: 10px;
  padding: 10px 16px;
  background: var(--ds-surface);
  border: 1px solid var(--ds-border);
  border-radius: 20px;
  font-size: var(--ds-font-body);
  color: var(--ds-text);
}
.stock-viewport__spinner {
  color: var(--ds-accent-icon);
}
.stock-viewport__summary {
  padding: 12px 16px;
  border-top: 1px solid var(--ds-divider);
  font-size: var(--ds-font-body);
  color: var(--ds-text-2);
}
</style>
