import type { VueWrapper } from '@vue/test-utils';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { h } from 'vue';

import MainLayout from '@/layouts/MainLayout.vue';
import StepPage from '@/pages/StepPage.vue';
import { STOCK_SAVE_DELAY_MS, useRecipeStore } from '@/stores/recipe';

import {
  afterSlide,
  baseRoutes,
  fakeServer,
  mountWith,
  partFileRoutes,
  renameRoute,
  settle,
} from './support/setup';

vi.mock('@/components/StockCanvas.vue', () => ({
  __esModule: true,
  default: { name: 'StockCanvas', render: () => h('div') },
}));

type Routes = Parameters<typeof fakeServer>[0];

let wrapper: VueWrapper | null = null;

afterEach(() => {
  wrapper?.unmount();
  wrapper = null;
  vi.unstubAllGlobals();
});

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function open(routes: Routes = {}, locale: 'fr-FR' | 'en-US' = 'fr-FR') {
  const server = fakeServer({ ...baseRoutes(), ...routes });
  wrapper = (await mountWith(MainLayout, locale, {}, StepPage)).wrapper;
  await settle();
  return { server, w: wrapper };
}

async function chooseFile(w: VueWrapper, name = 'support.svg') {
  const input = w.get('input[type="file"]');
  const file = new File(['<svg/>'], name);
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true });
  await input.trigger('change');
  await settle();
}

async function typeStock(w: VueWrapper) {
  for (const [axis, value] of [
    ['x', '300'],
    ['y', '200'],
    ['z', '18'],
  ]) {
    await w.get(`#stock-${axis}`).setValue(value);
  }
  await wait(STOCK_SAVE_DELAY_MS + 100);
  await settle();
}

/** Fait entrer puis sortir le focus du champ, comme le clavier ou un clic ailleurs. */
async function leave(field: ReturnType<VueWrapper['get']>) {
  await field.trigger('focusin');
  await field.trigger('focusout');
  await settle();
}

function count(server: ReturnType<typeof fakeServer>, key: string): number {
  return server.calls.filter((c) => c.key === key).length;
}

describe('nom de la recette (mode Expert)', () => {
  async function openName() {
    const opened = await open({ 'PUT /api/recipes/r1/name': renameRoute() });
    await opened.w.get('.step-page__expert .q-item').trigger('click');
    await afterSlide();
    return { ...opened, field: opened.w.get('#recipe-name') };
  }

  it('enregistre à la sortie du champ et sur Entrée, seulement si le nom a changé', async () => {
    const { server, field } = await openName();
    expect(field.attributes('readonly')).toBeUndefined();
    await field.setValue('Étagère ');
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(0);
    await leave(field);
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(1);
    expect(useRecipeStore().name).toBe('Étagère');
    expect((field.element as HTMLInputElement).value).toBe('Étagère');
    await leave(field);
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(1);
    await field.setValue('Plateau');
    await field.trigger('keydown', { key: 'Enter' });
    await settle();
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(2);
    expect(useRecipeStore().name).toBe('Plateau');
  });

  it('signale un nom vide sans appeler le serveur', async () => {
    const { server, w, field } = await openName();
    await field.setValue('   ');
    await leave(field);
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(0);
    expect(w.get('.step-page__expert').text()).toContain('Donnez un nom à la recette.');
    expect(w.find('.step-page__expert [aria-invalid="true"]').exists()).toBe(true);
    await field.setValue('Plateau');
    expect(w.find('.step-page__expert [aria-invalid="true"]').exists()).toBe(false);
  });

  it('remet le nom précédent quand le serveur le refuse', async () => {
    const { server, w, field } = await openName();
    const before = useRecipeStore().name;
    await field.setValue('x'.repeat(121));
    await field.trigger('keydown', { key: 'Enter' });
    await settle();
    expect(count(server, 'PUT /api/recipes/r1/name')).toBe(1);
    expect((field.element as HTMLInputElement).value).toBe(before);
    expect(w.get('.step-page__expert').text()).toContain('Nom refusé : de 1 à 120 caractères.');
    expect(w.find('.step-page__expert [aria-invalid="true"]').exists()).toBe(true);
  });
});

