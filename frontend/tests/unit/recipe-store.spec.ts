import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { STOCK_SAVE_DELAY_MS, useRecipeStore } from '@/stores/recipe';

import { baseRoutes, fakeServer, partView, type FakeResponse } from './support/setup';

type Server = ReturnType<typeof fakeServer>;

beforeEach(() => {
  setActivePinia(createPinia());
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

async function started(routes: Record<string, FakeResponse> = {}) {
  const server = fakeServer({ ...baseRoutes(), ...routes });
  const recipe = useRecipeStore();
  await recipe.start('Recette');
  return { server, recipe };
}

function fill(recipe: ReturnType<typeof useRecipeStore>, z = 18): void {
  recipe.setDimension('x', 300);
  recipe.setDimension('y', 200);
  recipe.setDimension('z', z);
}

function stockPuts(server: Server): unknown[] {
  return server.calls
    .filter((c) => c.key === 'PUT /api/recipes/r1/stock')
    .map((c) => (JSON.parse(String(c.init?.body)) as { stock: unknown }).stock);
}

/** Fait attendre chaque `PUT …/stock` jusqu'à l'appel de la fonction rendue. */
function holdStockPuts(server: Server): (() => void)[] {
  const releases: (() => void)[] = [];
  const original = server.fetchMock.getMockImplementation();
  server.fetchMock.mockImplementation((input: string, init?: RequestInit) => {
    if (input === '/api/recipes/r1/stock' && init?.method === 'PUT') {
      server.calls.push({ key: 'PUT /api/recipes/r1/stock', init });
      return new Promise<Response>((resolve) =>
        releases.push(() => resolve(new Response('{}', { status: 200 }))),
      );
    }
    return original ? original(input, init) : Promise.reject(new TypeError(input));
  });
  return releases;
}

describe('enregistrement automatique du brut', () => {
  it('enregistre après le délai de saisie, et une nouvelle saisie relance le délai', async () => {
    const { server, recipe } = await started({ 'PUT /api/recipes/r1/stock': { body: {} } });
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS - 1);
    expect(stockPuts(server)).toHaveLength(0);
    recipe.setDimension('z', 19);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS - 1);
    expect(stockPuts(server)).toHaveLength(0);
    await vi.advanceTimersByTimeAsync(1);
    expect(stockPuts(server)).toEqual([
      { kind: 'block', x: 300, y: 200, z: 19, material_id: 'wood.pine' },
    ]);
    expect(recipe.stockSaved).toBe(true);
  });

  it('n’envoie qu’une requête à la fois et enregistre la dernière valeur', async () => {
    const { server, recipe } = await started();
    const releases = holdStockPuts(server);
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(stockPuts(server)).toHaveLength(1);
    recipe.setDimension('z', 20);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(stockPuts(server)).toHaveLength(1);
    releases[0]?.();
    await vi.advanceTimersByTimeAsync(0);
    expect(stockPuts(server)).toHaveLength(2);
    expect(stockPuts(server)[1]).toMatchObject({ z: 20 });
    expect(recipe.stockSaved).toBe(false);
    releases[1]?.();
    await vi.advanceTimersByTimeAsync(0);
    expect(recipe.stockSaved).toBe(true);
  });

  it('« Valider et continuer » envoie la dernière saisie sans attendre le délai', async () => {
    const { server, recipe } = await started({ 'PUT /api/recipes/r1/stock': { body: {} } });
    fill(recipe);
    expect(await recipe.validateStock()).toBe(true);
    expect(stockPuts(server)).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS * 2);
    expect(stockPuts(server)).toHaveLength(1);
  });

  it('place les erreurs du serveur sur le champ concerné et refuse la validation', async () => {
    const { recipe } = await started({
      'PUT /api/recipes/r1/stock': {
        status: 422,
        body: { code: 'stock.below_minimum', params: { axis: 'z', min_mm: 3 } },
      },
    });
    fill(recipe, 1);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(recipe.stockError?.code).toBe('stock.below_minimum');
    expect(recipe.invalidAxis).toBe('z');
    expect(recipe.canValidate).toBe(false);
    expect(await recipe.validateStock()).toBe(false);
  });

  it('une erreur réseau ne bloque pas l’étape et s’efface à la modification suivante', async () => {
    const { recipe } = await started();
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(recipe.generalError?.code).toBe('server.unreachable');
    expect(recipe.canValidate).toBe(true);
    recipe.setMaterial('wood.oak');
    expect(recipe.generalError).toBeNull();
  });

  it('affiche le message générique pour une validation refusée sans code', async () => {
    const { recipe } = await started({
      'PUT /api/recipes/r1/stock': { status: 422, body: { detail: [{ msg: 'nan' }] } },
    });
    fill(recipe);
    expect(await recipe.validateStock()).toBe(false);
    expect(recipe.generalError?.code).toBe('server.failed');
  });

  it('ignore les valeurs non finies : rien n’est envoyé', async () => {
    const { server, recipe } = await started({ 'PUT /api/recipes/r1/stock': { body: {} } });
    fill(recipe);
    recipe.setDimension('x', Number.NaN);
    recipe.setDimension('y', Number.POSITIVE_INFINITY);
    expect(recipe.dimensions.x).toBeNull();
    expect(recipe.dimensions.y).toBeNull();
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(stockPuts(server)).toHaveLength(0);
    recipe.part = partView();
    const placement = {
      offset_x_mm: Number.POSITIVE_INFINITY,
      offset_y_mm: 0,
      rotation_deg: 0 as const,
      margin_mm: Number.NaN,
    };
    expect(await recipe.updatePlacement(placement)).toBe(false);
    expect(server.calls.some((c) => c.key.endsWith('/part/placement'))).toBe(false);
  });
});

describe('fichier refusé avant l’envoi', () => {
  it.each([
    ['photo.PNG', '.png'],
    ['photo', ''],
    ['.cache', ''],
    ['dossier.v2/plan', ''],
  ])('%s → extension « %s », comme le serveur', async (name, extension) => {
    const { recipe } = await started();
    recipe.rejectFile(name);
    expect(recipe.partError).toEqual({ code: 'part.unsupported_format', params: { extension } });
  });
});
