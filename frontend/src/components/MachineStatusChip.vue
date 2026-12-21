<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { useMachineStore } from '@/stores/machine';

const { t } = useI18n();
const { status, look } = storeToRefs(useMachineStore());
</script>

<template>
  <q-chip
    :color="look.color"
    text-color="white"
    :icon="look.icon"
    role="status"
    :aria-label="`${t('machine.label')} : ${t(`machine.status.${status}`)}`"
  >
    {{ t(`machine.status.${status}`) }}
  </q-chip>
</template>
