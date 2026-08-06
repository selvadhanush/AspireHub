import { useState } from 'react';
import { Send, Loader2 } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { useDocuments } from '../context/DocumentsContext';
import { useSessionTitle } from '../hooks/useSessionTitle';
import { useDesignChat } from '../hooks/useChat';
import HistorySidebar from '../components/HistorySidebar';
import Mermaid from '../components/Mermaid';

export default function CopilotPage() {
  const [prompt, setPrompt] = useState('');
  const { selectedIds } = useDocuments();
  const { setSessionTitle } = useSessionTitle();

  const { design, sources, sessionId, historyRefresh, loading, generate, selectSession, newSession } = useDesignChat({
    endpoint: '/copilot/design',
    buildBody: (p) => ({ prompt: p, document_ids: selectedIds.length ? selectedIds : null }),
  });

  const handleGenerate = (e) => {
    e.preventDefault();
    if (!prompt.trim() || loading) return;
    generate(prompt);
  };

  const handleSelectSession = (detail) => {
    const lastUserPrompt = selectSession(detail);
    setPrompt(lastUserPrompt);
    setSessionTitle(detail.title || `Session ${detail.id}`);
  };

  const handleNewSession = () => {
    newSession();
    setPrompt('');
    setSessionTitle(null);
  };

  return (
    <div className="page">
      <header className="page__header">
        <h2>System Copilot</h2>
        <p>Architect complex systems with AI-driven structured design.</p>
      </header>

      <HistorySidebar
        module="copilot_design"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="copilot-prompt">
        <form onSubmit={handleGenerate} className="input-wrapper input-wrapper--flush">
          <input
            className="input-box"
            placeholder="What system would you like to design? (e.g. 'Scalable Video Platform')"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
          <button type="submit" className="send-btn" disabled={loading || !prompt.trim()}>
            {loading ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
          </button>
        </form>
      </div>

      {loading && !design && (
        <div className="copilot-loading">
          <Loader2 size={40} className="spin" />
          <p className="copilot-loading__title">Generating architectural blueprint…</p>
          <p className="copilot-loading__subtitle">Structuring requirements, components, and scaling strategies.</p>
        </div>
      )}

      {design && (
        <div className="design-output">
          <ReactMarkdown
            components={{
              h3: (props) => (
                <div className="design-section">
                  <h3 {...props} />
                </div>
              ),
              code: ({ inline, className, children, ...props }) => {
                const match = /language-(\w+)/.exec(className || '');
                if (!inline && match && match[1] === 'mermaid') {
                  return <Mermaid chart={String(children).replace(/\n$/, '')} />;
                }
                return (
                  <code className={className} {...props}>
                    {children}
                  </code>
                );
              },
            }}
          >
            {design}
          </ReactMarkdown>
          {sources.length > 0 && (
            <div className="design-output__sources">
              Sources:{' '}
              {sources.map((s, i) => (
                <span key={i}>
                  {i > 0 && ', '}
                  {s.filename}
                  {s.page_number != null ? ` p.${s.page_number}` : ''}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
