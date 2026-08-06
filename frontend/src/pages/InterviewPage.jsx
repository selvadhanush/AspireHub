import { useState, useEffect, useRef } from 'react';
import { Send } from 'lucide-react';
import { useSessionTitle } from '../hooks/useSessionTitle';
import { useTranscriptChat } from '../hooks/useChat';
import ChatMessage from '../components/ChatMessage';
import HistorySidebar from '../components/HistorySidebar';

export default function InterviewPage() {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const { setSessionTitle } = useSessionTitle();

  const { chat, sessionId, historyRefresh, loading, send, selectSession, newSession } = useTranscriptChat({
    endpoint: '/copilot/interview',
    buildBody: (message) => ({ message }),
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chat, loading]);

  // Kick off the interview with the interviewer's opening message on mount.
  useEffect(() => {
    setSessionTitle(null);
    send('', { silent: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;
    send(input);
    setInput('');
  };

  const handleSelectSession = (detail) => {
    selectSession(detail);
    setSessionTitle(detail.title || `Session ${detail.id}`);
  };

  const handleNewSession = () => {
    newSession();
    setSessionTitle(null);
    // sessionId state hasn't re-rendered yet here, so pass null explicitly
    // instead of relying on send()'s closed-over (still stale) sessionId --
    // otherwise the fresh interview silently appends to the old transcript.
    send('', { silent: true, sessionIdOverride: null });
  };

  return (
    <div className="page">
      <header className="page__header">
        <h2>System Interview</h2>
        <p>Practice FAANG-style system design interviews with real-time feedback.</p>
      </header>

      <HistorySidebar
        module="interview"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="chat-panel">
        <div className="chat-panel__messages">
          {chat.map((msg, idx) => (
            <ChatMessage key={idx} msg={msg} />
          ))}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={handleSubmit} className="input-wrapper">
          <input
            className="input-box"
            placeholder="Talk to the interviewer..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="send-btn" disabled={loading || !input.trim()}>
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  );
}
