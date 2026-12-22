<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';
import { useRouter } from 'vue-router';

import AppLogo from '@/components/AppLogo.vue';
import ExampleProfileBadge from '@/components/ExampleProfileBadge.vue';
import LanguageSwitcher from '@/components/LanguageSwitcher.vue';
import MachineStatusChip from '@/components/MachineStatusChip.vue';
import StepRail from '@/components/StepRail.vue';
import ThemeSwitcher from '@/components/ThemeSwitcher.vue';
import { useRecipeStore } from '@/stores/recipe';
import { useWorkflowStore } from '@/stores/workflow';

const { t, locale } = useI18n();
const router = useRouter();
const workflow = useWorkflowStore();
const recipe = useRecipeStore();
const { canGoBack, current } = storeToRefs(workflow);

const validating = ref(false);

const reasonKey = computed(() => (current.value === 'stock' ? recipe.blockingReason : null));
const canContinue = computed(() => (current.value === 'stock' ? recipe.canValidate : true));
const reasonIsError = computed(() => reasonKey.value === 'workflow.reasonFix');

async function go(step: string | null): Promise<void> {
  if (step) await router.push({ name: 'step', params: { step } });
}

async function validateAndContinue(): Promise<void> {
  const step = current.value;
  if (step === 'stock') {
    validating.value = true;
    try {
      if (!(await recipe.validateStock())) return;
    } finally {
      validating.value = false;
    }
  }
  workflow.validate(step);
  await go(workflow.next());
}

onMounted(() => {
  const date = new Intl.DateTimeFormat(locale.value, {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(new Date());
  void recipe.start(t('recipe.defaultName', { date }));
});

onBeforeUnmount(() => recipe.cancelScheduledSave());
</script>

<template>
  <q-layout view="hHh lpR fFf">
    <q-header class="app-header">
      <q-toolbar class="app-header__bar">
        <div class="col row no-wrap items-center app-header__brand">
          <AppLogo />
          <span class="app-header__title">{{ t('app.title') }}</span>
        </div>
        <ExampleProfileBadge />
        <MachineStatusChip />
        <LanguageSwitcher />
        <ThemeSwitcher />
      </q-toolbar>
      <StepRail />
    </q-header>

    <q-page-container>
      <router-view />
    </q-page-container>

    <q-footer class="app-footer">
      <q-toolbar class="app-footer__bar">
        <q-btn
          flat
          no-caps
          icon="arrow_back"
          class="app-footer__previous"
          :label="t('workflow.previous')"
          :disable="!canGoBack"
          @click="go(workflow.previous())"
        />
        <p
          class="col app-footer__reason q-my-none"
          :class="{ 'app-footer__reason--error': reasonIsError }"
          aria-live="polite"
        >
          <template v-if="reasonKey">{{ t(reasonKey) }}</template>
        </p>
        <q-btn
          unelevated
          no-caps
          color="primary"
          icon-right="arrow_forward"
          class="app-footer__next"
          :class="{ 'app-footer__next--off': !canContinue }"
          :label="t('workflow.validateContinue')"
          :disable="!canContinue || validating"
          :loading="validating"
          @click="validateAndContinue"
        />
      </q-toolbar>
    </q-footer>
  </q-layout>
</template>

<style scoped>
.app-header {
  background: var(--ds-header);
  color: var(--ds-on-dark);
}
.app-header__bar {
  min-height: 56px;
  gap: 16px;
  padding: 0 20px;
}
.app-header__brand {
  gap: 10px;
}
.app-header__title {
  font-size: var(--ds-font-brand);
  font-weight: 700;
}
.app-footer {
  background: var(--ds-surface);
  color: var(--ds-text);
  border-top: 1px solid var(--ds-border);
}
.app-footer__bar {
  min-height: 72px;
  gap: 16px;
  padding: 0 16px;
}
.app-footer__previous {
  font-size: var(--ds-font-body);
  color: var(--ds-text);
}
.app-footer__previous.disabled {
  opacity: 1 !important;
  color: var(--ds-disabled);
}
.app-footer__reason {
  text-align: right;
  font-size: var(--ds-font-label);
  color: var(--ds-muted);
}
.app-footer__reason--error {
  color: var(--ds-error-text);
}
.app-footer__next {
  min-height: 48px;
  padding: 0 20px;
  font-size: var(--ds-font-body);
  font-weight: 500;
}
.app-footer__next--off.disabled {
  opacity: 1 !important;
  background: var(--ds-cta-off-bg) !important;
  color: var(--ds-cta-off-text) !important;
}
</style>
