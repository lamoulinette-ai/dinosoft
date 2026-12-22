import { mount, type ComponentMountingOptions } from '@vue/test-utils';
import { createPinia, setActivePinia, type Pinia } from 'pinia';
import * as quasar from 'quasar';
import { vi } from 'vitest';
import type { Component } from 'vue';
import { createMemoryHistory, createRouter, type Router } from 'vue-router';

import type { MessageLanguages } from '@/boot/i18n';
import { i18n } from '@/boot/i18n';
import type {
  MachineProfile,
  PartPlacement,
  PartView,
  ProfileList,
  RecipeSummary,
  StoredRecipe,
} from '@/api/types';
import { rotatedSize } from '@/viewport/scene';

const QUASAR_COMPONENTS = Object.fromEntries(
  Object.entries(quasar).filter(([name]) => /^Q[A-Z]/.test(name)),
) as Record<string, Component>;

/** Profil d'exemple renvoyé par le serveur simulé (courses 600 × 400 × 100 mm). */
export const EXAMPLE_PROFILE: MachineProfile = {
  id: 'example',
  name: 'Exemple',
  controller: 'fluidnc',
  travel: { x: 600, y: 400, z: 100 },
  max_rate_mm_per_min: { x: 3000, y: 3000, z: 1000 },
  acceleration_mm_per_s2: { x: 200, y: 200, z: 100 },
  spindle: { kind: 'manual', min_rpm: null, max_rpm: null },
  has_probe: false,
  has_homing: false,
  rigidity: 0.6,
};

export function profileList(isExample = true): ProfileList {
  return { active_id: 'example', active_is_example: isExample, profiles: [EXAMPLE_PROFILE] };
}

export const MATERIALS = [
  {
    id: 'wood.pine',
    family: 'wood',
    cutting_speed_m_per_min: 400,
    depth_factor: 0.5,
    chip_loads: [],
  },
  {
    id: 'wood.oak',
    family: 'wood',
    cutting_speed_m_per_min: 350,
    depth_factor: 0.35,
    chip_loads: [],
  },
  {
    id: 'panel.mdf',
    family: 'panel',
    cutting_speed_m_per_min: 400,
    depth_factor: 0.5,
    chip_loads: [],
  },
];

export function storedRecipe(): StoredRecipe {
  return {
    id: 'r1',
    updated_at: '2026-12-21T10:00:00Z',
    recipe: {
      schema_version: 1,
      name: 'Recette du 21/12/2026',
      machine_profile_id: 'example',
      stock: null,
      work_zero: { x: 'left', y: 'front', z: 'top' },
      part: null,
      tools: [],
      preparation: {},
      roughing: null,
      finishing: null,
    },
  };
}

/** Résumé d'une recette tel que le liste `GET /api/recipes`. */
export function recipeSummary(overrides: Partial<RecipeSummary> = {}): RecipeSummary {
  return {
    id: 'r1',
    name: 'Recette du 21/12/2026',
    updated_at: '2026-12-21T10:00:00Z',
    has_stock: false,
    has_part: false,
    ...overrides,
  };
}

/** Pièce rectangulaire de 180 × 120 mm, centrée automatiquement. */
export function partView(overrides: Partial<PartView> = {}): PartView {
  return {
    file_name: 'support-etagere.svg',
    format: 'svg',
    geometry: {
      polylines: [
        {
          points: [
            { x: 0, y: 0 },
            { x: 180, y: 0 },
            { x: 180, y: 120 },
            { x: 0, y: 120 },
            { x: 0, y: 0 },
          ],
          closed: true,
        },
      ],
      bounding_box: { min_x: 0, min_y: 0, max_x: 180, max_y: 120 },
      source_unit: 'mm',
    },
    placement: null,
    effective_placement: null,
    ...overrides,
  };
}

export interface FakeResponse {
  status?: number;
  body: unknown;
}

type Route = (init: RequestInit | undefined) => FakeResponse;

