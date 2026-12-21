<script setup lang="ts">
import { computed, watch } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRoute } from 'vue-router';

import { isStepId, useWorkflowStore, type StepId } from '@/stores/workflow';

const { t } = useI18n();
const route = useRoute();
const workflow = useWorkflowStore();

const step = computed<StepId>(() => (isStepId(route.params.step) ? route.params.step : 'stock'));

watch(step, (value) => workflow.goTo(value), { immediate: true });
</script>

<template>
  <q-page class="step-page row q-col-gutter-md q-pa-md">
    <section class="col-12 col-md-8" :aria-label="t('viewport.label')">
      <div class="viewport flex flex-center text-grey-7 text-body1 q-pa-lg">
        {{ t('viewport.placeholder') }}
      </div>
    </section>

    <aside class="col-12 col-md-4">
      <q-card flat bordered>
        <q-card-section>
          <h1 class="text-h5 q-my-none">{{ t(`steps.${step}.label`) }}</h1>
          <p class="text-body1 q-mt-sm q-mb-none">{{ t(`steps.${step}.hint`) }}</p>
        </q-card-section>

        <q-separator />

        <q-card-section>
          <h2 class="text-subtitle1 text-weight-medium q-my-none">{{ t('options.title') }}</h2>
        </q-card-section>

        <q-expansion-item
          icon="tune"
          :label="t('options.expert')"
          :caption="t('options.expertHint')"
        />

        <q-card-actions class="q-pa-md">
          <q-btn
            unelevated
            no-caps
            size="lg"
            class="full-width"
            :color="workflow.isValidated(step) ? 'positive' : 'primary'"
            :icon="workflow.isValidated(step) ? 'check' : 'done_all'"
            :label="workflow.isValidated(step) ? t('workflow.validated') : t('workflow.validate')"
            @click="workflow.validate(step)"
          />
        </q-card-actions>
      </q-card>
    </aside>
  </q-page>
</template>

<style scoped>
.viewport {
  min-height: 40vh;
  border: 2px dashed var(--q-grey-5, #bdbdbd);
  border-radius: 8px;
  text-align: center;
}
@media (min-width: 1024px) {
  .viewport {
    min-height: 60vh;
  }
}
</style>
