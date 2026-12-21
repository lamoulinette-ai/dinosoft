/** Formate une valeur en millimètres selon la langue (au plus une décimale). */
export function formatMm(value: number, locale: string): string {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value);
}
