import type {
  ErrorInfo,
  ErrorParams,
  Material,
  PartPlacement,
  PartView,
  ProfileList,
  RecipeSummary,
  Stock,
  StoredRecipe,
  WorkZero,
} from './types';

/** Code affiché quand le serveur est injoignable. */
export const UNREACHABLE = 'server.unreachable';
/** Code affiché quand le serveur échoue sans erreur métier. */
export const FAILED = 'server.failed';

/** Échec d'un appel au serveur, porteur d'un code d'erreur traduisible et du statut HTTP. */
export class ApiError extends Error {
  readonly code: string;
  readonly params: ErrorParams;
  readonly status: number | null;

  constructor(code: string, params: ErrorParams = {}, status: number | null = null) {
    super(code);
    this.name = 'ApiError';
    this.code = code;
    this.params = params;
    this.status = status;
  }
}

/** Vrai quand le serveur a refusé le corps envoyé à sa validation (422 sans code métier). */
export function isValidationRefusal(error: unknown): boolean {
  return error instanceof ApiError && error.status === 422 && error.code === FAILED;
}

/** Ramène n'importe quelle erreur levée par un appel à un code traduisible. */
export function toErrorInfo(error: unknown): ErrorInfo {
  if (error instanceof ApiError) return { code: error.code, params: error.params };
  return { code: FAILED, params: {} };
}

function isBusinessError(body: unknown): body is ErrorInfo {
  if (typeof body !== 'object' || body === null) return false;
  const candidate = body as Record<string, unknown>;
  return (
    typeof candidate.code === 'string' &&
    typeof candidate.params === 'object' &&
    candidate.params !== null
  );
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, init);
  } catch {
    throw new ApiError(UNREACHABLE);
  }
  if (response.status === 422) {
    const body: unknown = await response.json().catch(() => null);
    if (isBusinessError(body)) throw new ApiError(body.code, body.params, 422);
    throw new ApiError(FAILED, {}, 422);
  }
  if (response.status >= 502 && response.status <= 504) throw new ApiError(UNREACHABLE);
  if (!response.ok) throw new ApiError(FAILED, {}, response.status);
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(FAILED);
  }
}

function sendJson<T>(method: 'POST' | 'PUT', path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}

/** Appels typés aux routes `/api` du serveur local. */
export const api = {
  listMaterials: (): Promise<Material[]> => request('/materials'),

  listProfiles: (): Promise<ProfileList> => request('/machine/profiles'),

  activateProfile: (profileId: string): Promise<ProfileList> =>
    sendJson('PUT', '/machine/profiles/active', { profile_id: profileId }),

  createRecipe: (name: string, machineProfileId: string): Promise<StoredRecipe> =>
    sendJson('POST', '/recipes', { name, machine_profile_id: machineProfileId }),

  listRecipes: (): Promise<RecipeSummary[]> => request('/recipes'),

  getRecipe: (id: string): Promise<StoredRecipe> => request(`/recipes/${encodeURIComponent(id)}`),

  renameRecipe: (id: string, name: string): Promise<StoredRecipe> =>
    sendJson('PUT', `/recipes/${encodeURIComponent(id)}/name`, { name }),

  updateStock: (id: string, stock: Stock, workZero: WorkZero): Promise<StoredRecipe> =>
    sendJson('PUT', `/recipes/${encodeURIComponent(id)}/stock`, { stock, work_zero: workZero }),

  uploadPart: (id: string, file: File): Promise<PartView> => {
    const form = new FormData();
    form.append('file', file, file.name);
    return request(`/recipes/${encodeURIComponent(id)}/part`, { method: 'POST', body: form });
  },

  removePart: (id: string): Promise<StoredRecipe> =>
    request(`/recipes/${encodeURIComponent(id)}/part`, { method: 'DELETE' }),

  getPart: (id: string): Promise<PartView | null> =>
    request(`/recipes/${encodeURIComponent(id)}/part`),

  updatePlacement: (id: string, placement: PartPlacement | null): Promise<PartView> =>
    sendJson('PUT', `/recipes/${encodeURIComponent(id)}/part/placement`, { placement }),
};
