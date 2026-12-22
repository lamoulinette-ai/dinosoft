/** Formate une valeur en millimètres selon la langue (au plus une décimale). */
export function formatMm(value: number, locale: string): string {
  return new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value);
}

/** Arrondit un excès au dixième de millimètre supérieur : un excès positif ne s'affiche jamais à 0. */
export function roundExcessUp(value: number): number {
  const tenths = Math.ceil(Math.round(value * 1e6) / 1e5);
  return (value > 0 ? Math.max(tenths, 1) : tenths) / 10;
}

/** Formate un excès en millimètres, arrondi au dixième supérieur, selon la langue. */
export function formatExcessMm(value: number, locale: string): string {
  return formatMm(roundExcessUp(value), locale);
}

/** Lit un nombre saisi (virgule ou point décimal) ; `null` si vide ou non fini. */
export function parseDecimal(value: string | number | null): number | null {
  if (value === null || value === '') return null;
  const number = typeof value === 'number' ? value : Number(String(value).replace(',', '.'));
  return Number.isFinite(number) ? number : null;
}
