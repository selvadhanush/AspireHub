import { useState, useEffect } from 'react';
import { History, Plus } from 'lucide-react';
import { apiFetch } from '../api/client';

// Per-module past-sessions list, backed by GET /sessions?module=X. Clicking a
// session fetches its full message history (GET /sessions/{id}) and hands it
// to the page via onSelectSession. `refreshKey` lets a page force a re-fetch
// after a new session gets created (e.g. right after the first message).
export default function HistorySidebar({ module, currentSessionId, onSelectSession, onNewSession, refreshKey }) {
  const [sessions, setSessions] = useState([]);

  useEffect(() => {
    let cancelled = false;
    apiFetch(`/sessions?module=${module}`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => {
        if (!cancelled) setSessions(data);
      })
      .catch((err) => console.error('Failed to load session history', err));
    return () => {
      cancelled = true;
    };
  }, [module, refreshKey]);

  const handleClick = async (id) => {
    try {
      const res = await apiFetch(`/sessions/${id}`);
      if (!res.ok) return;
      onSelectSession(await res.json());
    } catch (err) {
      console.error('Failed to load session', err);
    }
  };

  return (
    <div className="history-panel">
      <div className="history-panel__header">
        <span className="history-panel__label">
          <History size={14} />
          History
        </span>
        <button onClick={onNewSession} className="history-panel__new" type="button">
          <Plus size={14} /> New
        </button>
      </div>
      {sessions.length === 0 ? (
        <div className="history-panel__empty">No past sessions yet.</div>
      ) : (
        <div className="history-panel__list">
          {sessions.map((s) => (
            <button
              key={s.id}
              onClick={() => handleClick(s.id)}
              type="button"
              className={`history-panel__item${s.id === currentSessionId ? ' history-panel__item--active' : ''}`}
            >
              {s.title || new Date(s.created_at).toLocaleString()}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
