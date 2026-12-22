import type { VueWrapper } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { h } from 'vue';

import MainLayout from '@/layouts/MainLayout.vue';
import StepPage from '@/pages/StepPage.vue';
import { STOCK_SAVE_DELAY_MS, useRecipeStore } from '@/stores/recipe';
import { useWorkflowStore } from '@/stores/workflow';

import {
  afterSlide,
  baseRoutes,
  fakeServer,
  mountWith,
  partView,
  placementRoute,
  settle,
  type FakeResponse,
} from './support/setup';

vi.mock('@/components/StockCanvas.vue', () => ({
  __esModule: true,
  default: { name: 'StockCanvas', render: () => h('div') },
}));

const STOCK = { x: 300, y: 200 };
const CENTRED = { offset_x_mm: 60, offset_y_mm: 40, rotation_deg: 0 as const, margin_mm: null };
const TURNED = { offset_x_mm: 90, offset_y_mm: 10, rotation_deg: 90 as const, margin_mm: null };

let wrapper: VueWrapper | null = null;

afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  vi.unstubAllGlobals();
});

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function chooseFile(w: VueWrapper) {
  const input = w.get('input[type="file"]');
  const file = new File(['<svg/>'], 'support.svg');
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true });
  await input.trigger('change');
  await settle();
}

async function openExpert(
  routes: Record<string, FakeResponse | ((init?: RequestInit) => FakeResponse)>,
) {
  const server = fakeServer({ ...baseRoutes(), ...routes });
  wrapper = (await mountWith(MainLayout, 'fr-FR', {}, StepPage)).wrapper;
  await settle();
  const w = wrapper;
  await chooseFile(w);
  await w.get('.step-page__expert .q-item').trigger('click');
  await afterSlide();
  return { server, w };
}

function placementCalls(server: ReturnType<typeof fakeServer>) {
  return server.calls
    .filter((c) => c.key === 'PUT /api/recipes/r1/part/placement')
    .map((c) => JSON.parse(String(c.init?.body)) as unknown);
}

describe('mode Expert de l’étape Brut', () => {
  it('tourne la pièce autour de son centre puis la recentre', async () => {
    const { server, w } = await openExpert({
      'POST /api/recipes/r1/part': { body: partView({ effective_placement: CENTRED }) },
      'PUT /api/recipes/r1/part/placement': placementRoute(STOCK, CENTRED),
    });
    expect(w.get('.step-page__expert').text()).toContain('Nom de la recette');

    const quarter = w.get('.expert-stock__rotation').findAll('button')[1];
    expect(quarter?.text()).toBe('90°');
    await quarter?.trigger('click');
    await settle();
    expect(placementCalls(server)).toEqual([{ placement: TURNED }]);
    expect(w.get('.part-import__card').text()).toContain('120 × 180 mm · position réglée');
    expect((w.get('#placement-x').element as HTMLInputElement).value).toBe('90');

    const recentre = w
      .findAll('.step-page__expert button')
      .find((b) => b.text().includes('Recentrer'));
    await recentre?.trigger('click');
    await settle();
    expect(placementCalls(server).at(-1)).toEqual({ placement: null });
    expect(w.get('.part-import__card').text()).toContain('180 × 120 mm · centrée sur le brut');
  });

  it('remet les valeurs acceptées et signale le champ quand le serveur refuse', async () => {
    const { server, w } = await openExpert({
      'POST /api/recipes/r1/part': { body: partView({ effective_placement: CENTRED }) },
      'PUT /api/recipes/r1/part/placement': placementRoute(STOCK, CENTRED),
    });
    await w.get('#placement-x').setValue('250');
    await wait(700);
    await settle();
    expect(placementCalls(server)).toEqual([{ placement: { ...CENTRED, offset_x_mm: 250 } }]);
    const field = w.get('#placement-x');
    expect((field.element as HTMLInputElement).value).toBe('60');
    expect(field.attributes('aria-invalid')).toBe('true');
    expect(w.get('#placement-y').attributes('aria-invalid')).toBeUndefined();
    expect(w.get('#placement-error').text()).toContain(
      'La pièce dépasse du brut de 132 mm en X, marge comprise.',
    );
    expect(w.get('.part-import [role="alert"]').text()).toContain('132 mm en X');
  });

  it('rend le placement réglable dès que le brut est enregistré, sans quitter l’étape', async () => {
    const { server, w } = await openExpert({
      'POST /api/recipes/r1/part': { body: partView() },
      'PUT /api/recipes/r1/stock': { body: {} },
      'GET /api/recipes/r1/part': { body: partView({ effective_placement: CENTRED }) },
    });
    expect(w.text()).toContain('Le placement se règle dès que les dimensions du brut');
    expect(w.find('#placement-x').exists()).toBe(false);
    for (const [axis, value] of [
      ['x', '300'],
      ['y', '200'],
      ['z', '18'],
    ]) {
      await w.get(`#stock-${axis}`).setValue(value);
    }
    await wait(STOCK_SAVE_DELAY_MS + 100);
    await settle();
    expect(server.calls.filter((c) => c.key === 'PUT /api/recipes/r1/stock')).toHaveLength(1);
    expect((w.get('#placement-x').element as HTMLInputElement).value).toBe('60');
    expect(useWorkflowStore().current).toBe('stock');
  });

  it('bloque l’import pendant un réglage du placement, et le placement pendant un import', async () => {
    const { server, w } = await openExpert({
      'POST /api/recipes/r1/part': { body: partView({ effective_placement: CENTRED }) },
    });
    const recipe = useRecipeStore();
    recipe.placing = true;
    await settle();
    expect(w.get('.part-import__replace').attributes('disabled')).toBeDefined();
    const before = server.calls.filter((c) => c.key === 'POST /api/recipes/r1/part').length;
    const file = new File(['<svg/>'], 'autre.svg');
    await w
      .get('.stock-viewport__stage')
      .trigger('drop', { dataTransfer: { files: [file], types: ['Files'] } });
    await settle();
    expect(server.calls.filter((c) => c.key === 'POST /api/recipes/r1/part')).toHaveLength(before);

    recipe.placing = false;
    recipe.importing = true;
    await settle();
    expect(w.get('#placement-x').attributes('disabled')).toBeDefined();
    expect(await recipe.updatePlacement(CENTRED)).toBe(false);
    recipe.importing = false;
  });

  it('modifier le brut après validation reverrouille les étapes suivantes', async () => {
    fakeServer({ ...baseRoutes(), 'PUT /api/recipes/r1/stock': { body: {} } });
    const mounted = await mountWith(MainLayout, 'fr-FR', {}, StepPage);
    wrapper = mounted.wrapper;
    await settle();
    for (const [axis, value] of [
      ['x', '300'],
      ['y', '200'],
      ['z', '18'],
    ]) {
      await wrapper.get(`#stock-${axis}`).setValue(value);
    }
    await wrapper.get('.app-footer__next').trigger('click');
    await settle();
    const workflow = useWorkflowStore();
    expect(workflow.isReachable('preparation')).toBe(true);
    await wrapper.get('.app-footer__previous').trigger('click');
    await settle();
    await wrapper.get('#stock-z').setValue('19');
    expect(workflow.isValidated('stock')).toBe(false);
    expect(workflow.isReachable('preparation')).toBe(false);
  });
});
