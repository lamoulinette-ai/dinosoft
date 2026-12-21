import type { VueWrapper } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { h } from 'vue';

import MainLayout from '@/layouts/MainLayout.vue';
import StepPage from '@/pages/StepPage.vue';
import { useWorkflowStore } from '@/stores/workflow';

import { afterSlide, baseRoutes, fakeServer, mountWith, partView, settle } from './support/setup';

vi.mock('@/components/StockCanvas.vue', () => ({
  __esModule: true,
  default: { name: 'StockCanvas', render: () => h('div') },
}));

const CENTRED = { offset_x_mm: 60, offset_y_mm: 40, rotation_deg: 0 as const, margin_mm: null };
const TURNED = { offset_x_mm: 60, offset_y_mm: 40, rotation_deg: 90 as const, margin_mm: null };

let wrapper: VueWrapper | null = null;

afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  vi.unstubAllGlobals();
});

async function chooseFile(w: VueWrapper) {
  const input = w.get('input[type="file"]');
  const file = new File(['<svg/>'], 'support.svg');
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true });
  await input.trigger('change');
  await settle();
}

describe('mode Expert de l’étape Brut', () => {
  it('règle la rotation puis recentre la pièce', async () => {
    const server = fakeServer({
      ...baseRoutes(),
      'POST /api/recipes/r1/part': { body: partView({ effective_placement: CENTRED }) },
      'PUT /api/recipes/r1/part/placement': (init) => {
        const { placement } = JSON.parse(String(init?.body)) as { placement: unknown };
        return {
          body: partView(
            placement
              ? { placement: TURNED, effective_placement: TURNED }
              : { effective_placement: CENTRED },
          ),
        };
      },
    });
    wrapper = (await mountWith(MainLayout, 'fr-FR', {}, StepPage)).wrapper;
    await settle();
    const w = wrapper;
    expect(w.text()).not.toContain('Recentrer la pièce');
    await chooseFile(w);
    await w.get('.step-page__expert .q-item').trigger('click');
    await afterSlide();
    expect(w.get('.step-page__expert').text()).toContain('Nom de la recette');

    const quarter = w.get('.expert-stock__rotation').findAll('button')[1];
    expect(quarter?.text()).toBe('90°');
    await quarter?.trigger('click');
    await settle();
    const put = server.calls.filter((c) => c.key === 'PUT /api/recipes/r1/part/placement');
    expect(JSON.parse(String(put[0]?.init?.body))).toEqual({ placement: TURNED });
    expect(w.get('.part-import__card').text()).toContain('120 × 180 mm · position réglée');

    const recentre = w
      .findAll('.step-page__expert button')
      .find((b) => b.text().includes('Recentrer'));
    await recentre?.trigger('click');
    await settle();
    const last = server.calls.filter((c) => c.key === 'PUT /api/recipes/r1/part/placement').at(-1);
    expect(JSON.parse(String(last?.init?.body))).toEqual({ placement: null });
    expect(w.get('.part-import__card').text()).toContain('180 × 120 mm · centrée sur le brut');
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