/** Remplace `fetch` par un serveur simulé : clé « MÉTHODE /chemin ». */
export function fakeServer(routes: Record<string, FakeResponse | Route>) {
  const calls: { key: string; init: RequestInit | undefined }[] = [];
  const fetchMock = vi.fn((input: string, init?: RequestInit) => {
    const key = `${init?.method ?? 'GET'} ${input}`;
    calls.push({ key, init });
    const route = routes[key];
    if (!route) return Promise.reject(new TypeError(`route absente : ${key}`));
    const { status = 200, body } = typeof route === 'function' ? route(init) : route;
    return Promise.resolve(
      new Response(JSON.stringify(body), {
        status,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  });
  vi.stubGlobal('fetch', fetchMock);
  return { calls, fetchMock };
}

/** Marge par défaut du serveur (`part_import.min_margin_mm`). */
export const DEFAULT_MARGIN_MM = 2;

/**
 * Route `PUT …/part/placement` qui contrôle les marges comme le serveur : refuse avec
 * `part.exceeds_stock` (axe et plus grand excès) un placement qui sort du brut.
 */
export function placementRoute(stock: { x: number; y: number }, centred: PartPlacement): Route {
  return (init) => {
    const { placement } = JSON.parse(String(init?.body)) as { placement: PartPlacement | null };
    if (!placement) return { body: partView({ effective_placement: centred }) };
    const size = rotatedSize(partView().geometry, placement.rotation_deg);
    const margin = placement.margin_mm ?? DEFAULT_MARGIN_MM;
    const axes = [
      ['x', placement.offset_x_mm, size.x, stock.x],
      ['y', placement.offset_y_mm, size.y, stock.y],
    ] as const;
    for (const [axis, offset, length, limit] of axes) {
      const excess =
        Math.round(Math.max(margin - offset, offset + length + margin - limit) * 1000) / 1000;
      if (excess > 0) {
        return {
          status: 422,
          body: { code: 'part.exceeds_stock', params: { axis, excess_mm: excess } },
        };
      }
    }
    return { body: partView({ placement, effective_placement: placement }) };
  };
}

/** Routes de base : matières, profils, liste des recettes (vide) et création de la recette. */
export function baseRoutes(isExample = true): Record<string, FakeResponse> {
  return {
    'GET /api/materials': { body: MATERIALS },
    'GET /api/machine/profiles': { body: profileList(isExample) },
    'GET /api/recipes': { body: [] },
    'POST /api/recipes': { body: storedRecipe() },
  };
}

/** Refus de validation FastAPI standard (corps `{detail: [...]}` sans code métier). */
export function validationRefusal(field: string): FakeResponse {
  return { status: 422, body: { detail: [{ type: 'string_too_short', loc: ['body', field] }] } };
}

/**
 * Route `PUT …/name` qui nettoie le nom comme le serveur (caractères Unicode Cc et Cf et
 * espaces de bord retirés) et refuse un nom de moins de 1 ou de plus de 120 caractères.
 */
export function renameRoute(): Route {
  return (init) => {
    const { name } = JSON.parse(String(init?.body)) as { name: string };
    const cleaned = [...name]
      .filter((char) => !/[\p{Cc}\p{Cf}]/u.test(char))
      .join('')
      .trim();
    const length = [...cleaned].length;
    if (length < 1 || length > 120) return validationRefusal('name');
    const stored = storedRecipe();
    stored.recipe.name = cleaned;
    return { body: stored };
  };
}

const PART_UNREADABLE: FakeResponse = {
  status: 422,
  body: { code: 'part.unreadable', params: {} },
};

/**
 * Pièce de la recette `r1` tenue comme par le serveur : import, lecture, retrait
 * (`part.not_found` sans pièce) et enregistrement du brut, refusé avec `part.unreadable`
 * tant que le fichier enregistré est illisible (`state.readable = false`).
 */
export function partFileRoutes(view: PartView = partView()) {
  const state = { attached: false, readable: true };
  const withPart = (): StoredRecipe => {
    const stored = storedRecipe();
    if (state.attached) {
      stored.recipe.part = {
        format: view.format,
        path: `parts/r1.${view.format}`,
        file_name: view.file_name,
        template: null,
        placement: view.placement,
      };
    }
    return stored;
  };
  const routes: Record<string, Route> = {
    'POST /api/recipes/r1/part': () => {
      state.attached = true;
      state.readable = true;
      return { body: view };
    },
    'GET /api/recipes/r1/part': () => {
      if (!state.attached) return { body: null };
      return state.readable ? { body: view } : PART_UNREADABLE;
    },
    'DELETE /api/recipes/r1/part': () => {
      if (!state.attached) return { status: 422, body: { code: 'part.not_found', params: {} } };
      state.attached = false;
      state.readable = true;
      return { body: withPart() };
    },
    'PUT /api/recipes/r1/stock': () =>
      state.attached && !state.readable ? PART_UNREADABLE : { body: withPart() },
  };
  return { state, routes };
}

export function makeRouter(page: Component = { render: () => null }): Router {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', redirect: '/step/stock' },
      { path: '/step/:step', name: 'step', component: page },
    ],
  });
}

export interface TestApp {
  pinia: Pinia;
  router: Router;
}

/** Monte un composant avec Quasar, Pinia, le routeur et la langue demandée. */
export async function mountWith<C extends Component>(
  component: C,
  locale: MessageLanguages = 'fr-FR',
  options: ComponentMountingOptions<C> = {},
  page?: Component,
) {
  i18n.global.locale.value = locale;
  const pinia = createPinia();
  setActivePinia(pinia);
  const router = makeRouter(page);
  await router.push('/step/stock');
  await router.isReady();
  const wrapper = mount(component, {
    attachTo: document.body,
    ...options,
    global: {
      plugins: [[quasar.Quasar, { components: QUASAR_COMPONENTS }], i18n, pinia, router],
      ...options.global,
    },
  } as ComponentMountingOptions<C>);
  return { wrapper, pinia, router };
}

/** Attend la fin d'une animation de dépliage de Quasar (300 ms). */
export function afterSlide(): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, 400));
}

/** Laisse passer les promesses en attente (appels simulés, rendu). */
export async function settle(): Promise<void> {
  for (let i = 0; i < 6; i += 1) await new Promise((resolve) => setTimeout(resolve, 0));
}
