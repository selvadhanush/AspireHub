const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const STORAGE_KEY = 'aspirehub_token';
const REFRESH_STORAGE_KEY = 'aspirehub_refresh_token';
const AUTH_PATHS = ['/auth/login', '/auth/register', '/auth/refresh'];

function doFetch(path, options, token) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  return fetch(`${API_BASE}${path}`, { ...options, headers });
}

async function tryRefresh() {
  const refreshToken = localStorage.getItem(REFRESH_STORAGE_KEY);
  if (!refreshToken) return null;

  const res = await fetch(`${API_BASE}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!res.ok) return null;

  const data = await res.json();
  localStorage.setItem(STORAGE_KEY, data.access_token);
  window.dispatchEvent(new CustomEvent('auth:token-refreshed', { detail: data.access_token }));
  return data.access_token;
}

/**
 * Thin wrapper around fetch() that adds the Authorization header from
 * localStorage automatically, so the existing raw-fetch call sites in
 * App.jsx/DocumentsContext don't each have to hand-roll it. Not a full
 * API-layer split (that lands in quality/final-cleanup-pass) -- just enough
 * to avoid every fetch() repeating the same auth-header boilerplate now that
 * every route requires it.
 *
 * On a 401 from any route other than the auth endpoints themselves, makes
 * one attempt to silently refresh the access token (stateless JWT refresh,
 * see backend/app/routers/auth.py) and retries the original request once.
 * Only fires auth:unauthorized (session-ending) if that refresh also fails
 * or there's no refresh token to try.
 */
export async function apiFetch(path, options = {}) {
  const token = localStorage.getItem(STORAGE_KEY);
  let response = await doFetch(path, options, token);

  if (response.status === 401 && !AUTH_PATHS.includes(path)) {
    const newToken = await tryRefresh();
    if (newToken) {
      response = await doFetch(path, options, newToken);
    }
    if (response.status === 401) {
      localStorage.removeItem(STORAGE_KEY);
      localStorage.removeItem(REFRESH_STORAGE_KEY);
      window.dispatchEvent(new CustomEvent('auth:unauthorized'));
    }
  }

  return response;
}

export { API_BASE };
