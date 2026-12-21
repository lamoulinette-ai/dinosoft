<script setup lang="ts">
import { useQuasar } from 'quasar';
import { computed, onMounted, ref } from 'vue';
import { useI18n } from 'vue-i18n';

/** Réglages possibles du thème : suivre le système, ou forcer clair ou sombre. */
type ThemeMode = 'auto' | 'light' | 'dark';

const STORAGE_KEY = 'dinosoft.theme';
const ORDER: ThemeMode[] = ['auto', 'light', 'dark'];
const ICONS: Record<ThemeMode, string> = {
  auto: 'brightness_auto',
  light: 'light_mode',
  dark: 'dark_mode',
};

const { t } = useI18n();
const $q = useQuasar();
const mode = ref<ThemeMode>('auto');

function isThemeMode(value: unknown): value is ThemeMode {
  return typeof value === 'string' && (ORDER as string[]).includes(value);
}

function apply(value: ThemeMode): void {
  mode.value = value;
  $q.dark.set(value === 'auto' ? 'auto' : value === 'dark');
}

function next(): void {
  const value = ORDER[(ORDER.indexOf(mode.value) + 1) % ORDER.length] ?? 'auto';
  apply(value);
  try {
    window.localStorage.setItem(STORAGE_KEY, value);
  } catch {
    // Stockage indisponible : le réglage vaut pour cette session.
  }
}

function savedMode(): ThemeMode {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    return isThemeMode(saved) ? saved : 'auto';
  } catch {
    return 'auto';
  }
}

onMounted(() => apply(savedMode()));

const label = computed(() => t('theme.label', { mode: t(`theme.${mode.value}`) }));
</script>

<template>
  <q-btn
    flat
    round
    class="theme-switcher"
    text-color="white"
    :icon="ICONS[mode]"
    :aria-label="label"
    :title="label"
    @click="next"
  />
</template>

<style scoped>
.theme-switcher {
  min-width: 48px;
  min-height: 48px;
}
</style>
