<script setup lang="ts">
import { useI18n } from 'vue-i18n';

const { t } = useI18n();
</script>

<template>
  <div class="fullscreen bg-primary text-white text-center q-pa-md flex flex-center">
    <div>
      <h1 class="text-h4">{{ t('notFound.title') }}</h1>
      <q-btn
        class="q-mt-xl"
        color="white"
        text-color="primary"
        unelevated
        no-caps
        size="lg"
        to="/"
        :label="t('notFound.back')"
      />
    </div>
  </div>
</template>
