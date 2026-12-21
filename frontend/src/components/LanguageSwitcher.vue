<script setup lang="ts">
import { computed } from 'vue';
import { useI18n } from 'vue-i18n';

import { setLocale, type MessageLanguages } from '@/boot/i18n';

const { t, locale } = useI18n();

const options = computed(() => [
  { label: t('language.fr'), value: 'fr-FR' },
  { label: t('language.en'), value: 'en-US' },
]);

const current = computed({
  get: () => locale.value as MessageLanguages,
  set: (value: MessageLanguages) => setLocale(value),
});
</script>

<template>
  <q-btn-toggle
    v-model="current"
    :options="options"
    :aria-label="t('language.label')"
    toggle-color="white"
    toggle-text-color="primary"
    text-color="white"
    unelevated
    dense
    class="lang-switcher"
  />
</template>

<style scoped>
.lang-switcher :deep(.q-btn) {
  min-width: 48px;
  min-height: 48px;
}
</style>
