// Documentation : https://v2.quasar.dev/quasar-cli-vite/quasar-config-file

import { defineConfig } from '#q-app';
import templateCompilerOptions from '@tresjs/core/template-compiler-options';

export default defineConfig((ctx) => {
  return {
    boot: ['i18n'],

    css: ['app.css'],

    extras: ['roboto-font', 'material-icons'],

    build: {
      typescript: {
        strict: true,
        vueShim: true,
      },

      vueRouterMode: 'hash',

      viteVuePluginOptions: { ...templateCompilerOptions },

      vitePlugins: [
        [
          '@intlify/unplugin-vue-i18n/vite',
          {
            ssr: ctx.mode.ssr || ctx.mode.ssg,
            include: [ctx.appPaths.resolve.app('src/i18n')],
          },
        ],
        [
          'vite-plugin-checker',
          {
            vueTsc: true,
            eslint: {
              lintCommand: 'eslint -c ./eslint.config.js "./src*/**/*.{ts,js,mjs,cjs,vue}"',
              useFlatConfig: true,
            },
          },
          { server: false },
        ],
      ],
    },

    devServer: {
      open: false,
      proxy: { '/api': 'http://localhost:8000' },
    },

    framework: {
      config: {
        brand: {
          primary: '#1f6f5c',
          secondary: '#3d5a80',
          accent: '#e07a5f',
          positive: '#2e7d32',
          negative: '#c62828',
          info: '#1565c0',
          warning: '#ef6c00',
        },
        dark: 'auto',
      },
      lang: 'fr',
      plugins: [],
    },

    animations: [],

    pwa: {
      workboxMode: 'GenerateSW',
    },

    capacitor: {
      hideSplashscreen: true,
    },

    electron: {
      preloadScripts: ['electron-preload'],
      inspectPort: 5858,
      bundler: 'packager',
      packager: {},
      builder: {
        appId: 'org.dinosoft.app',
      },
    },
  };
});
