import type {
  CalendarDay,
  CompletionResponse,
  ExperimentRunResult,
  HealthResponse,
  LessonResponse,
  ProgressSummary,
} from '../types/api';

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');
const CLIENT_ID_STORAGE_KEY = 'tdai_client_id';

export class ApiClientError extends Error {
  status: number;
  code: string;
  details?: Record<string, unknown>;

  constructor(message: string, status: number, code: string, details?: Record<string, unknown>) {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getOrCreateClientId(): string {
  try {
    const existing = localStorage.getItem(CLIENT_ID_STORAGE_KEY);
    if (existing && /^[A-Za-z0-9_-]{1,64}$/.test(existing)) {
      return existing;
    }
    const generated =
      typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
        ? crypto.randomUUID().replace(/-/g, '').slice(0, 16)
        : `learner_${Math.random().toString(36).slice(2, 12)}`;
    localStorage.setItem(CLIENT_ID_STORAGE_KEY, generated);
    return generated;
  } catch {
    return 'default';
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const clientId = getOrCreateClientId();
  const headers = new Headers(init?.headers);
  headers.set('X-Client-Id', clientId);
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers,
    });
  } catch {
    throw new ApiClientError(
      'Unable to reach the backend API. Make sure the Flask server is running on port 5000.',
      0,
      'NETWORK_ERROR',
    );
  }

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new ApiClientError(
      `Server returned an unexpected response (HTTP ${response.status}).`,
      response.status,
      'INVALID_RESPONSE',
    );
  }

  const envelope = payload as {
    success?: boolean;
    data?: T;
    error?: { code?: string; message?: string; details?: Record<string, unknown> };
  };

  if (!response.ok || !envelope.success) {
    throw new ApiClientError(
      envelope.error?.message || `Request failed with status ${response.status}`,
      response.status,
      envelope.error?.code || 'API_ERROR',
      envelope.error?.details,
    );
  }

  return envelope.data as T;
}

export const api = {
  health: () => request<HealthResponse>('/api/health'),
  listDays: () => request<CalendarDay[]>('/api/days'),
  getLesson: (dayId: number) => request<LessonResponse>(`/api/days/${dayId}/lesson`),
  runExperiment: (dayId: number) =>
    request<ExperimentRunResult>(`/api/days/${dayId}/run`, {
      method: 'POST',
    }),
  getProgress: () => request<ProgressSummary>('/api/progress'),
  completeLesson: (dayId: number) =>
    request<CompletionResponse>('/api/progress/complete', {
      method: 'POST',
      body: JSON.stringify({ day_id: dayId }),
    }),
  completeChallenge: (dayId: number) =>
    request<CompletionResponse>('/api/progress/challenge', {
      method: 'POST',
      body: JSON.stringify({ day_id: dayId }),
    }),
};
