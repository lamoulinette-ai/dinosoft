import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError, api, toErrorInfo } from '@/api/client';

function respond(status: number, body: unknown) {
  vi.stubGlobal(
    'fetch',
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

async function failure(call: () => Promise<unknown>) {
  try {
    await call();
  } catch (error) {
    return toErrorInfo(error);
  }
  throw new Error('l’appel aurait dû échouer');
}

afterEach(() => vi.unstubAllGlobals());

describe('client du serveur', () => {
  it('transmet le code et les paramètres d’une erreur métier', async () => {
    respond(422, { code: 'stock.below_minimum', params: { axis: 'z', min_mm: 1 } });
    expect(await failure(() => api.getRecipe('r1'))).toEqual({
      code: 'stock.below_minimum',
      params: { axis: 'z', min_mm: 1 },
    });
  });

  it('ramène les autres échecs à un code générique', async () => {
    respond(500, { detail: 'boom' });
    expect((await failure(() => api.listMaterials())).code).toBe('server.failed');
    respond(422, { detail: [{ loc: ['body'] }] });
    expect((await failure(() => api.listMaterials())).code).toBe('server.failed');
    respond(502, null);
    expect((await failure(() => api.listMaterials())).code).toBe('server.unreachable');
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.reject(new TypeError('hors ligne'))),
    );
    expect((await failure(() => api.listMaterials())).code).toBe('server.unreachable');
    expect(toErrorInfo(new Error('autre'))).toEqual({ code: 'server.failed', params: {} });
    expect(new ApiError('part.empty').params).toEqual({});
  });

  it('envoie le brut en JSON sur la bonne route', async () => {
    respond(200, { id: 'r1' });
    await api.updateStock(
      'r 1',
      { kind: 'block', x: 1, y: 2, z: 3, material_id: 'wood.oak' },
      { x: 'center', y: 'center', z: 'top' },
    );
    const [url, init] = vi.mocked(fetch).mock.calls[0] as [string, RequestInit];
    expect(url).toBe('/api/recipes/r%201/stock');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(String(init.body))).toEqual({
      stock: { kind: 'block', x: 1, y: 2, z: 3, material_id: 'wood.oak' },
      work_zero: { x: 'center', y: 'center', z: 'top' },
    });
  });
});
