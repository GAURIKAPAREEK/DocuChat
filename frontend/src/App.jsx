import React, { useState, useEffect } from 'react';
import './index.css';
import UploadModal from './components/UploadModal';
import ChatWindow from './components/ChatWindow';
import ImageChat from "./components/ImageChat";

function DocuChatLogo({ size = 24 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="docuGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#a855f7" />
          <stop offset="55%" stopColor="#6366f1" />
          <stop offset="100%" stopColor="#f59e0b" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="18" fill="url(#docuGrad)" />
      <path
        d="M21 17H33C42.5 17 49 23.2 49 32C49 40.8 42.5 47 33 47H21V17ZM28 23.5V40.5H32.8C38.4 40.5 42 37.1 42 32C42 26.9 38.4 23.5 32.8 23.5H28Z"
        fill="white"
      />
      <circle cx="46" cy="18" r="3.5" fill="#fde68a" />
    </svg>
  );
}

function App() {
  const [documentId, setDocumentId] = useState(null);
  const [theme, setTheme] = useState(() => localStorage.getItem('docuchat-theme') || 'dark');
  const [showWelcome, setShowWelcome] = useState(true);
  const [isExitingWelcome, setIsExitingWelcome] = useState(false);
  const [showImageChat, setShowImageChat] = useState(false); // NAYA

  // Clear old saved chat history on every page refresh (keep theme setting)
  useState(() => {
    const savedTheme = localStorage.getItem('docuchat-theme');
    localStorage.clear();
    sessionStorage.clear();
    if (savedTheme) {
      localStorage.setItem('docuchat-theme', savedTheme);
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('docuchat-theme', theme);
  }, [theme]);

  useEffect(() => {
    const exitTimer = setTimeout(() => {
      setIsExitingWelcome(true);
    }, 2300);

    const hideTimer = setTimeout(() => {
      setShowWelcome(false);
    }, 2900);

    return () => {
      clearTimeout(exitTimer);
      clearTimeout(hideTimer);
    };
  }, []);

  const handleEnterChat = () => {
    setIsExitingWelcome(true);
    setTimeout(() => {
      setShowWelcome(false);
    }, 450);
  };

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <>
      {showWelcome && (
        <div
          className={`welcome-overlay ${isExitingWelcome ? 'welcome-exit' : ''}`}
          onClick={handleEnterChat}
        >
          <div className="welcome-card" onClick={(e) => e.stopPropagation()}>
            <div className="welcome-logo-ring">
              <DocuChatLogo size={64} />
            </div>
            <h2 className="welcome-title">Welcome to DocuChat</h2>
            <p className="welcome-subtitle">
              Upload your PDFs and chat with your documents instantly
            </p>
            <button type="button" className="welcome-btn" onClick={handleEnterChat}>
              Start Chatting →
            </button>
          </div>
        </div>
      )}

      <div className={`app-container ${!showWelcome ? 'app-reveal' : ''}`}>
        <header className="app-header">
          <div className="brand-group">
            <div className="brand-logo">
              <DocuChatLogo size={38} />
            </div>
            <div>
              <h1>DocuChat</h1>
              <p className="brand-tagline">AI Document Intelligence</p>
            </div>
          </div>

          <div className="header-actions">
            {!documentId ? (
              <UploadModal onUploadSuccess={(id) => setDocumentId(id)} />
            ) : (
              <span className="doc-badge">
                <span className="status-dot"></span>
                Document Active
              </span>
            )}

            {/* NAYA: Image chat button */}
            <button
              type="button"
              className="theme-toggle"
              onClick={() => setShowImageChat(true)}
              title="Ask about an image"
              aria-label="Ask about an image"
              style={{ fontSize: 18 }}
            >
              🖼️
            </button>

            <button
              type="button"
              className="theme-toggle"
              onClick={toggleTheme}
              title={theme === 'dark' ? 'Switch to White Theme' : 'Switch to Dark Theme'}
              aria-label="Toggle color theme"
            >
              {theme === 'dark' ? (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="5" />
                  <line x1="12" y1="1" x2="12" y2="3" />
                  <line x1="12" y1="21" x2="12" y2="23" />
                  <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
                  <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
                  <line x1="1" y1="12" x2="3" y2="12" />
                  <line x1="21" y1="12" x2="23" y2="12" />
                  <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
                  <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
                </svg>
              ) : (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
                </svg>
              )}
            </button>
          </div>
        </header>

        <main className="app-main">
          <ChatWindow documentId={documentId} />
        </main>
      </div>

      {/* NAYA: Image chat popup */}
      {showImageChat && (
        <div
          onClick={() => setShowImageChat(false)}
          style={{
            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            zIndex: 1000, padding: 16,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: theme === 'dark' ? '#1e1b2e' : '#ffffff',
              color: theme === 'dark' ? '#f1f1f5' : '#1a1a1a',
              borderRadius: 16, padding: 20, width: '100%', maxWidth: 540,
              maxHeight: '90vh', overflowY: 'auto', position: 'relative',
            }}
          >
            <button
              type="button"
              onClick={() => setShowImageChat(false)}
              aria-label="Close"
              style={{
                position: 'absolute', top: 10, right: 14, background: 'none',
                border: 'none', color: 'inherit', fontSize: 22, cursor: 'pointer',
              }}
            >
              ×
            </button>
            <ImageChat />
          </div>
        </div>
      )}
    </>
  );
}

export default App;
