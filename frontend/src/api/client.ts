export const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type ApiError = {
  detail: string;
  code: string;
  field_errors?: { field: string; message: string }[];
};

export class ApiRequestError extends Error {
  status: number;
  code: string;
  fieldErrors: { field: string; message: string }[];

  constructor(status: number, err: ApiError) {
    super(err.detail || "Request failed");
    this.status = status;
    this.code = err.code || "UNKNOWN_ERROR";
    this.fieldErrors = err.field_errors || [];
  }
}

export function getToken(): string | null {
  return localStorage.getItem("workmesh_token");
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem("workmesh_token", token);
  else localStorage.removeItem("workmesh_token");
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((init.headers as Record<string, string>) || {}),
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = (data || { detail: "Request failed", code: "UNKNOWN_ERROR" }) as ApiError;
    if (res.status === 401) {
      // keep token handling simple: caller decides; pages can redirect on 401
    }
    throw new ApiRequestError(res.status, err);
  }
  return data as T;
}
