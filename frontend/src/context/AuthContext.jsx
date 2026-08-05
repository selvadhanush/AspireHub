import { createContext, useContext, useState, useCallback, useEffect } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
const STORAGE_KEY = 'aspirehub_token';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(STORAGE_KEY));
  const [user, setUser] = useState(null);
  // Derived, not stored: a stored token whose /auth/me call hasn't resolved
  // yet (user still null) counts as "loading", so RequireAuth doesn't flash
  // the login page for a returning, still-logged-in user. Once fetchMe
  // settles it either sets user (loading -> false) or clears token entirely
  // (also loading -> false, since !token short-circuits it).
  const loading = Boolean(token) && user === null;

  const fetchMe = useCallback(async (authToken) => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (!res.ok) throw new Error('Failed to fetch current user');
      setUser(await res.json());
    } catch (err) {
      console.error('Failed to load current user', err);
      setUser(null);
      setToken(null);
      localStorage.removeItem(STORAGE_KEY);
    }
  }, []);

  useEffect(() => {
    // Same pattern as DocumentsContext's fetch-on-mount: fetchMe eventually
    // calls setUser/setToken, which the linter can't distinguish from an
    // unconditional synchronous setState here.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (token) fetchMe(token);
    // Only re-run when the token identity changes (login/logout), not on
    // every fetchMe re-creation.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const applyToken = useCallback((newToken) => {
    localStorage.setItem(STORAGE_KEY, newToken);
    setToken(newToken);
    // fetchMe fires from the token-change effect above; loading (derived
    // from token && !user) covers the gap until it resolves.
  }, []);

  const login = useCallback(
    async (email, password) => {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Login failed');
      applyToken(data.access_token);
    },
    [applyToken]
  );

  const register = useCallback(
    async (email, password) => {
      const res = await fetch(`${API_BASE}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Registration failed');
      applyToken(data.access_token);
    },
    [applyToken]
  );

  const logout = useCallback(() => {
    localStorage.removeItem(STORAGE_KEY);
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ token, user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components -- context hook, belongs with its provider
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
