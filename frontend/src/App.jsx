import { useState, useEffect, useRef } from 'react';
import { BrowserRouter as Router, Routes, Route, NavLink, useLocation } from 'react-router-dom';
import {
  BookOpen,
  Cpu,
  Upload,
  Send,
  MessageSquare,
  FileText,
  User,
  Bot,
  Loader2,
  Terminal,
  LogOut,
  History,
  Plus,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import mermaid from 'mermaid';
import './App.css';
import { DocumentsProvider, useDocuments } from './context/DocumentsContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { apiFetch } from './api/client';
import { streamChatResponse } from './hooks/useStreamingFetch';
import RequireAuth from './components/RequireAuth';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';

mermaid.initialize({
  startOnLoad: true,
  theme: 'dark',
  securityLevel: 'loose',
  fontFamily: 'Inter',
  flowchart: {
    useMaxWidth: true,
    htmlLabels: true,
    curve: 'basis',
  },
});

function Mermaid({ chart }) {
  const ref = useRef(null);

  // Simple sanitizer to fix common AI Mermaid syntax errors
  const sanitizeChart = (text) => {
    return text
      .replace(/\[(.*?)\]/g, (match, content) => {
        // Ensure labels with spaces or special chars are quoted
        if (content.includes(' ') || /[^a-zA-Z0-9]/.test(content)) {
          return `["${content.replace(/"/g, '')}"]`;
        }
        return match;
      });
  };

  useEffect(() => {
    if (ref.current && chart) {
      try {
        const sanitized = sanitizeChart(chart);
        ref.current.innerHTML = sanitized;
        ref.current.removeAttribute('data-processed');
        mermaid.contentLoaded();
      } catch (err) {
        console.error("Mermaid render error:", err);
      }
    }
  }, [chart]);

  return (
    <div className="mermaid-wrapper">
      <div key={chart} className="mermaid" ref={ref}>
        {chart}
      </div>
    </div>
  );
}

function Sidebar() {
  const { user, logout } = useAuth();

  return (
    <div className="sidebar">
      <div className="logo">
        <Cpu size={28} />
        <span>AspireHub</span>
      </div>

      <nav className="nav-links">
        <NavLink to="/" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <BookOpen size={20} />
          <span>Learning</span>
        </NavLink>
        <NavLink to="/copilot" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Cpu size={20} />
          <span>System Copilot</span>
        </NavLink>
        <NavLink to="/interview" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Terminal size={20} />
          <span>Mock Interview</span>
        </NavLink>
      </nav>

      <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid var(--border)' }}>
        {user && (
          <div className="nav-item" style={{ cursor: 'default' }}>
            <User size={20} />
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis' }}>{user.email}</span>
          </div>
        )}
        <button
          onClick={logout}
          className="nav-item"
          style={{ width: '100%', background: 'none', border: 'none', cursor: 'pointer', textAlign: 'left' }}
        >
          <LogOut size={20} />
          <span>Log out</span>
        </button>
      </div>
    </div>
  );
}

function ChatMessage({ msg }) {
  const isAI = msg.sender === 'ai' || msg.role === 'assistant';
  const text = msg.text || msg.content;
  const sources = msg.sources;
  return (
    <div className={`message ${isAI ? 'ai' : 'user'}`}>
      <div className="avatar">
        {isAI ? <Bot size={20} /> : <User size={20} />}
      </div>
      <div className="bubble">
        <ReactMarkdown>{text}</ReactMarkdown>
        {sources && sources.length > 0 && (
          <div style={{ marginTop: '0.75rem', paddingTop: '0.5rem', borderTop: '1px solid var(--border)', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Sources: {sources.map((s, i) => (
              <span key={i}>
                {i > 0 && ', '}
                {s.filename}{s.page_number != null ? ` p.${s.page_number}` : ''}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// Per-module past-sessions list, backed by GET /sessions?module=X. Clicking a
// session fetches its full message history (GET /sessions/{id}) and hands it
// to the page via onSelectSession. `refreshKey` lets a page force a re-fetch
// after a new session gets created (e.g. right after the first message).
function HistorySidebar({ module, currentSessionId, onSelectSession, onNewSession, refreshKey }) {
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
    <div className="card" style={{ marginBottom: '1.5rem', padding: '1rem 1.25rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          <History size={14} />
          History
        </div>
        <button
          onClick={onNewSession}
          style={{ display: 'flex', alignItems: 'center', gap: '0.25rem', background: 'none', border: 'none', color: 'var(--primary)', cursor: 'pointer', fontSize: '0.8rem' }}
        >
          <Plus size={14} /> New
        </button>
      </div>
      {sessions.length === 0 ? (
        <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No past sessions yet.</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', maxHeight: '160px', overflowY: 'auto' }}>
          {sessions.map((s) => (
            <button
              key={s.id}
              onClick={() => handleClick(s.id)}
              style={{
                textAlign: 'left',
                background: s.id === currentSessionId ? 'var(--surface-lighter)' : 'none',
                border: '1px solid var(--border)',
                borderRadius: '8px',
                padding: '0.5rem 0.75rem',
                color: 'var(--text-main)',
                cursor: 'pointer',
                fontSize: '0.85rem',
              }}
            >
              {s.title || new Date(s.created_at).toLocaleString()}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function LearningPage() {
  const [file, setFile] = useState(null);
  const [query, setQuery] = useState('');
  const [chat, setChat] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [uploadStatus, setUploadStatus] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const { documents, selectedIds, toggleSelected, refresh } = useDocuments();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [chat, loading]);

  const handleUpload = async (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;

    setFile(selectedFile);
    setUploadStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await apiFetch('/upload', {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      setUploadStatus(res.ok ? `✅ ${selectedFile.name} ready` : `❌ ${data.detail}`);
      if (res.ok) refresh();
    } catch (err) {
      setUploadStatus('❌ Connection failed');
    }
  };

  const handleAsk = async (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;

    const promptText = query;
    setChat(prev => [...prev, { sender: 'user', text: promptText }, { sender: 'ai', text: '' }]);
    setQuery('');
    setLoading(true);

    const appendToLastAiMessage = (patch) => {
      setChat(prev => {
        const next = [...prev];
        const last = next[next.length - 1];
        next[next.length - 1] = { ...last, ...(typeof patch === 'function' ? patch(last) : patch) };
        return next;
      });
    };

    try {
      const res = await apiFetch('/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: promptText,
          document_ids: selectedIds.length ? selectedIds : null,
          session_id: sessionId,
        }),
      });
      const { sessionId: newSessionId, sources, error } = await streamChatResponse(res, (token) => {
        appendToLastAiMessage((last) => ({ text: last.text + token }));
      });
      if (newSessionId) {
        setSessionId(newSessionId);
        setHistoryRefresh((n) => n + 1);
      }
      if (sources) appendToLastAiMessage({ sources });
      if (error) appendToLastAiMessage((last) => ({ text: `${last.text}\n\n⚠️ ${error}` }));
    } catch (err) {
      appendToLastAiMessage({ text: `Error: ${err.message}` });
    }
    setLoading(false);
  };

  const handleSelectSession = (detail) => {
    setSessionId(detail.id);
    setChat(detail.messages.map((m) => ({ sender: m.role === 'assistant' ? 'ai' : 'user', text: m.content, sources: m.sources })));
  };

  const handleNewSession = () => {
    setSessionId(null);
    setChat([]);
  };

  return (
    <div className="page-container">
      <header style={{ marginBottom: '2rem' }}>
        <h2 style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>Learning Hub</h2>
        <p style={{ color: 'var(--text-muted)' }}>Context-aware learning powered by your documents.</p>
      </header>

      <HistorySidebar
        module="learning"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="upload-zone" onClick={() => document.getElementById('fileInput').click()}>
        <input
          id="fileInput"
          type="file"
          accept=".pdf"
          onChange={handleUpload}
          hidden
        />
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
          <Upload size={32} color="var(--primary)" />
          <span style={{ fontWeight: 500 }}>{file ? file.name : "Drop your PDF here or click to browse"}</span>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>{uploadStatus || "PDF documents up to 10MB"}</span>
        </div>
      </div>

      {documents.length > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem', padding: '1rem 1.5rem' }}>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '0.5rem' }}>
            Scope to documents (none selected = search all):
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem' }}>
            {documents.map((doc) => (
              <label key={doc.document_id} style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.9rem', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={selectedIds.includes(doc.document_id)}
                  onChange={() => toggleSelected(doc.document_id)}
                />
                <FileText size={14} />
                {doc.filename}
              </label>
            ))}
          </div>
        </div>
      )}

      <div className="chat-container card">
        <div className="messages-list">
          {chat.length === 0 && (
            <div style={{ textAlign: 'center', marginTop: '4rem', color: 'var(--text-muted)' }}>
              <MessageSquare size={48} style={{ opacity: 0.2, marginBottom: '1rem' }} />
              <p>No conversation yet. Upload a document to start learning!</p>
            </div>
          )}
          {/* The streaming answer renders as a normal (initially empty,
              growing) chat message via `chat.map` above -- no separate
              "processing" bubble needed once tokens start arriving. */}
          {chat.map((msg, idx) => <ChatMessage key={idx} msg={msg} />)}
          <div ref={messagesEndRef} />
        </div>

        <form onSubmit={handleAsk} className="input-wrapper">
          <input
            className="input-box"
            placeholder="Ask anything about your document..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" className="send-btn" disabled={loading || !query.trim()}>
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  );
}

function CopilotPage() {
  const [prompt, setPrompt] = useState('');
  const [design, setDesign] = useState(null);
  const [sources, setSources] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [loading, setLoading] = useState(false);
  const { selectedIds } = useDocuments();

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!prompt.trim() || loading) return;

    setLoading(true);
    setDesign('');
    setSources([]);

    try {
      const res = await apiFetch('/copilot/design', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt,
          document_ids: selectedIds.length ? selectedIds : null,
          session_id: sessionId,
        }),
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

  const handleSelectSession = (detail) => {
    setSessionId(detail.id);
    const lastAssistant = [...detail.messages].reverse().find((m) => m.role === 'assistant');
    const lastUser = [...detail.messages].reverse().find((m) => m.role === 'user');
    setDesign(lastAssistant?.content || null);
    setSources(lastAssistant?.sources || []);
    setPrompt(lastUser?.content || '');
  };

  const handleNewSession = () => {
    setSessionId(null);
    setDesign(null);
    setSources([]);
    setPrompt('');
  };

  return (
    <div className="page-container">
      <header style={{ marginBottom: '2rem' }}>
        <h2 style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>System Copilot</h2>
        <p style={{ color: 'var(--text-muted)' }}>Architect complex systems with AI-driven structured design.</p>
      </header>

      <HistorySidebar
        module="copilot_design"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="card" style={{ marginBottom: '2rem' }}>
        <form onSubmit={handleGenerate} className="input-wrapper" style={{ marginTop: 0 }}>
          <input
            className="input-box"
            placeholder="What system would you like to design? (e.g. 'Scalable Video Platform')"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
          />
          <button type="submit" className="send-btn" disabled={loading || !prompt.trim()}>
            {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
          </button>
        </form>
      </div>

      {loading && !design && (
        <div style={{ textAlign: 'center', padding: '4rem' }}>
          <Loader2 size={48} className="animate-spin" style={{ color: 'var(--primary)', marginBottom: '1rem' }} />
          <p style={{ fontWeight: 500 }}>Generating Architectural Blueprint...</p>
          <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)' }}>Structuring requirements, components, and scaling strategies.</p>
        </div>
      )}

      {design && (
        <div className="design-output">
          <ReactMarkdown
            components={{
              h3: ({node, ...props}) => (
                <div className="design-section">
                  <h3 {...props} />
                </div>
              ),
              p: ({node, ...props}) => <p style={{ lineHeight: '1.7', color: '#cbd5e1', marginBottom: '1.2rem' }} {...props} />,
              strong: ({node, ...props}) => <span style={{ color: 'var(--primary)', fontWeight: 600 }} {...props} />,
              li: ({node, ...props}) => <li style={{ marginBottom: '0.6rem', color: '#cbd5e1' }} {...props} />,
              code: ({node, inline, className, children, ...props}) => {
                const match = /language-(\w+)/.exec(className || '');
                if (!inline && match && match[1] === 'mermaid') {
                  return <Mermaid chart={String(children).replace(/\n$/, '')} />;
                }
                return (
                  <code className={className} style={{
                    background: '#1e293b',
                    padding: '0.2rem 0.5rem',
                    border: '1px solid var(--border)',
                    borderRadius: '6px',
                    color: '#38bdf8'
                  }} {...props}>
                    {children}
                  </code>
                );
              },
              pre: ({node, ...props}) => (
                <div style={{ margin: '1.5rem 0' }}>
                  <pre style={{
                    background: '#020617',
                    padding: '1.5rem',
                    borderRadius: '12px',
                    border: '1px solid var(--border)',
                    overflowX: 'auto',
                  }} {...props} />
                </div>
              )
            }}
          >
            {design}
          </ReactMarkdown>
          {sources.length > 0 && (
            <div style={{ marginTop: '1rem', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Sources: {sources.map((s, i) => (
                <span key={i}>
                  {i > 0 && ', '}
                  {s.filename}{s.page_number != null ? ` p.${s.page_number}` : ''}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}



function InterviewPage() {
  const [chat, setChat] = useState([]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState(null);
  const [historyRefresh, setHistoryRefresh] = useState(0);
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chat, loading]);

  // Start the interview if chat is empty
  useEffect(() => {
    if (chat.length === 0) {
      handleInterview(null, '');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleInterview = async (currentSessionId, message) => {
    setLoading(true);
    setChat(prev => [...prev, { role: 'assistant', content: '' }]);

    const appendToLastMessage = (patch) => {
      setChat(prev => {
        const next = [...prev];
        const last = next[next.length - 1];
        next[next.length - 1] = { ...last, ...(typeof patch === 'function' ? patch(last) : patch) };
        return next;
      });
    };

    try {
      const res = await apiFetch('/copilot/interview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: currentSessionId, message }),
      });
      const { sessionId: newSessionId, error } = await streamChatResponse(res, (token) => {
        appendToLastMessage((last) => ({ content: last.content + token }));
      });
      if (newSessionId) {
        setSessionId(newSessionId);
        setHistoryRefresh((n) => n + 1);
      }
      if (error) appendToLastMessage((last) => ({ content: `${last.content}\n\n⚠️ ${error}` }));
    } catch (err) {
      appendToLastMessage({ content: `⚠️ ${err.message}` });
    }
    setLoading(false);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    setChat(prev => [...prev, { role: 'user', content: input }]);
    const message = input;
    setInput('');
    handleInterview(sessionId, message);
  };

  const handleSelectSession = (detail) => {
    setSessionId(detail.id);
    setChat(detail.messages.map((m) => ({ role: m.role, content: m.content })));
  };

  const handleNewSession = () => {
    setSessionId(null);
    setChat([]);
    handleInterview(null, '');
  };

  return (
    <div className="page-container">
      <header style={{ marginBottom: '2rem' }}>
        <h2 style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>System Interview</h2>
        <p style={{ color: 'var(--text-muted)' }}>Practice FAANG-style system design interviews with real-time feedback.</p>
      </header>

      <HistorySidebar
        module="interview"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="chat-container card">
        <div className="messages-list">
          {/* The streaming reply renders as a normal (initially empty,
              growing) chat message via `chat.map` above. */}
          {chat.map((msg, idx) => <ChatMessage key={idx} msg={msg} />)}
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

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/" element={<RequireAuth><LearningPage /></RequireAuth>} />
      <Route path="/copilot" element={<RequireAuth><CopilotPage /></RequireAuth>} />
      <Route path="/interview" element={<RequireAuth><InterviewPage /></RequireAuth>} />
    </Routes>
  );
}

function Layout() {
  const location = useLocation();
  const isAuthPage = location.pathname === '/login' || location.pathname === '/register';

  if (isAuthPage) return <AppRoutes />;

  return (
    <div className="app-layout">
      <Sidebar />
      <main className="main-content">
        <AppRoutes />
      </main>
    </div>
  );
}

function App() {
  return (
    <AuthProvider>
      <DocumentsProvider>
        <Router>
          <Layout />
        </Router>
      </DocumentsProvider>
    </AuthProvider>
  );
}

export default App;
