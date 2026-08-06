import { useState, useEffect, useRef } from 'react';
import { Upload, Send, MessageSquare, FileText } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useDocuments } from '../context/DocumentsContext';
import { useSessionTitle } from '../hooks/useSessionTitle';
import { useTranscriptChat } from '../hooks/useChat';
import ChatMessage from '../components/ChatMessage';
import HistorySidebar from '../components/HistorySidebar';

export default function LearningPage() {
  const [file, setFile] = useState(null);
  const [query, setQuery] = useState('');
  const [uploadStatus, setUploadStatus] = useState('');
  const messagesEndRef = useRef(null);
  const { documents, selectedIds, toggleSelected, refresh } = useDocuments();
  const { setSessionTitle } = useSessionTitle();

  const { chat, sessionId, historyRefresh, loading, send, selectSession, newSession } = useTranscriptChat({
    endpoint: '/ask',
    buildBody: (prompt) => ({ prompt, document_ids: selectedIds.length ? selectedIds : null }),
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [chat, loading]);

  useEffect(() => {
    setSessionTitle(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;

    setFile(selectedFile);
    setUploadStatus('Uploading...');
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
      const res = await apiFetch('/upload', { method: 'POST', body: formData });
      const data = await res.json();
      setUploadStatus(res.ok ? `✅ ${selectedFile.name} ready` : `❌ ${data.detail}`);
      if (res.ok) refresh();
    } catch {
      setUploadStatus('❌ Connection failed');
    }
  };

  const handleAsk = (e) => {
    e.preventDefault();
    if (!query.trim() || loading) return;
    send(query);
    setQuery('');
  };

  const handleSelectSession = (detail) => {
    selectSession(detail);
    setSessionTitle(detail.title || `Session ${detail.id}`);
  };

  const handleNewSession = () => {
    newSession();
    setSessionTitle(null);
  };

  return (
    <div className="page">
      <header className="page__header">
        <h2>Learning Hub</h2>
        <p>Context-aware learning powered by your documents.</p>
      </header>

      <HistorySidebar
        module="learning"
        currentSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onNewSession={handleNewSession}
        refreshKey={historyRefresh}
      />

      <div className="upload-zone" onClick={() => document.getElementById('fileInput').click()}>
        <input id="fileInput" type="file" accept=".pdf" onChange={handleUpload} hidden />
        <div className="upload-zone__content">
          <Upload size={28} />
          <span className="upload-zone__title">{file ? file.name : 'Drop your PDF here or click to browse'}</span>
          <span className="upload-zone__status">{uploadStatus || 'PDF documents up to 10MB'}</span>
        </div>
      </div>

      {documents.length > 0 && (
        <div className="doc-scope">
          <div className="doc-scope__label">Scope to documents (none selected = search all):</div>
          <div className="doc-scope__list">
            {documents.map((doc) => (
              <label key={doc.document_id} className="doc-scope__item">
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

      <div className="chat-panel">
        <div className="chat-panel__messages">
          {chat.length === 0 && (
            <div className="chat-panel__empty">
              <MessageSquare size={40} />
              <p>No conversation yet. Upload a document to start learning!</p>
            </div>
          )}
          {chat.map((msg, idx) => (
            <ChatMessage key={idx} msg={msg} />
          ))}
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
