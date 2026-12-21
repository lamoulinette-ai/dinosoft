import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { useMachineStore } from '@/stores/machine';

import { EXAMPLE_PROFILE, fakeServer, profileList } from './support/setup';

beforeEach(() => setActivePinia(createPinia()));
afterEach(() => vi.unstubAllGlobals());

describe('profils de machine', () => {
  it('charge le profil actif et signale le profil d’exemple', async () => {
    fakeServer({ 'GET /api/machine/profiles': { body: profileList(true) } });
    const machine = useMachineStore();
    expect(await machine.loadProfiles()).toBe(true);
    expect(machine.activeProfile?.travel).toEqual(EXAMPLE_PROFILE.travel);
    expect(machine.isExample).toBe(true);
  });

  it('change de profil actif', async () => {
    const real = { ...EXAMPLE_PROFILE, id: 'shapeoko', name: 'Shapeoko' };
    const server = fakeServer({
      'PUT /api/machine/profiles/active': {
        body: {
          active_id: 'shapeoko',
          active_is_example: false,
          profiles: [EXAMPLE_PROFILE, real],
        },
      },
    });
    const machine = useMachineStore();
    expect(await machine.activate('shapeoko')).toBe(true);
    expect(JSON.parse(String(server.calls[0]?.init?.body))).toEqual({ profile_id: 'shapeoko' });
    expect(machine.activeProfile?.name).toBe('Shapeoko');
    expect(machine.isExample).toBe(false);
  });

  it('garde l’erreur si le serveur refuse', async () => {
    fakeServer({
      'PUT /api/machine/profiles/active': {
        status: 422,
        body: { code: 'profile.not_found', params: { profile_id: 'x' } },
      },
    });
    const machine = useMachineStore();
    expect(await machine.activate('x')).toBe(false);
    expect(machine.profileError?.code).toBe('profile.not_found');
  });
});
