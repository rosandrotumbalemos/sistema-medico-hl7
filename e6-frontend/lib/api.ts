'use client';

import type { AuthToken, CurrentUser, Exam, Patient, PatientDetail, Result } from '@/types';

const BASE = process.env.NEXT_PUBLIC_CORE_API_URL
  ? `${process.env.NEXT_PUBLIC_CORE_API_URL}/api/v1`
  : 'http://localhost:8001/api/v1';

// ---------------------------------------------------------------------------
// Token helpers
// ---------------------------------------------------------------------------

export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('e6_token');
}

export function setToken(token: string): void {
  localStorage.setItem('e6_token', token);
}

export function clearToken(): void {
  localStorage.removeItem('e6_token');
}

// ---------------------------------------------------------------------------
// Fetch com autenticação automática
// ---------------------------------------------------------------------------

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();

  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (res.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new Error('Sessão expirada. Faça login novamente.');
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as { detail?: string }).detail || `Erro ${res.status}`);
  }

  return res.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// API: Autenticação
// ---------------------------------------------------------------------------

export const auth = {
  login: (username: string, password: string) =>
    request<AuthToken>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  me: () => request<CurrentUser>('/auth/me'),
};

// ---------------------------------------------------------------------------
// API: Pacientes
// ---------------------------------------------------------------------------

export const patients = {
  list: (params?: { limit?: number; offset?: number; name?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit)  q.set('limit',  String(params.limit));
    if (params?.offset) q.set('offset', String(params.offset));
    if (params?.name)   q.set('name',   params.name);
    return request<Patient[]>(`/patients?${q}`);
  },

  get: (patientId: string) =>
    request<PatientDetail>(`/patients/${patientId}`),
};

// ---------------------------------------------------------------------------
// API: Exames
// ---------------------------------------------------------------------------

export const exams = {
  list: (params?: { limit?: number; offset?: number; status?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit)  q.set('limit',  String(params.limit));
    if (params?.offset) q.set('offset', String(params.offset));
    if (params?.status) q.set('status', params.status);
    return request<Exam[]>(`/exams?${q}`);
  },
};

// ---------------------------------------------------------------------------
// API: Resultados
// ---------------------------------------------------------------------------

export const results = {
  list: (params?: { limit?: number; offset?: number; ml_status?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit)     q.set('limit',     String(params.limit));
    if (params?.offset)    q.set('offset',    String(params.offset));
    if (params?.ml_status) q.set('ml_status', params.ml_status);
    return request<Result[]>(`/results?${q}`);
  },
};
