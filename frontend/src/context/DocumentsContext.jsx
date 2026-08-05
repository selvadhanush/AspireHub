import { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { apiFetch } from '../api/client';
import { useAuth } from './AuthContext';

const DocumentsContext = createContext(null);

export function DocumentsProvider({ children }) {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const { token } = useAuth();

  const refresh = useCallback(async () => {
    if (!token) return;
    try {
      const res = await apiFetch('/documents');
      if (!res.ok) return;
      const data = await res.json();
      setDocuments(data);
    } catch (err) {
      console.error('Failed to load documents', err);
    }
  }, [token]);

  useEffect(() => {
    // Fetch-on-mount (and again on login/logout): initial document list
    // load, refreshed again after each successful upload via the same
    // `refresh()` (see LearningPage).
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
  }, [refresh]);

  const toggleSelected = (documentId) => {
    setSelectedIds((prev) =>
      prev.includes(documentId) ? prev.filter((id) => id !== documentId) : [...prev, documentId]
    );
  };

  return (
    <DocumentsContext.Provider value={{ documents, selectedIds, toggleSelected, refresh }}>
      {children}
    </DocumentsContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components -- context hook, belongs with its provider
export function useDocuments() {
  const ctx = useContext(DocumentsContext);
  if (!ctx) throw new Error('useDocuments must be used within a DocumentsProvider');
  return ctx;
}
