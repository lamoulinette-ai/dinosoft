import { createPinia, setActivePinia } from 'pinia';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { STOCK_SAVE_DELAY_MS, useRecipeStore } from '@/stores/recipe';

import {
  baseRoutes,
  fakeServer,
  partFileRoutes,
  partView,
  recipeSummary,
  renameRoute,
  storedRecipe,
  type FakeResponse,
} from './support/setup';

type Server = ReturnType<typeof fakeServer>;
type Routes = Parameters<typeof fakeServer>[0];

beforeEach(() => {
  setActivePinia(createPinia());
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

async function started(routes: Routes = {}) {
  const server = fakeServer({ ...baseRoutes(), ...routes });
  const recipe = useRecipeStore();
  await recipe.start('Recette');
  return { server, recipe };
}

function count(server: Server, key: string): number {
  return server.calls.filter((c) => c.key === key).length;
}

function draft(id: string, name: string): FakeResponse {
  const stored = storedRecipe();
  stored.id = id;
  stored.recipe.name = name;
  return { body: stored };
}

function fill(recipe: ReturnType<typeof useRecipeStore>): void {
  recipe.setDimension('x', 300);
  recipe.setDimension('y', 200);
  recipe.setDimension('z', 18);
}

describe('reprise de la recette brouillon au démarrage', () => {
  it('reprend la plus récente si elle est vide, sans en créer une', async () => {
    const { server, recipe } = await started({
      'GET /api/recipes': {
        body: [recipeSummary({ id: 'r9' }), recipeSummary({ id: 'r1', has_stock: true })],
      },
      'GET /api/recipes/r9': draft('r9', 'Plateau'),
    });
    expect(recipe.recipeId).toBe('r9');
    expect(recipe.name).toBe('Plateau');
    expect(count(server, 'POST /api/recipes')).toBe(0);
  });

  it.each([
    ['avec brut', { has_stock: true }],
    ['avec pièce', { has_part: true }],
  ])('crée une recette quand la plus récente est %s', async (_, flags) => {
    const { server, recipe } = await started({
      'GET /api/recipes': { body: [recipeSummary({ id: 'r9', ...flags }), recipeSummary()] },
    });
    expect(recipe.recipeId).toBe('r1');
    expect(count(server, 'POST /api/recipes')).toBe(1);
    expect(count(server, 'GET /api/recipes/r9')).toBe(0);
  });

  it('crée une recette quand le brouillon vide est sur un autre profil', async () => {
    const other = storedRecipe();
    other.id = 'r9';
    other.recipe.machine_profile_id = 'shapeoko';
    const { server, recipe } = await started({
      'GET /api/recipes': { body: [recipeSummary({ id: 'r9' })] },
      'GET /api/recipes/r9': { body: other },
    });
    expect(recipe.recipeId).toBe('r1');
    expect(count(server, 'POST /api/recipes')).toBe(1);
  });

  it('crée une recette quand la liste échoue ou que le brouillon est illisible', async () => {
    const failed = await started({ 'GET /api/recipes': { status: 500, body: null } });
    expect(failed.recipe.recipeId).toBe('r1');
    expect(failed.recipe.generalError).toBeNull();

    setActivePinia(createPinia());
    const unreadable = await started({
      'GET /api/recipes': { body: [recipeSummary({ id: 'r9' })] },
      'GET /api/recipes/r9': {
        status: 422,
        body: { code: 'recipe.unreadable', params: { recipe_id: 'r9' } },
      },
    });
    expect(unreadable.recipe.recipeId).toBe('r1');
    expect(count(unreadable.server, 'POST /api/recipes')).toBe(1);
  });
});

describe('renommage de la recette', () => {
  it('garde le nom nettoyé par le serveur', async () => {
    const { server, recipe } = await started({ 'PUT /api/recipes/r1/name': renameRoute() });
    expect(await recipe.rename('Étagère\u200b')).toEqual({ saved: true });
    expect(recipe.name).toBe('Étagère');
    const call = server.calls.find((c) => c.key === 'PUT /api/recipes/r1/name');
    expect(JSON.parse(String(call?.init?.body))).toEqual({ name: 'Étagère\u200b' });
  });

  it('distingue un refus de validation d’une panne, et garde le nom précédent', async () => {
    const { recipe } = await started({ 'PUT /api/recipes/r1/name': renameRoute() });
    const before = recipe.name;
    expect(await recipe.rename('x'.repeat(121))).toMatchObject({ saved: false, rejected: true });
    expect(await recipe.rename('\u0007')).toMatchObject({ saved: false, rejected: true });
    expect(recipe.name).toBe(before);

    setActivePinia(createPinia());
    const down = await started();
    expect(await down.recipe.rename('Plateau')).toEqual({
      saved: false,
      rejected: false,
      error: { code: 'server.unreachable', params: {} },
    });
  });
});

describe('retrait de la pièce', () => {
  it('retire la pièce, et une recette déjà sans pièce compte comme retirée', async () => {
    const part = partFileRoutes();
    const { server, recipe } = await started(part.routes);
    await recipe.importPart(new File(['<svg/>'], 'support.svg'));
    expect(recipe.part?.file_name).toBe('support-etagere.svg');
    expect(await recipe.removePart()).toBe(true);
    expect(recipe.part).toBeNull();
    expect(part.state.attached).toBe(false);
    recipe.part = partView();
    expect(await recipe.removePart()).toBe(true);
    expect(recipe.part).toBeNull();
    expect(recipe.partError).toBeNull();
    expect(count(server, 'DELETE /api/recipes/r1/part')).toBe(2);
  });

  it('ne retire rien pendant un import ou un réglage du placement', async () => {
    const { server, recipe } = await started(partFileRoutes().routes);
    recipe.part = partView();
    recipe.placing = true;
    expect(await recipe.removePart()).toBe(false);
    recipe.placing = false;
    recipe.importing = true;
    expect(await recipe.removePart()).toBe(false);
    expect(count(server, 'DELETE /api/recipes/r1/part')).toBe(0);
  });

  it('signale un fichier illisible, bloque l’étape, puis enregistre le brut après retrait', async () => {
    const part = partFileRoutes();
    const { server, recipe } = await started(part.routes);
    await recipe.importPart(new File(['<svg/>'], 'support.svg'));
    part.state.readable = false;
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(recipe.partBroken).toBe(true);
    expect(recipe.brokenFileName).toBe('support-etagere.svg');
    expect(recipe.part).toBeNull();
    expect(recipe.partError).toBeNull();
    expect(recipe.stockSaved).toBe(false);
    expect(recipe.canValidate).toBe(false);

    expect(await recipe.removePart()).toBe(true);
    expect(recipe.partBroken).toBe(false);
    expect(recipe.brokenFileName).toBeNull();
    expect(recipe.stockSaved).toBe(true);
    expect(recipe.canValidate).toBe(true);
    expect(count(server, 'PUT /api/recipes/r1/stock')).toBe(2);
  });

  it('signale un fichier illisible au rechargement de la pièce après le brut', async () => {
    const part = partFileRoutes();
    const { recipe } = await started({
      ...part.routes,
      'PUT /api/recipes/r1/stock': { body: storedRecipe() },
    });
    await recipe.importPart(new File(['<svg/>'], 'support.svg'));
    part.state.readable = false;
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(recipe.partBroken).toBe(true);
    expect(recipe.brokenFileName).toBe('support-etagere.svg');
  });

  it('un nouvel import remplace un fichier illisible', async () => {
    const part = partFileRoutes();
    const { recipe } = await started(part.routes);
    await recipe.importPart(new File(['<svg/>'], 'support.svg'));
    part.state.readable = false;
    fill(recipe);
    await vi.advanceTimersByTimeAsync(STOCK_SAVE_DELAY_MS);
    expect(recipe.partBroken).toBe(true);
    await recipe.importPart(new File(['<svg/>'], 'support.svg'));
    expect(recipe.partBroken).toBe(false);
    expect(recipe.part?.file_name).toBe('support-etagere.svg');
  });
});
