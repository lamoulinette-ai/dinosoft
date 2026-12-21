<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';
import { useRouter } from 'vue-router';

import { STEPS, useWorkflowStore, type StepId } from '@/stores/workflow';

const { t } = useI18n();
const router = useRouter();
const workflow = useWorkflowStore();
const { current } = storeToRefs(workflow);

async function open(step: StepId): Promise<void> {
  if (workflow.goTo(step)) await router.push({ name: 'step', params: { step } });
}
</script>

<template>
  <nav class="step-rail row no-wrap q-px-sm q-py-xs" :aria-label="t('steps.rail')">
    <q-btn
      v-for="(step, index) in STEPS"
      :key="step"
      class="step-rail__step col"
      no-caps
      unelevated
      :color="step === current ? 'primary' : 'grey-3'"
      :text-color="step === current ? 'white' : 'dark'"
      :disable="!workflow.isReachable(step)"
      :aria-current="step === current ? 'step' : undefined"
      :title="workflow.isReachable(step) ? t(`steps.${step}.hint`) : t('workflow.locked')"
      @click="open(step)"
    >
      <q-avatar
        size="28px"
        :color="workflow.isValidated(step) ? 'positive' : 'white'"
        :text-color="workflow.isValidated(step) ? 'white' : 'primary'"
        class="q-mr-sm"
      >
        <q-icon
          v-if="workflow.isValidated(step)"
          name="check"
          :aria-label="t('workflow.validated')"
        />
        <span v-else>{{ index + 1 }}</span>
      </q-avatar>
      <span class="step-rail__label">{{ t(`steps.${step}.label`) }}</span>
    </q-btn>
  </nav>
</template>

<style scoped>
.step-rail {
  gap: 8px;
}
.step-rail__step {
  min-height: 56px;
  min-width: 0;
  font-size: 1rem;
}
.step-rail__step :deep(.q-btn__content) {
  flex-wrap: nowrap;
}
.step-rail__label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
@media (max-width: 899px) {
  .step-rail__step {
    font-size: 0.9rem;
    padding: 0 6px;
  }
}
</style>
