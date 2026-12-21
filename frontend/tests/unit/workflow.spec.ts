import { createPinia, setActivePinia } from 'pinia';
import { beforeEach, describe, expect, it } from 'vitest';

import { STEPS, isStepId, useWorkflowStore } from '@/stores/workflow';

describe('parcours en cinq étapes', () => {
  beforeEach(() => setActivePinia(createPinia()));

  it('commence au brut et ne laisse pas sauter d’étape', () => {
    const workflow = useWorkflowStore();
    expect(workflow.current).toBe('stock');
    expect(workflow.canAdvance).toBe(false);
    expect(workflow.goTo('milling')).toBe(false);
    expect(workflow.next()).toBeNull();
  });

  it('avance quand l’étape courante est validée', () => {
    const workflow = useWorkflowStore();
    workflow.validate('stock');
    expect(workflow.next()).toBe('preparation');
    expect(workflow.isReachable('milling')).toBe(false);
    workflow.validate('preparation');
    expect(workflow.goTo('milling')).toBe(true);
  });

  it('modifier une étape invalide les suivantes', () => {
    const workflow = useWorkflowStore();
    for (const step of STEPS) workflow.validate(step);
    workflow.invalidateFrom('preparation');
    expect(workflow.validated).toEqual(['stock']);
    expect(workflow.isReachable('finishing')).toBe(false);
  });

  it('reconnaît les identifiants d’étape', () => {
    expect(isStepId('final')).toBe(true);
    expect(isStepId('mystery')).toBe(false);
  });
});
