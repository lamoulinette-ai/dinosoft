import type { VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { h } from 'vue';

import enUS from '@/i18n/en-US.json';
import frFR from '@/i18n/fr-FR.json';
import MainLayout from '@/layouts/MainLayout.vue';
import StepPage from '@/pages/StepPage.vue';
import { useWorkflowStore } from '@/stores/workflow';

import {
  baseRoutes,
  fakeServer,
  mountWith,
  partView,
  settle,
  type FakeResponse,
} from './support/setup';

vi.mock('@/components/StockCanvas.vue', () => ({
  __esModule: true,
  default: { name: 'StockCanvas', render: () => h('div', { class: 'stock-canvas-stub' }) },
}));

type Messages = { [key: string]: string | Messages };

function values(messages: Messages): string[] {
  return Object.values(messages).flatMap((v) => (typeof v === 'string' ? [v] : values(v)));
}

let wrapper: VueWrapper | null = null;

async function open(
  routes: Record<string, FakeResponse> = {},
  locale: 'fr-FR' | 'en-US' = 'fr-FR',
  isExample = true,
) {
  const server = fakeServer({ ...baseRoutes(isExample), ...routes });
  const mounted = await mountWith(MainLayout, locale, {}, StepPage);
  wrapper = mounted.wrapper;
  await settle();
  return { ...mounted, server };
}

function nextButton(w: VueWrapper) {
  return w.get('.app-footer__next');
}

function reason(w: VueWrapper): string {
  return w.get('.app-footer__reason').text();
}

async function typeDimensions(w: VueWrapper, x: string, y: string, z: string) {
  for (const [axis, value] of [
    ['x', x],
    ['y', y],
    ['z', z],
  ] as const) {
    await w.get(`#stock-${axis}`).setValue(value);
  }
  await settle();
}

async function chooseFile(w: VueWrapper, name: string) {
  const input = w.get('input[type="file"]');
  const file = new File(['<svg/>'], name, { type: 'image/svg+xml' });
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true });
  await input.trigger('change');
}

beforeEach(() => {
  window.localStorage.clear();
});

afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  vi.unstubAllGlobals();
});

