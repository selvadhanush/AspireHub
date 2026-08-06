const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const STORAGE_KEY = 'aspirehub_token';

/**
 * Thin wrapper around fetch() that adds the Authorization header from
 * localStorage automatically, so the existing raw-fetch call sites in
 * App.jsx/DocumentsContext don't each have to hand-roll it. Not a full
 * API-layer split (that lands in quality/final-cleanup-pass) -- just enough
 * to avoid every fetch() repeating the same auth-header boilerplate now that
 * every route requires it.
 */
export async function apiFetch(path, options = {}) {
  const token = localStorage.getItem(STORAGE_KEY);
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (response.status === 401 && path !== '/auth/login') {
    localStorage.removeItem(STORAGE_KEY);
    window.dispatchEvent(new CustomEvent('auth:unauthorized'));
  }

  return response;
}

export { API_BASE };

