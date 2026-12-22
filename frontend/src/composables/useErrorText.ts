import { useI18n } from 'vue-i18n';

import { FAILED } from '@/api/client';
import type { ErrorInfo } from '@/api/types';
import { formatExcessMm, formatMm } from '@/utils/format';

/**
 * Traduit une erreur du serveur (`errors.<code>`) : axes en majuscules, nombres selon la langue,
 * excès arrondis au dixième de millimètre supérieur.
 */
export function useErrorText(): (info: ErrorInfo | null) => string {
  const i18n = useI18n();
  const { t, locale } = i18n;
  return (info) => {
    if (!info) return '';
    const params = Object.fromEntries(
      Object.entries(info.params).map(([name, value]) => {
        if (name === 'axis' && typeof value === 'string') return [name, value.toUpperCase()];
        if (name === 'excess_mm' && typeof value === 'number')
          return [name, formatExcessMm(value, locale.value)];
        if (typeof value === 'number') return [name, formatMm(value, locale.value)];
        return [name, value];
      }),
    );
    const key = `errors.${info.code}`;
    return i18n.te(key) ? t(key, params) : t(`errors.${FAILED}`);
  };
}