describe('étape Brut', () => {
  it('présente matière, dimensions et point zéro, matière traduite et Expert replié', async () => {
    const { server } = await open();
    const w = wrapper as VueWrapper;
    expect(w.get('label[for="stock-material"]').text()).toBe('Matière');
    expect(w.get('.q-select').text()).toContain('Pin');
    expect(w.findAll('.stock-form__grid input')).toHaveLength(3);
    const zeros = w.get('.stock-form__zero').findAll('button');
    expect(zeros.map((b) => b.attributes('aria-pressed'))).toEqual(['true', 'false']);
    await zeros[1]?.trigger('click');
    expect(w.get('.stock-form__zero').findAll('button')[1]?.attributes('aria-pressed')).toBe(
      'true',
    );
    expect(w.get('.stock-viewport__camera--on').attributes('aria-pressed')).toBe('true');
    expect(w.get('.stock-viewport__camera--on').text()).toBe('3/4');
    expect(w.text()).toContain('Coin avant gauche');
    expect(w.text()).toContain('Importer un dessin (SVG ou DXF)');
    expect(w.get('.step-page__expert [aria-expanded]').attributes('aria-expanded')).toBe('false');
    const creation = server.calls.find((c) => c.key === 'POST /api/recipes');
    expect(JSON.parse(String(creation?.init?.body))).toMatchObject({
      machine_profile_id: 'example',
    });
  });

  it('garde « Valider et continuer » inactif tant qu’une dimension manque, raison affichée', async () => {
    await open();
    const w = wrapper as VueWrapper;
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    expect(reason(w)).toBe('Renseignez les dimensions du brut.');
    await typeDimensions(w, '300', '200', '');
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    await w.get('#stock-z').setValue('18');
    await settle();
    expect(nextButton(w).attributes('disabled')).toBeUndefined();
    expect(reason(w)).toBe('');
    expect(w.text()).not.toContain('Tout est prêt');
  });

  it('traduit stock.exceeds_travel avec l’axe et l’excès, et signale le champ', async () => {
    const { server } = await open({
      'PUT /api/recipes/r1/stock': {
        status: 422,
        body: { code: 'stock.exceeds_travel', params: { axis: 'y', excess_mm: 35 } },
      },
    });
    const w = wrapper as VueWrapper;
    await typeDimensions(w, '300', '435', '18');
    await nextButton(w).trigger('click');
    await settle();
    const sent = server.calls.find((c) => c.key === 'PUT /api/recipes/r1/stock');
    expect(JSON.parse(String(sent?.init?.body))).toEqual({
      stock: { kind: 'block', x: 300, y: 435, z: 18, material_id: 'wood.pine' },
      work_zero: { x: 'left', y: 'front', z: 'top' },
    });
    expect(w.get('#stock-error').attributes('role')).toBe('alert');
    expect(w.get('#stock-error').text()).toContain(
      'Le brut dépasse la course Y de la machine de 35 mm.',
    );
    expect(w.get('#stock-y').attributes('aria-invalid')).toBe('true');
    expect(w.get('#stock-x').attributes('aria-invalid')).not.toBe('true');
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    expect(reason(w)).toBe('Corrigez les valeurs signalées pour continuer.');
    expect(w.get('.stock-viewport__summary').text()).toContain('dépasse la course Y de 35 mm');
    expect(useWorkflowStore().isValidated('stock')).toBe(false);
  });

  it('valide le brut puis déverrouille l’étape suivante', async () => {
    const { router } = await open({ 'PUT /api/recipes/r1/stock': { body: {} } });
    const w = wrapper as VueWrapper;
    const rail = () => w.findAll('.step-rail__step');
    expect(rail()[1]?.attributes('aria-disabled')).toBe('true');
    await typeDimensions(w, '300', '200', '18');
    await nextButton(w).trigger('click');
    await settle();
    expect(useWorkflowStore().isValidated('stock')).toBe(true);
    expect(router.currentRoute.value.params.step).toBe('preparation');
    expect(rail()[1]?.attributes('aria-disabled')).toBeUndefined();
  });

  it('affiche la lecture en cours puis le nom et les dimensions de la pièce importée', async () => {
    let release: (value: FakeResponse) => void = () => undefined;
    const pending = new Promise<FakeResponse>((resolve) => (release = resolve));
    const server = fakeServer(baseRoutes());
    const original = server.fetchMock.getMockImplementation();
    server.fetchMock.mockImplementation(async (input: string, init?: RequestInit) => {
      if (input === '/api/recipes/r1/part' && init?.method === 'POST') {
        const { body } = await pending;
        return new Response(JSON.stringify(body), { status: 200 });
      }
      return original ? original(input, init) : Promise.reject(new TypeError(input));
    });
    const mounted = await mountWith(MainLayout, 'fr-FR', {}, StepPage);
    wrapper = mounted.wrapper;
    await settle();
    const w = wrapper;
    await typeDimensions(w, '300', '200', '18');
    await chooseFile(w, 'support-etagere.svg');
    await settle();
    expect(w.get('.part-import__card').text()).toContain('support-etagere.svg');
    expect(w.get('.part-import__card').text()).toContain('Lecture du dessin…');
    expect(w.text()).toContain('Calcul du contour…');
    expect(reason(w)).toBe('Lecture du dessin en cours…');
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    const call = server.fetchMock.mock.calls.find(([input]) => input === '/api/recipes/r1/part');
    const body = call?.[1]?.body;
    expect(body).toBeInstanceOf(FormData);
    expect((body as FormData).get('file')).toBeInstanceOf(File);
    release({ body: partView() });
    await settle();
    const card = w.get('.part-import__card').text();
    expect(card).toContain('support-etagere.svg');
    expect(card).toContain('180 × 120 mm · centrée sur le brut');
    expect(w.get('.stock-viewport__summary').text()).toContain('pièce 180 × 120 mm centrée');
    expect(nextButton(w).attributes('disabled')).toBeUndefined();
  });

  it.each([
    [
      { code: 'part.unsupported_format', params: { extension: '.png' } },
      'Format non pris en charge (.png) : utilisez un fichier SVG ou DXF.',
    ],
    [{ code: 'part.unreadable', params: {} }, 'Le fichier de la pièce est illisible ou endommagé.'],
    [{ code: 'part.empty', params: {} }, 'Le fichier ne contient aucun contour utilisable.'],
    [{ code: 'part.too_large', params: { max_mb: 20 } }, 'Fichier trop lourd : 20 Mo au maximum.'],
  ])('traduit l’erreur %o', async (error, message) => {
    await open({ 'POST /api/recipes/r1/part': { status: 422, body: error } });
    const w = wrapper as VueWrapper;
    await chooseFile(w, 'dessin.svg');
    await settle();
    const alert = w.get('.part-import [role="alert"]');
    expect(alert.text()).toContain(message);
    expect(reason(w)).toBe('Renseignez les dimensions du brut.');
    await alert.get('button').trigger('click');
    expect(w.find('.part-import [role="alert"]').exists()).toBe(false);
  });

  it('importe un fichier déposé sur la vue 3D et refuse les autres formats', async () => {
    const { server } = await open({ 'POST /api/recipes/r1/part': { body: partView() } });
    const w = wrapper as VueWrapper;
    const stage = w.get('.stock-viewport__stage');
    expect(w.find('.stock-viewport__drop-frame').exists()).toBe(true);
    const drop = async (name: string) => {
      const file = new File(['<svg/>'], name);
      await stage.trigger('drop', { dataTransfer: { files: [file], types: ['Files'] } });
      await settle();
    };
    await drop('photo.jpg');
    expect(w.get('.part-import [role="alert"]').text()).toContain('(.jpg)');
    expect(server.calls.some((c) => c.key === 'POST /api/recipes/r1/part')).toBe(false);
    await drop('Support.SVG');
    expect(server.calls.some((c) => c.key === 'POST /api/recipes/r1/part')).toBe(true);
    expect(w.get('.part-import__card').text()).toContain('support-etagere.svg');
    expect(w.find('.stock-viewport__drop-frame').exists()).toBe(false);
  });

  it('refuse un fichier ni SVG ni DXF avant l’envoi', async () => {
    const { server } = await open();
    const w = wrapper as VueWrapper;
    await chooseFile(w, 'photo.PNG');
    await settle();
    expect(w.get('.part-import [role="alert"]').text()).toContain(
      'Format non pris en charge (.png) : utilisez un fichier SVG ou DXF.',
    );
    expect(server.calls.some((c) => c.key === 'POST /api/recipes/r1/part')).toBe(false);
  });

  it('affiche un message générique si le serveur est injoignable', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(() => Promise.reject(new TypeError('réseau'))),
    );
    const mounted = await mountWith(MainLayout, 'fr-FR', {}, StepPage);
    wrapper = mounted.wrapper;
    await settle();
    expect(wrapper.text()).toContain('Le serveur Dinosoft ne répond pas');
    expect(reason(wrapper)).toBe('Le serveur doit répondre pour continuer.');
  });

  it('une coupure pendant l’enregistrement ne fige pas l’étape', async () => {
    const routes: Record<string, FakeResponse> = baseRoutes();
    fakeServer(routes);
    const mounted = await mountWith(MainLayout, 'fr-FR', {}, StepPage);
    wrapper = mounted.wrapper;
    await settle();
    const w = wrapper;
    await typeDimensions(w, '300', '200', '18');
    await nextButton(w).trigger('click');
    await settle();
    expect(w.get('.step-page__panel [role="alert"]').text()).toContain(
      'Le serveur Dinosoft ne répond pas',
    );
    expect(w.find('.step-page__retry').exists()).toBe(false);
    routes['PUT /api/recipes/r1/stock'] = { body: {} };
    await w.get('#stock-z').setValue('19');
    await settle();
    expect(w.find('.step-page__panel [role="alert"]').exists()).toBe(false);
    expect(nextButton(w).attributes('disabled')).toBeUndefined();
    await nextButton(w).trigger('click');
    await settle();
    expect(mounted.router.currentRoute.value.params.step).toBe('preparation');
  });

  it('ferme l’alerte générale avec « Fermer »', async () => {
    await open();
    const w = wrapper as VueWrapper;
    await typeDimensions(w, '300', '200', '18');
    await nextButton(w).trigger('click');
    await settle();
    await w.get('.step-page__dismiss').trigger('click');
    expect(w.find('.step-page__panel [role="alert"]').exists()).toBe(false);
    expect(nextButton(w).attributes('disabled')).toBeUndefined();
  });

  it('relance le démarrage avec « Réessayer » après un échec', async () => {
    const routes: Record<string, FakeResponse> = {};
    const server = fakeServer(routes);
    const mounted = await mountWith(MainLayout, 'fr-FR', {}, StepPage);
    wrapper = mounted.wrapper;
    await settle();
    const w = wrapper;
    expect(reason(w)).toBe('Le serveur doit répondre pour continuer.');
    Object.assign(routes, baseRoutes(), { 'PUT /api/recipes/r1/stock': { body: {} } });
    await w.get('.step-page__retry').trigger('click');
    await settle();
    expect(server.calls.filter((c) => c.key === 'POST /api/recipes')).toHaveLength(1);
    expect(w.find('.step-page__panel [role="alert"]').exists()).toBe(false);
    await typeDimensions(w, '300', '200', '18');
    expect(nextButton(w).attributes('disabled')).toBeUndefined();
    await nextButton(w).trigger('click');
    await settle();
    expect(mounted.router.currentRoute.value.params.step).toBe('preparation');
  });

  it('traduit part.exceeds_stock renvoyé à l’enregistrement du brut', async () => {
    await open({
      'POST /api/recipes/r1/part': { body: partView() },
      'PUT /api/recipes/r1/stock': {
        status: 422,
        body: { code: 'part.exceeds_stock', params: { axis: 'x', excess_mm: 34 } },
      },
    });
    const w = wrapper as VueWrapper;
    await chooseFile(w, 'support-etagere.svg');
    await settle();
    await typeDimensions(w, '150', '200', '18');
    await nextButton(w).trigger('click');
    await settle();
    expect(w.get('.part-import [role="alert"]').text()).toContain(
      'La pièce dépasse du brut de 34 mm en X, marge comprise.',
    );
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    expect(useWorkflowStore().isValidated('stock')).toBe(false);
  });

  it('n’affiche jamais un excès à 0 : arrondi au dixième supérieur', async () => {
    await open({
      'PUT /api/recipes/r1/stock': {
        status: 422,
        body: { code: 'stock.exceeds_travel', params: { axis: 'x', excess_mm: 0.04 } },
      },
    });
    const w = wrapper as VueWrapper;
    await typeDimensions(w, '600.04', '200', '18');
    await nextButton(w).trigger('click');
    await settle();
    expect(w.get('#stock-error').text()).toContain('course X de la machine de 0,1 mm');
    expect(w.get('.stock-viewport__summary').text()).toContain('dépasse la course X de 0,1 mm');
  });

  it('ne laisse pas envoyer une dimension infinie ou non numérique', async () => {
    const { server } = await open({ 'PUT /api/recipes/r1/stock': { body: {} } });
    const w = wrapper as VueWrapper;
    await typeDimensions(w, '1e999', '200', '18');
    expect(nextButton(w).attributes('disabled')).toBeDefined();
    expect(reason(w)).toBe('Renseignez les dimensions du brut.');
    await nextButton(w).trigger('click');
    await settle();
    expect(server.calls.some((c) => c.key === 'PUT /api/recipes/r1/stock')).toBe(false);
  });

  it('verrouille les étapes 2 à 5 avec un cadenas', async () => {
    await open();
    const steps = (wrapper as VueWrapper).findAll('.step-rail__step');
    expect(steps).toHaveLength(5);
    expect(steps[0]?.attributes('aria-current')).toBe('step');
    expect(steps[0]?.attributes('aria-disabled')).toBeUndefined();
    for (const step of steps.slice(1)) {
      expect(step.attributes('aria-disabled')).toBe('true');
      expect(step.text()).toContain('lock');
      expect(step.attributes('aria-label')).toContain("Validez d'abord");
    }
    expect((wrapper as VueWrapper).findAll('.step-rail__line')).toHaveLength(4);
  });

  it('montre le badge « Profil d’exemple » seulement pour le profil d’exemple', async () => {
    await open();
    expect((wrapper as VueWrapper).get('.example-badge').text()).toContain("Profil d'exemple");
    wrapper?.unmount();
    await open({}, 'fr-FR', false);
    expect((wrapper as VueWrapper).find('.example-badge').exists()).toBe(false);
  });

  it('en anglais, n’affiche aucun texte français', async () => {
    await open({ 'POST /api/recipes/r1/part': { body: partView() } }, 'en-US');
    const w = wrapper as VueWrapper;
    await typeDimensions(w, '300', '200', '18');
    await chooseFile(w, 'bracket.svg');
    await settle();
    const text = w.text();
    expect(text).toContain('Validate and continue');
    expect(text).toContain('180 × 120 mm · centred on the stock');
    const english = values(enUS as Messages);
    const french = values(frFR as Messages).filter(
      (value) =>
        !value.includes('{') && value.length > 3 && !english.some((en) => en.includes(value)),
    );
    for (const value of french) expect(text).not.toContain(value);
  });

  it('change le thème : automatique, puis clair, puis sombre', async () => {
    await open();
    const button = (wrapper as VueWrapper).get('.theme-switcher');
    expect(button.attributes('aria-label')).toContain('automatique');
    await button.trigger('click');
    expect(button.attributes('aria-label')).toContain('clair');
    expect(document.body.classList.contains('body--light')).toBe(true);
    await button.trigger('click');
    expect(button.attributes('aria-label')).toContain('sombre');
    expect(document.body.classList.contains('body--dark')).toBe(true);
    expect(window.localStorage.getItem('dinosoft.theme')).toBe('dark');
  });
});
