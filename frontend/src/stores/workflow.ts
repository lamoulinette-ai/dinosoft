import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

/** Les cinq étapes, toujours dans cet ordre. */
export const STEPS = ['stock', 'preparation', 'milling', 'finishing', 'final'] as const;
export type StepId = (typeof STEPS)[number];

export function isStepId(value: unknown): value is StepId {
  return typeof value === 'string' && (STEPS as readonly string[]).includes(value);
}

export const useWorkflowStore = defineStore('workflow', () => {
  const current = ref<StepId>('stock');
  const validated = ref<StepId[]>([]);

  const currentIndex = computed(() => STEPS.indexOf(current.value));
  const canAdvance = computed(
    () => validated.value.includes(current.value) && currentIndex.value < STEPS.length - 1,
  );
  const canGoBack = computed(() => currentIndex.value > 0);

  /** Une étape est accessible si toutes les précédentes sont validées. */
  function isReachable(step: StepId): boolean {
    return STEPS.slice(0, STEPS.indexOf(step)).every((s) => validated.value.includes(s));
  }

  function isValidated(step: StepId): boolean {
    return validated.value.includes(step);
  }

  function goTo(step: StepId): boolean {
    if (!isReachable(step)) return false;
    current.value = step;
    return true;
  }

  function validate(step: StepId): void {
    if (!validated.value.includes(step)) validated.value.push(step);
  }

  /** Modifier une étape invalide celle-ci et toutes les suivantes. */
  function invalidateFrom(step: StepId): void {
    const index = STEPS.indexOf(step);
    validated.value = validated.value.filter((s) => STEPS.indexOf(s) < index);
  }

  function next(): StepId | null {
    if (!canAdvance.value) return null;
    const step = STEPS[currentIndex.value + 1];
    if (step === undefined) return null;
    current.value = step;
    return step;
  }

  function previous(): StepId | null {
    const step = STEPS[currentIndex.value - 1];
    if (step === undefined) return null;
    current.value = step;
    return step;
  }

  return {
    current,
    validated,
    currentIndex,
    canAdvance,
    canGoBack,
    isReachable,
    isValidated,
    goTo,
    validate,
    invalidateFrom,
    next,
    previous,
  };
});
