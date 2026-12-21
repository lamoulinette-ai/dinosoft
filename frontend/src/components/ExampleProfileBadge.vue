<script setup lang="ts">
import { storeToRefs } from 'pinia';
import { useI18n } from 'vue-i18n';

import { useMachineStore } from '@/stores/machine';

const { t } = useI18n();
const { isExample } = storeToRefs(useMachineStore());
</script>

<template>
  <div
    v-if="isExample"
    class="example-badge row no-wrap items-center"
    :title="t('machine.exampleProfileHint')"
  >
    <q-icon name="info_outline" size="18px" />
    <span>{{ t('machine.exampleProfile') }}</span>
  </div>
</template>

<style scoped>
.example-badge {
  gap: 6px;
  padding: 6px 12px;
  border-radius: 16px;
  background: var(--ds-example-bg);
  color: var(--ds-example-text);
  font-size: var(--ds-font-small);
  font-weight: 500;
  white-space: nowrap;
}
</style>
