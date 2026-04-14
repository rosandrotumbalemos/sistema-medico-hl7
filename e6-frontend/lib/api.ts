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
  list: (params?: { limit?: number; offset?: number; ml_status?: string; is_signed?: string; is_manual?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit)     q.set('limit',     String(params.limit));
    if (params?.offset)    q.set('offset',    String(params.offset));
    if (params?.ml_status) q.set('ml_status', params.ml_status);
    if (params?.is_signed) q.set('is_signed', params.is_signed);
    if (params?.is_manual) q.set('is_manual', params.is_manual);
    return request<Result[]>(`/results?${q}`);
  },

  get: (control_id: string) =>
    request<Result>(`/results/${control_id}`),

  update: (control_id: string, body: { doctor_notes?: string; observation_value?: string; exam_type_description?: string }) =>
    request<Result>(`/results/${control_id}`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),

  createManual: (body: { patient_id: string; exam_type_code: string; exam_type_description: string; observation_value?: string; doctor_notes?: string }) =>
    request<Result>('/results/manual', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  sign: (control_id: string) =>
    request<Result>(`/results/${control_id}/sign`, { method: 'POST' }),

  unsign: (control_id: string) =>
    request<Result>(`/results/${control_id}/unsign`, { method: 'POST' }),
};
