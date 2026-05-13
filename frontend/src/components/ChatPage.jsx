import React, { useEffect, useState, useRef } from 'react';
import { Send, FileText, Film, Sparkles } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import useAppStore from '../stores/appStore';
import { chatAPI, mediaAPI } from '../services/api';
import toast from 'react-hot-toast';

export default function ChatPage() {
  const {
    messages, addMessage, clearMessages,
    documents, mediaFiles, fetchDocuments, fetchMedia,
    selectedDocIds, selectedMediaIds, toggleDocSelection, toggleMediaSelection,
    currentSession, setCurrentSession,
  } = useAppStore();

  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  useEffect(() => {
    fetchDocuments();
    fetchMedia();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const question = input.trim();
    setInput('');
    addMessage({ role: 'user', content: question });
    setLoading(true);

    try {
      const { data } = await chatAPI.ask({
        question,
        session_id: currentSession,
        document_ids: selectedDocIds,
        media_ids: selectedMediaIds,
      });
      setCurrentSession(data.session_id);
      addMessage({
        role: 'assistant',
        content: data.answer,
        sources: data.sources,
        timestamp_refs: data.timestamp_refs,
      });
    } catch (err) {
      toast.error('Failed to get response');
      addMessage({ role: 'assistant', content: 'Sorry, something went wrong. Please try again.' });
    }
    setLoading(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleTimestampClick = async (ref) => {
    // Open media player at timestamp
    const mediaId = ref.media_id;
    const startSeconds = ref.start_seconds;
    window.open(`/media?play=${mediaId}&t=${startSeconds}`, '_self');
  };

  const formatTime = (s) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    return `${m}:${sec.toString().padStart(2, '0')}`;
  };

  return (
    <div className="chat-container">
      {/* Context Selector */}
      {(documents.length > 0 || mediaFiles.length > 0) && (
        <div className="context-selector">
          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginRight: 8 }}>Context:</span>
          {documents.map((d) => (
            <span
              key={d.id}
              className={`context-chip ${selectedDocIds.includes(d.id) ? 'selected' : ''}`}
              onClick={() => toggleDocSelection(d.id)}
            >
              <FileText size={12} /> {d.filename}
            </span>
          ))}
          {mediaFiles.map((m) => (
            <span
              key={m.id}
              className={`context-chip ${selectedMediaIds.includes(m.id) ? 'selected' : ''}`}
              onClick={() => toggleMediaSelection(m.id)}
            >
              <Film size={12} /> {m.filename}
            </span>
          ))}
        </div>
      )}

      {/* Messages */}
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <div className="empty-icon"><Sparkles size={32} /></div>
            <h3>Start a conversation</h3>
            <p>Upload files and ask questions about your content</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`chat-message ${msg.role}`}>
            {msg.role === 'assistant' ? (
              <ReactMarkdown>{msg.content}</ReactMarkdown>
            ) : (
              msg.content
            )}
            {msg.timestamp_refs?.length > 0 && (
              <div className="sources">
                🕐 Timestamps:
                {msg.timestamp_refs.map((ref, j) => (
                  <span key={j} className="timestamp-ref" onClick={() => handleTimestampClick(ref)}>
                    ▶ {formatTime(ref.start_seconds)} - {formatTime(ref.end_seconds)}
                  </span>
                ))}
              </div>
            )}
            {msg.sources?.length > 0 && (
              <div className="sources">
                📎 {msg.sources.length} source{msg.sources.length > 1 ? 's' : ''} referenced
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="chat-message assistant">
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <div className="loading-spinner" /> Thinking...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="chat-input-area">
        <textarea
          ref={textareaRef}
          id="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your uploaded files..."
          rows={1}
        />
        <button className="btn btn-primary" onClick={handleSend} disabled={loading || !input.trim()} id="chat-send-btn">
          <Send size={18} />
        </button>
      </div>
    </div>
  );
}
