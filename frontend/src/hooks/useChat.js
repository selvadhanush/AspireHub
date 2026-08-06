import { useState } from 'react';
import { apiFetch } from '../api/client';
import { streamChatResponse } from './useStreamingFetch';

// Shared streaming/session-management logic for the two transcript-shaped
// modules (Learning's Q&A, the Interview simulator). Copilot's design
// generator (useDesignChat, below) keeps its own hook since it produces one
// growing document rather than a back-and-forth transcript.
export function useTranscriptChat({ endpoint, buildBody }) {
  const [chat, setChat] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [loading, setLoading] = useState(false);

  const appendToLast = (patch) => {
    setChat((prev) => {
      const next = [...prev];
      const last = next[next.length - 1];
      next[next.length - 1] = { ...last, ...(typeof patch === 'function' ? patch(last) : patch) };
      return next;
    });
  };

  // `silent` skips adding a user bubble -- used for the Interview page's
  // empty "kick off the conversation" call. `sessionIdOverride` lets a
  // caller that just reset the session (e.g. "New Session") force the
  // request to carry the fresh id instead of the stale one still sitting
  // in this closure's `sessionId` state until the next render.
  const send = async (message, { silent = false, sessionIdOverride } = {}) => {
    if (loading) return;
    const effectiveSessionId = sessionIdOverride !== undefined ? sessionIdOverride : sessionId;
    setChat((prev) => [
      ...prev,
      ...(silent ? [] : [{ role: 'user', content: message }]),
      { role: 'assistant', content: '' },
    ]);
    setLoading(true);

    try {
      const res = await apiFetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...buildBody(message), session_id: effectiveSessionId }),
      });
      const { sessionId: newSessionId, sources, error } = await streamChatResponse(res, (token) => {
        appendToLast((last) => ({ content: last.content + token }));
      });
      if (newSessionId) {
        setSessionId(newSessionId);
        setHistoryRefresh((n) => n + 1);
      }
      if (sources) appendToLast({ sources });
      if (error) appendToLast((last) => ({ content: `${last.content}\n\n⚠️ ${error}` }));
    } catch (err) {
      appendToLast({ content: `⚠️ ${err.message}` });
    }
    setLoading(false);
  };

  const selectSession = (detail) => {
    setSessionId(detail.id);
    setChat(detail.messages.map((m) => ({ role: m.role, content: m.content, sources: m.sources })));
  };

  const newSession = () => {
    setSessionId(null);
    setChat([]);
  };

  return { chat, sessionId, historyRefresh, loading, send, selectSession, newSession };
}

export function useDesignChat({ endpoint, buildBody }) {
  const [design, setDesign] = useState(null);
  const [sources, setSources] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [loading, setLoading] = useState(false);

  const generate = async (prompt) => {
    if (loading) return;
    setLoading(true);
    setDesign('');
    setSources([]);

    try {
      const res = await apiFetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...buildBody(prompt), session_id: sessionId }),
      });
      const { sessionId: newSessionId, sources: newSources, error } = await streamChatResponse(res, (token) => {
        setDesign((prev) => (prev || '') + token);
      });
      if (newSessionId) {
        setSessionId(newSessionId);
        setHistoryRefresh((n) => n + 1);
      }
      if (newSources) setSources(newSources);
      if (error) setDesign((prev) => `${prev || ''}\n\n> ⚠️ ${error}`);
    } catch (err) {
      setDesign(`⚠️ ${err.message}`);
    }
    setLoading(false);
  };

  // Returns the session's last user prompt so the page can restore it into
  // its own prompt input state.
  const selectSession = (detail) => {
    setSessionId(detail.id);
    const lastAssistant = [...detail.messages].reverse().find((m) => m.role === 'assistant');
    const lastUser = [...detail.messages].reverse().find((m) => m.role === 'user');
    setDesign(lastAssistant?.content || null);
    setSources(lastAssistant?.sources || []);
    return lastUser?.content || '';
  };

  const newSession = () => {
    setSessionId(null);
    setDesign(null);
    setSources([]);
  };

  return { design, sources, sessionId, historyRefresh, loading, generate, selectSession, newSession };
}
