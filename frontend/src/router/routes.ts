import type { RouteRecordRaw } from 'vue-router';

import { isStepId } from '@/stores/workflow';

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: { name: 'step', params: { step: 'stock' } } },
      {
        path: 'step/:step',
        name: 'step',
        component: () => import('@/pages/StepPage.vue'),
        beforeEnter: (to) =>
          isStepId(to.params.step) ? true : { name: 'not-found', params: { catchAll: ['step'] } },
      },
    ],
  },
  {
    path: '/:catchAll(.*)*',
    name: 'not-found',
    component: () => import('@/pages/ErrorNotFound.vue'),
  },
];

export default routes;
