import ReactMarkdown from 'react-markdown';
import { Bot, User } from 'lucide-react';

export default function ChatMessage({ msg }) {
  const isAI = msg.sender === 'ai' || msg.role === 'assistant';
  const text = msg.text || msg.content;
  const sources = msg.sources;

  return (
    <div className={`message ${isAI ? 'message--ai' : 'message--user'}`}>
      <div className="message__avatar">{isAI ? <Bot size={18} /> : <User size={18} />}</div>
      <div className="message__bubble">
        <ReactMarkdown>{text}</ReactMarkdown>
        {sources && sources.length > 0 && (
          <div className="message__sources">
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
    </div>
  );
}
