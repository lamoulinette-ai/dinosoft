import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

/** États renvoyés par le serveur (MachineStatus côté Python). */
export const MACHINE_STATUSES = [
  'idle',
  'run',
  'hold',
  'jog',
  'home',
  'alarm',
  'door',
  'check',
  'sleep',
  'disconnected',
] as const;
export type MachineStatus = (typeof MACHINE_STATUSES)[number];

interface StatusLook {
  color: string;
  icon: string;
}

/** Mêmes couleurs et icônes partout dans l'application (jamais la couleur seule). */
export const STATUS_LOOK: Record<MachineStatus, StatusLook> = {
  idle: { color: 'positive', icon: 'check_circle' },
  run: { color: 'info', icon: 'autorenew' },
  hold: { color: 'warning', icon: 'pause_circle' },
  jog: { color: 'info', icon: 'open_with' },
  home: { color: 'info', icon: 'home' },
  alarm: { color: 'negative', icon: 'error' },
  door: { color: 'negative', icon: 'sensor_door' },
  check: { color: 'grey-7', icon: 'fact_check' },
  sleep: { color: 'grey-7', icon: 'bedtime' },
  disconnected: { color: 'grey-7', icon: 'link_off' },
};

export const useMachineStore = defineStore('machine', () => {
  const status = ref<MachineStatus>('disconnected');
  const look = computed(() => STATUS_LOOK[status.value]);

  function setStatus(value: MachineStatus): void {
    status.value = value;
  }

  return { status, look, setStatus };
});
