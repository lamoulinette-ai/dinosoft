<script setup lang="ts">
defineProps<{ label: string; text: string }>();
</script>

<template>
  <q-btn flat round class="help-button" icon="info_outline" :aria-label="label">
    <q-menu anchor="bottom left" self="top left" class="help-button__menu">
      <p class="q-pa-md q-ma-none">{{ text }}</p>
    </q-menu>
  </q-btn>
</template>

<style scoped>
.help-button {
  width: 48px;
  height: 48px;
  margin: -12px 0 -12px -4px;
  color: var(--ds-accent-icon);
}
.help-button__menu p {
  max-width: 320px;
  font-size: var(--ds-font-body);
}
</style>
