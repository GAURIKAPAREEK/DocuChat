import React, { useState, useEffect } from 'react';

const SESSION_KEY = 'docuchat_session_id';

const newSessionId = () =>
  typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;

const getSessionId = () => {
  try {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
      id = newSessionId();
      localStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    return newSessionId();
  }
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
  const [sessionId, setSessionId] = useState(getSessionId);

  // Page khulte hi (ya New chat ke baad) purani history MongoDB se laao
  useEffect(() => {
    let cancelled = false;
    const loadHistory = async () => {
      try {
        const resp = await fetch(`${getApiBase()}/api/history/${sessionId}`);
        if (!resp.ok) return;
        const data = await resp.json();
        if (cancelled) return;
        setMessages(
          (data.messages || []).map((m) => ({
            role: m.role,
            content: m.content,
            citations: m.sources || [],
          }))
        );
      } catch (e) {
        console.error('History load failed', e);
      }
    };
    loadHistory();
    return () => {
      cancelled = true;
    };
  }, [sessionId]);

  const handleNewChat = () => {
    const id = newSessionId();
    try {
      localStorage.setItem(SESSION_KEY, id);
    } catch {
      /* ignore */
    }
    setMessages([]);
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

      // Buffer: ek JSON line do network chunks mein toot sakti hai
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop(); // aakhri adhoori line agle round ke liye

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
          } catch (e) {
            // kharab line ignore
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
      <div
        className="chat-toolbar"
        style={{
          display: 'flex',
          justifyContent: 'flex-end',
          padding: '10px 20px 0',
        }}
      >
        <button onClick={handleNewChat} disabled={loading}>
          + New chat
        </button>
      </div>

      <div className="messages-area">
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
      </div>

      <div className="input-area">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about the document..."
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
        />
        <button onClick={handleSend} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  );
};

export default ChatWindow;