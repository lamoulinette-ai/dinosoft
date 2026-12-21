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

function accessibleName(step: StepId): string {
  const label = t(`steps.${step}.label`);
  if (!workflow.isReachable(step)) return `${label}, ${t('workflow.locked')}`;
  if (workflow.isValidated(step)) return `${label}, ${t('workflow.validated')}`;
  return label;
}
</script>

<template>
  <nav class="step-rail row no-wrap items-center" :aria-label="t('steps.rail')">
    <template v-for="(step, index) in STEPS" :key="step">
      <q-btn
        flat
        no-caps
        class="step-rail__step"
        :class="{
          'step-rail__step--current': step === current,
          'step-rail__step--locked': !workflow.isReachable(step),
        }"
        :disable="!workflow.isReachable(step)"
        :aria-current="step === current ? 'step' : undefined"
        :aria-label="accessibleName(step)"
        :title="workflow.isReachable(step) ? t(`steps.${step}.hint`) : t('workflow.locked')"
        @click="open(step)"
      >
        <span class="step-rail__dot row flex-center" aria-hidden="true">
          <q-icon v-if="workflow.isValidated(step)" name="check" size="16px" />
          <q-icon v-else-if="!workflow.isReachable(step)" name="lock" size="15px" />
          <span v-else>{{ index + 1 }}</span>
        </span>
        <span class="step-rail__label">{{ t(`steps.${step}.label`) }}</span>
      </q-btn>
      <span v-if="index < STEPS.length - 1" class="step-rail__line col" aria-hidden="true" />
    </template>
  </nav>
</template>

<style scoped>
.step-rail {
  min-height: 64px;
  padding: 0 24px;
  background: var(--ds-surface);
  border-bottom: 1px solid var(--ds-border);
}
.step-rail__step {
  min-height: 48px;
  padding: 0 4px;
  font-size: var(--ds-font-label);
  font-weight: 500;
  color: var(--ds-muted);
}
.step-rail__step :deep(.q-btn__content) {
  flex-wrap: nowrap;
  gap: 10px;
}
.step-rail__step--current {
  font-weight: 700;
  color: var(--ds-step-current);
}
.step-rail__step.disabled {
  opacity: 1 !important;
}
.step-rail__dot {
  width: 28px;
  height: 28px;
  flex-shrink: 0;
  border-radius: 50%;
  border: 1.5px solid var(--ds-field-border);
  background: var(--ds-surface-3);
  color: var(--ds-muted);
  font-size: var(--ds-font-small);
  font-weight: 500;
}
.step-rail__step--current .step-rail__dot {
  border-color: var(--q-primary);
  background: var(--q-primary);
  color: var(--ds-on-dark);
}
.step-rail__step--locked .step-rail__dot {
  border-style: dashed;
}
.step-rail__label {
  white-space: nowrap;
}
.step-rail__line {
  min-width: 12px;
  height: 2px;
  margin: 0 14px;
  background: var(--ds-border);
}
@media (max-width: 899px) {
  .step-rail {
    padding: 0 8px;
  }
  .step-rail__line {
    margin: 0 6px;
  }
  .step-rail__label {
    font-size: var(--ds-font-small);
  }
}
</style>
