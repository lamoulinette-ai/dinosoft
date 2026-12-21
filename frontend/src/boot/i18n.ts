import { defineBoot } from '#q-app';
import { Lang } from 'quasar';
import langEnUS from 'quasar/lang/en-US';
import langFr from 'quasar/lang/fr';
import { createI18n } from 'vue-i18n';

import messages, { DEFAULT_LOCALE, FALLBACK_LOCALE } from '@/i18n';

export type MessageLanguages = keyof typeof messages;
// Le français est le schéma de référence : l'anglais doit avoir exactement les mêmes clés.
export type MessageSchema = (typeof messages)['fr-FR'];

/* eslint-disable @typescript-eslint/no-empty-object-type */
declare module 'vue-i18n' {
  export interface DefineLocaleMessage extends MessageSchema {}
  export interface DefineDateTimeFormat {}
  export interface DefineNumberFormat {}
}
/* eslint-enable @typescript-eslint/no-empty-object-type */

const STORAGE_KEY = 'dinosoft.locale';
const quasarLangs = { 'fr-FR': langFr, 'en-US': langEnUS } as const;

function savedLocale(): MessageLanguages {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    if (value && value in messages) return value as MessageLanguages;
  } catch {
    // Stockage indisponible : on garde la langue par défaut.
  }
  return DEFAULT_LOCALE;
}

export const i18n = createI18n<{ message: MessageSchema }, MessageLanguages, false>({
  locale: savedLocale(),
  fallbackLocale: FALLBACK_LOCALE,
  legacy: false,
  messages,
});

/** Change la langue de l'interface et des composants Quasar, et la mémorise. */
export function setLocale(locale: MessageLanguages): void {
  i18n.global.locale.value = locale;
  // Les packs Quasar ne respectent pas exactOptionalPropertyTypes : conversion explicite.
  Lang.set(quasarLangs[locale] as unknown as Parameters<typeof Lang.set>[0]);
  document.documentElement.lang = locale.slice(0, 2);
  try {
    window.localStorage.setItem(STORAGE_KEY, locale);
  } catch {
    // Préférence non mémorisée : sans conséquence.
  }
}

export default defineBoot(({ app }) => {
  app.use(i18n);
  setLocale(i18n.global.locale.value);
});
