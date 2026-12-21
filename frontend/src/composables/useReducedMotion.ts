import { onBeforeUnmount, ref, type Ref } from 'vue';

const QUERY = '(prefers-reduced-motion: reduce)';

/** Indique si le système demande de réduire les animations, et suit ses changements. */
export function useReducedMotion(): Ref<boolean> {
  const reduced = ref(false);
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return reduced;
  const media = window.matchMedia(QUERY);
  reduced.value = media.matches;
  const update = (event: MediaQueryListEvent): void => {
    reduced.value = event.matches;
  };
  media.addEventListener('change', update);
  onBeforeUnmount(() => media.removeEventListener('change', update));
  return reduced;
}