describe('barre de la pièce', () => {
  it('« Retirer » revient à l’import et la vue n’a plus de pièce', async () => {
    const part = partFileRoutes();
    const { server, w } = await open(part.routes);
    expect(w.find('.part-import__remove').exists()).toBe(false);
    await chooseFile(w);
    const remove = w.get('.part-import__remove');
    expect(remove.text()).toContain('Retirer');
    expect(remove.text()).toContain('delete_outline');
    await remove.trigger('click');
    await settle();
    expect(count(server, 'DELETE /api/recipes/r1/part')).toBe(1);
    expect(w.find('.part-import__card').exists()).toBe(false);
    expect(w.find('.part-import__remove').exists()).toBe(false);
    expect(w.get('.part-import').text()).toContain('Importer un dessin (SVG ou DXF)');
    expect(w.get('.stock-viewport__summary').text()).not.toContain('support-etagere');
    expect(useRecipeStore().part).toBeNull();
  });

  it('désactive « Retirer » pendant un import ou un réglage du placement', async () => {
    const { w } = await open(partFileRoutes().routes);
    await chooseFile(w);
    const recipe = useRecipeStore();
    recipe.placing = true;
    await settle();
    expect(w.get('.part-import__remove').attributes('disabled')).toBeDefined();
    recipe.placing = false;
    recipe.importing = true;
    await settle();
    expect(w.get('.part-import__remove').attributes('disabled')).toBeDefined();
    recipe.importing = false;
    await settle();
    expect(w.get('.part-import__remove').attributes('disabled')).toBeUndefined();
  });

  it('indique un fichier illisible, propose Retirer et Remplacer, puis enregistre le brut', async () => {
    const part = partFileRoutes();
    const { server, w } = await open(part.routes);
    await chooseFile(w);
    part.state.readable = false;
    await typeStock(w);
    const card = w.get('.part-import__card');
    expect(card.text()).toContain('support-etagere.svg');
    expect(card.text()).toContain('error_outline');
    expect(card.get('[role="alert"]').text()).toBe('Fichier illisible ou absent');
    expect(w.get('.part-import__replace').text()).toContain('Remplacer');
    expect(w.get('.app-footer__next').attributes('disabled')).toBeDefined();
    expect(count(server, 'PUT /api/recipes/r1/stock')).toBe(1);

    await w.get('.part-import__remove').trigger('click');
    await settle();
    expect(count(server, 'PUT /api/recipes/r1/stock')).toBe(2);
    expect(w.find('.part-import__card').exists()).toBe(false);
    expect(w.get('.app-footer__next').attributes('disabled')).toBeUndefined();
  });

  it('en anglais, affiche Remove, Replace et l’état du fichier illisible', async () => {
    const part = partFileRoutes();
    const { w } = await open(part.routes, 'en-US');
    await chooseFile(w);
    expect(w.get('.part-import__remove').text()).toContain('Remove');
    expect(w.get('.part-import__replace').text()).toContain('Replace');
    part.state.readable = false;
    await typeStock(w);
    expect(w.get('.part-import__card').text()).toContain('File unreadable or missing');
  });
});

describe('nom du fichier de pièce', () => {
  const TOO_LONG_FR =
    'Nom de fichier trop long : 255 caractères au maximum. Renommez le fichier puis réessayez.';
  const tooLong = `${'é'.repeat(252)}.svg`;

  it('refuse avant l’envoi un nom de 256 caractères, au sélecteur comme au dépôt', async () => {
    const { server, w } = await open(partFileRoutes().routes);
    expect([...tooLong]).toHaveLength(256);
    await chooseFile(w, tooLong);
    expect(w.get('.part-import [role="alert"]').text()).toContain(TOO_LONG_FR);
    await w.get('.part-import__dismiss').trigger('click');
    const file = new File(['<svg/>'], tooLong);
    await w
      .get('.stock-viewport__stage')
      .trigger('drop', { dataTransfer: { files: [file], types: ['Files'] } });
    await settle();
    expect(w.get('.part-import [role="alert"]').text()).toContain(TOO_LONG_FR);
    expect(count(server, 'POST /api/recipes/r1/part')).toBe(0);
  });

  it('accepte un nom accentué de 200 caractères', async () => {
    const { server, w } = await open(partFileRoutes().routes);
    await chooseFile(w, `${'è'.repeat(196)}.svg`);
    expect(count(server, 'POST /api/recipes/r1/part')).toBe(1);
    expect(w.find('.part-import [role="alert"]').exists()).toBe(false);
  });

  it('traduit le refus du serveur part.file_name_too_long', async () => {
    const { w } = await open(
      {
        'POST /api/recipes/r1/part': {
          status: 422,
          body: { code: 'part.file_name_too_long', params: { max_chars: 255 } },
        },
      },
      'en-US',
    );
    await chooseFile(w);
    expect(w.get('.part-import [role="alert"]').text()).toContain(
      'File name too long: 255 characters maximum. Rename the file and try again.',
    );
  });
});
