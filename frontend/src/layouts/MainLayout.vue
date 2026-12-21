<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';
import { useRouter } from 'vue-router';

import LanguageSwitcher from '@/components/LanguageSwitcher.vue';
import MachineStatusChip from '@/components/MachineStatusChip.vue';
import StepRail from '@/components/StepRail.vue';
import { useWorkflowStore } from '@/stores/workflow';

const { t } = useI18n();
const router = useRouter();
const workflow = useWorkflowStore();
const { canAdvance, canGoBack } = storeToRefs(workflow);

async function go(step: string | null): Promise<void> {
  if (step) await router.push({ name: 'step', params: { step } });
}
</script>

<template>
  <q-layout view="hHh lpR fFf">
    <q-header elevated class="bg-primary text-white">
      <q-toolbar>
        <q-toolbar-title class="text-weight-bold">{{ t('app.title') }}</q-toolbar-title>
        <MachineStatusChip class="q-mr-md" />
        <LanguageSwitcher />
      </q-toolbar>
      <StepRail class="bg-white" />
    </q-header>

    <q-page-container>
      <router-view />
    </q-page-container>

    <q-footer bordered class="bg-white text-dark">
      <q-toolbar class="q-gutter-sm">
        <q-btn
          flat
          no-caps
          size="lg"
          icon="arrow_back"
          :label="t('workflow.previous')"
          :disable="!canGoBack"
          @click="go(workflow.previous())"
        />
        <q-space />
        <q-btn
          unelevated
          no-caps
          size="lg"
          color="primary"
          icon-right="arrow_forward"
          :label="t('workflow.next')"
          :disable="!canAdvance"
          @click="go(workflow.next())"
        />
      </q-toolbar>
    </q-footer>
  </q-layout>
</template>
