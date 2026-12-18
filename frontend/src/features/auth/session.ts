import { apiFetch, getToken, setToken } from "../../api/client";
export { getToken };

export type AuthUser = {
  id: string;
  email: string;
  full_name: string;
  designation: string | null;
  employee_id: string | null;
};
export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: AuthUser;
  message: string;
};

export async function register(payload: {
  email: string;
  full_name: string;
  password: string;
  designation?: string | null;
  employee_id?: string | null;
}) {
  return apiFetch<{ id: string; email: string; full_name: string; message: string }>(
    "/api/v1/auth/register",
    { method: "POST", body: JSON.stringify(payload) },
  );
}

export async function login(payload: { email: string; password: string }) {
  const data = await apiFetch<AuthResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  setToken(data.access_token);
  return data;
}

export async function me() {
  return apiFetch<AuthUser>("/api/v1/auth/me");
}

export function logout() {
  setToken(null);
}

export function hasToken() {
  return !!getToken();
}
