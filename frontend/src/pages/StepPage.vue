<script setup lang="ts">
import { computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute } from 'vue-router';

import ExpertStockPanel from '@/components/ExpertStockPanel.vue';
import StockForm from '@/components/StockForm.vue';
import StockViewport from '@/components/StockViewport.vue';
import { useErrorText } from '@/composables/useErrorText';
import { useReducedMotion } from '@/composables/useReducedMotion';
import { useRecipeStore } from '@/stores/recipe';
import { isStepId, useWorkflowStore, type StepId } from '@/stores/workflow';

const { t } = useI18n();
const route = useRoute();
const workflow = useWorkflowStore();
const recipe = useRecipeStore();
const errorText = useErrorText();
const reducedMotion = useReducedMotion();

const SLIDE_MS = 300;

const step = computed<StepId>(() => (isStepId(route.params.step) ? route.params.step : 'stock'));

watch(step, (value) => workflow.goTo(value), { immediate: true });

function pageStyle(offset: number, height: number): Record<string, string> {
  return { '--page-height': `${height - offset}px`, minHeight: `${height - offset}px` };
}
</script>

<template>
  <q-page v-if="step === 'stock'" class="step-page step-page--stock" :style-fn="pageStyle">
    <StockViewport class="step-page__view" />

    <aside class="step-page__panel ds-panel column no-wrap">
      <div>
        <h1 class="step-page__title q-my-none">{{ t('steps.stock.label') }}</h1>
        <p class="step-page__hint ds-muted q-mt-xs q-mb-none">{{ t('steps.stock.hint') }}</p>
      </div>

      <div
        v-if="recipe.generalError"
        role="alert"
        class="step-page__alert ds-error row no-wrap items-center"
      >
        <q-icon name="error_outline" size="20px" class="q-mr-xs" />
        <span class="col">{{ errorText(recipe.generalError) }}</span>
        <q-btn
          v-if="recipe.startFailed"
          flat
          no-caps
          icon="refresh"
          class="step-page__alert-btn step-page__retry"
          :label="t('workflow.retry')"
          :loading="recipe.starting"
          @click="recipe.retryStart"
        />
        <q-btn
          flat
          no-caps
          class="step-page__alert-btn step-page__dismiss"
          :label="t('workflow.dismiss')"
          @click="recipe.dismissGeneralError"
        />
      </div>

      <StockForm />

      <q-expansion-item
        class="step-page__expert"
        :duration="reducedMotion ? 0 : SLIDE_MS"
        icon="tune"
        :label="t('options.expert')"
        :caption="t('options.expertStockHint')"
      >
        <ExpertStockPanel />
      </q-expansion-item>
    </aside>
  </q-page>

  <q-page v-else class="step-page row q-col-gutter-md q-pa-md">
    <section class="col-12 col-md-8" :aria-label="t('viewport.label')">
      <div class="step-page__placeholder flex flex-center text-body1 q-pa-lg">
        {{ t('viewport.placeholder') }}
      </div>
    </section>

    <aside class="col-12 col-md-4">
      <div class="ds-panel">
        <div class="q-pa-md">
          <h1 class="step-page__title q-my-none">{{ t(`steps.${step}.label`) }}</h1>
          <p class="step-page__hint q-mt-sm q-mb-none">{{ t(`steps.${step}.hint`) }}</p>
        </div>
        <q-separator />
        <div class="q-pa-md">
          <h2 class="ds-field-label q-my-none">{{ t('options.title') }}</h2>
        </div>
        <q-expansion-item
          icon="tune"
          :label="t('options.expert')"
          :caption="t('options.expertHint')"
        />
      </div>
    </aside>
  </q-page>
</template>

<style scoped>
.step-page--stock {
  display: flex;
  gap: 16px;
  padding: 16px;
}
.step-page__view {
  flex: 1 1 auto;
  min-width: 0;
}
.step-page__panel {
  width: 400px;
  flex-shrink: 0;
  gap: 12px;
  padding: 12px 16px;
  overflow-y: auto;
}
.step-page__title {
  font-size: var(--ds-font-title);
  font-weight: 500;
  line-height: 1.2;
}
.step-page__hint {
  font-size: var(--ds-font-body);
}
.step-page__alert {
  gap: 4px;
}
.step-page__alert-btn {
  min-height: 48px;
  min-width: 48px;
  color: var(--ds-error-text);
}
.step-page__expert {
  margin-top: auto;
  flex-shrink: 0;
  border: 1px solid var(--ds-border);
  border-radius: var(--ds-radius);
  background: var(--ds-surface-2);
}
.step-page__expert :deep(.q-item) {
  min-height: 48px;
}
.step-page__expert :deep(.q-item__label--caption) {
  font-size: var(--ds-font-small);
  color: var(--ds-muted);
}
.step-page__placeholder {
  min-height: 40vh;
  border: 2px dashed currentColor;
  border-radius: var(--ds-radius);
  text-align: center;
  color: var(--ds-muted);
}
@media (min-width: 1024px) {
  .step-page--stock {
    height: var(--page-height);
  }
  .step-page__placeholder {
    min-height: 60vh;
  }
}
@media (max-width: 1023px) {
  .step-page--stock {
    flex-direction: column;
  }
  .step-page__view {
    min-height: 50vh;
  }
  .step-page__panel {
    width: auto;
  }
}
</style>
