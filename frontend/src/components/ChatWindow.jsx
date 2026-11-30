import React, { useState, useRef, useEffect } from 'react';

const SESSION_KEY = 'docuchat_session_id';

const newSessionId = () =>
  typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;

const createFreshSession = () => {
  const id = newSessionId();
  try {
    localStorage.setItem(SESSION_KEY, id);
  } catch {
    /* ignore */
  }
  return id;
};

const getApiBase = () => {
  const envUrl = import.meta.env.VITE_API_URL;
  if (!envUrl) return 'http://localhost:8000';
  const url = envUrl.startsWith('http') ? envUrl : `https://${envUrl}`;
  return url.replace(/\/$/, '');
};

const ChatWindow = ({ documentId }) => {
  const [query, setQuery] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(createFreshSession);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleNewChat = () => {
    const id = createFreshSession();
    setMessages([]);
    setQuery('');
    setSessionId(id);
  };

  const handleSend = async () => {
    if (!query.trim() || loading) return;

    const userMsg = { role: 'user', content: query };
    const historyToSend = messages
      .slice(-10)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, userMsg]);
    setQuery('');
    setLoading(true);

    try {
      const resp = await fetch(`${getApiBase()}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: userMsg.content,
          chat_history: historyToSend,
          session_id: sessionId,
        }),
      });

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();

      let aiMessage = { role: 'assistant', content: '', citations: [] };
      setMessages((prev) => [...prev, aiMessage]);
      setLoading(false);

      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();

        for (const line of lines) {
          if (!line.trim()) continue;
          try {
            const parsed = JSON.parse(line);
            if (parsed.type === 'citations') {
              aiMessage.citations = parsed.citations;
            } else if (parsed.type === 'chunk') {
              aiMessage.content += parsed.content;
            }

            setMessages((prev) => {
              const newMsgs = [...prev];
              newMsgs[newMsgs.length - 1] = { ...aiMessage };
              return newMsgs;
            });
          } catch {
            // ignore malformed chunk
          }
        }
      }
    } catch (e) {
      console.error(e);
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Network Error.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="chat-window">
      <div className="chat-toolbar">
        <button
          type="button"
          className="new-chat-btn"
          onClick={handleNewChat}
          disabled={loading}
        >
          + New chat
        </button>
      </div>

      <div className="messages-area">
        {messages.length === 0 && !loading && (
          <div className="empty-chat-state">
            <p className="empty-title">Ready when you are</p>
            <p className="empty-subtitle">
              {documentId
                ? 'Your document is ready. Ask any question below!'
                : 'Upload a PDF above or ask a question about your indexed documents.'}
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <p>{msg.content}</p>
            {msg.citations && msg.citations.length > 0 && (
              <div className="citations">
                <strong>Sources:</strong>
                <ul>
                  {msg.citations.map((cit, j) => (
                    <li key={j} title={cit.content_snippet}>
                      Page {cit.page} ({cit.source})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="message assistant loading">...Thinking...</div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="input-area">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about the document..."
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
        />
        <button type="button" onClick={handleSend} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  );
};

export default ChatWindow;
