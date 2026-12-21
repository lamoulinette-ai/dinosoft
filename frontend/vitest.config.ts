import { fileURLToPath } from 'node:url';
import vue from '@vitejs/plugin-vue';
import templateCompilerOptions from '@tresjs/core/template-compiler-options';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [vue({ ...templateCompilerOptions })],
  resolve: {
    alias: [
      { find: '@', replacement: fileURLToPath(new URL('./src', import.meta.url)) },
      { find: /^quasar$/, replacement: 'quasar/dist/quasar.client.js' },
      { find: /^#q-app$/, replacement: '@quasar/app-vite' },
    ],
  },
  test: {
    environment: 'happy-dom',
    include: ['tests/unit/**/*.spec.ts'],
  },
});
