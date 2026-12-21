import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

import { api, toErrorInfo } from '@/api/client';
import type { ErrorInfo, MachineProfile, ProfileList } from '@/api/types';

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

/** Couleur et icône associées à chaque état de la machine. */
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

  const profiles = ref<MachineProfile[]>([]);
  const activeId = ref<string | null>(null);
  const isExample = ref(false);
  const profileError = ref<ErrorInfo | null>(null);

  const activeProfile = computed<MachineProfile | null>(
    () => profiles.value.find((profile) => profile.id === activeId.value) ?? null,
  );

  function setStatus(value: MachineStatus): void {
    status.value = value;
  }

  function applyList(list: ProfileList): void {
    profiles.value = list.profiles;
    activeId.value = list.active_id;
    isExample.value = list.active_is_example;
    profileError.value = null;
  }

  /** Charge les profils enregistrés et le profil actif ; renvoie `false` en cas d'échec. */
  async function loadProfiles(): Promise<boolean> {
    try {
      applyList(await api.listProfiles());
      return true;
    } catch (error) {
      profileError.value = toErrorInfo(error);
      return false;
    }
  }

  /** Rend actif un profil enregistré ; renvoie `false` en cas d'échec. */
  async function activate(profileId: string): Promise<boolean> {
    try {
      applyList(await api.activateProfile(profileId));
      return true;
    } catch (error) {
      profileError.value = toErrorInfo(error);
      return false;
    }
  }

  return {
    status,
    look,
    profiles,
    activeId,
    isExample,
    profileError,
    activeProfile,
    setStatus,
    loadProfiles,
    activate,
  };
});
