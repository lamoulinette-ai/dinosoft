import { describe, expect, it } from 'vitest';

import enUS from '@/i18n/en-US.json';
import frFR from '@/i18n/fr-FR.json';

type Messages = { [key: string]: string | Messages };

function keys(messages: Messages, prefix = ''): string[] {
  return Object.entries(messages).flatMap(([key, value]) =>
    typeof value === 'string' ? [`${prefix}${key}`] : keys(value, `${prefix}${key}.`),
  );
}

function values(messages: Messages): string[] {
  return Object.values(messages).flatMap((v) => (typeof v === 'string' ? [v] : values(v)));
}

describe('traductions', () => {
  it('le français et l’anglais ont exactement les mêmes clés', () => {
    expect(keys(enUS).sort()).toEqual(keys(frFR).sort());
  });

  it('aucun texte vide', () => {
    for (const text of [...values(frFR), ...values(enUS)]) expect(text.trim()).not.toBe('');
  });

  it('chaque état machine et chaque code d’erreur du serveur est traduit', () => {
    const statuses = [
      'idle',
      'run',
      'hold',
      'jog',
      'home',
      'alarm',
      'door',
      'check',
      'sleep',
      'disconnected',
    ];
    const errorCodes = [
      'machine.disconnected',
      'machine.alarm',
      'machine.timeout',
      'machine.rejected',
      'profile.invalid',
      'profile.not_found',
      'recipe.not_found',
      'recipe.unreadable',
      'stock.exceeds_travel',
      'stock.below_minimum',
      'part.unsupported_format',
      'part.unreadable',
      'part.empty',
      'part.exceeds_stock',
      'part.too_large',
      'material.unknown',
      'cam.stock_too_small',
      'cam.depth_invalid',
    ];
    const all = keys(frFR);
    for (const s of statuses) expect(all).toContain(`machine.status.${s}`);
    for (const c of errorCodes) expect(all).toContain(`errors.${c}`);
  });
});
