<script setup lang="ts">
withDefaults(defineProps<{ size?: number }>(), { size: 32 });
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 32 32" aria-hidden="true" class="app-logo">
    <rect width="32" height="32" rx="8" class="app-logo__tile" />
    <path
      d="M9.5 10L11 6L12.5 10Z M13 10L14.75 5L16.5 10Z M19.53 11.21L23.49 9.51L21.79 13.47Z"
      class="app-logo__plates"
      stroke-width="0.8"
      stroke-linejoin="round"
    />
    <path d="M9 10h6a8 8 0 010 16H9z" class="app-logo__letter" />
    <circle cx="14.5" cy="18" r="3" class="app-logo__tile" />
  </svg>
</template>

<style scoped>
.app-logo__tile {
  fill: var(--q-primary);
}
.app-logo__plates {
  fill: var(--ds-logo-plate);
  stroke: var(--ds-logo-plate);
}
.app-logo__letter {
  fill: var(--ds-logo-letter);
}
</style>
