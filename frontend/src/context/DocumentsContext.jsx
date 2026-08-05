import { createContext, useContext, useEffect, useState, useCallback } from 'react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const DocumentsContext = createContext(null);

export function DocumentsProvider({ children }) {
  const [documents, setDocuments] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/documents`);
      if (!res.ok) return;
      const data = await res.json();
      setDocuments(data);
    } catch (err) {
      console.error('Failed to load documents', err);
    }
  }, []);

  useEffect(() => {
    // Fetch-on-mount: initial document list load, refreshed again after each
    // successful upload via the same `refresh()` (see LearningPage).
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
