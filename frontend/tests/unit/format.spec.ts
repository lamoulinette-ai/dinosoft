import { describe, expect, it } from 'vitest';

import { formatExcessMm, parseDecimal, roundExcessUp } from '@/utils/format';

describe('formats', () => {
  it('arrondit un excès au dixième de millimètre supérieur, jamais à 0', () => {
    expect(roundExcessUp(0.04)).toBe(0.1);
    expect(roundExcessUp(0.0001)).toBe(0.1);
    expect(roundExcessUp(0.3)).toBe(0.3);
    expect(roundExcessUp(0.11)).toBe(0.2);
    expect(roundExcessUp(35)).toBe(35);
    expect(formatExcessMm(0.04, 'fr-FR')).toBe('0,1');
    expect(formatExcessMm(2.25, 'en-US')).toBe('2.3');
  });

  it('lit un nombre saisi et refuse les valeurs non finies', () => {
    expect(parseDecimal('12,5')).toBe(12.5);
    expect(parseDecimal('')).toBeNull();
    expect(parseDecimal('1e999')).toBeNull();
    expect(parseDecimal(Number.NaN)).toBeNull();
    expect(parseDecimal(Number.NEGATIVE_INFINITY)).toBeNull();
  });
});
