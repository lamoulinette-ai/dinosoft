import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

import { describe, expect, it } from 'vitest';

import { FAILED, UNREACHABLE } from '@/api/client';

import enUS from '@/i18n/en-US.json';
import frFR from '@/i18n/fr-FR.json';

type Messages = { [key: string]: string | Messages };

const ERRORS_PY = resolve(import.meta.dirname, '../../../backend/src/dinosoft/errors.py');
const INTERFACE_ERROR_CODES = [UNREACHABLE, FAILED];

/** Codes d'erreur déclarés par le serveur (`NOM = "domaine.code"` dans `errors.py`). */
function serverErrorCodes(): string[] {
  const source = readFileSync(ERRORS_PY, 'utf-8');
  return [...source.matchAll(/^\s+[A-Z_]+\s*=\s*"([a-z_]+\.[a-z_]+)"/gm)].map(
    (match) => match[1] ?? '',
  );
}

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
    const errorCodes = [...serverErrorCodes(), ...INTERFACE_ERROR_CODES];
    expect(serverErrorCodes()).toContain('stock.exceeds_travel');
    const fr = keys(frFR);
    const en = keys(enUS);
    for (const s of statuses) expect(fr).toContain(`machine.status.${s}`);
    for (const c of errorCodes) {
      expect(fr).toContain(`errors.${c}`);
      expect(en).toContain(`errors.${c}`);
    }
  });
});
