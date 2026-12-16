import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

let accessToken = '';

function formatError(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail.map((item) => item.msg || 'Invalid input').join(' · ');
  }
  return 'Request failed';
}

async function api(path, options = {}) {
  const r = await fetch(path, {
    ...options,
    headers: {
      ...options.headers,
      ...(accessToken ? { Authorization: 'Bearer ' + accessToken } : {}),
    },
  });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(formatError(d.detail));
  return d;
}

function AuthView({ onAuthenticated }) {
  const [mode, setMode] = useState('login');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const isRegister = mode === 'register';

  function switchMode(nextMode) {
    setMode(nextMode);
    setError('');
    setConfirmPassword('');
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (busy) return;
    const cleanUser = username.trim();
    if (cleanUser.length < 3 || !/^[a-zA-Z0-9_.-]+$/.test(cleanUser)) {
      setError('Username must be 3–64 characters using only letters, numbers, ., _, or -.');
      return;
    }
    if (password.length < 12) {
      setError('Password must be at least 12 characters.');
      return;
    }
    if (isRegister && password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setBusy(true);
    setError('');
    try {
      const d = await api('/auth/' + mode, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: cleanUser, password }),
      });
      onAuthenticated(d.access_token, cleanUser);
      setPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-brand">
        <strong>
          RAG<span>Forge</span>
        </strong>
        <small>KNOWLEDGE STUDIO / PRIVATE WORKSPACE</small>
      </div>

      <section className="auth-card" aria-label={isRegister ? 'Create account' : 'Sign in'}>
        <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={!isRegister}
            className={!isRegister ? 'tab active' : 'tab'}
            onClick={() => switchMode('login')}
            disabled={busy}
          >
            Sign in
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={isRegister}
            className={isRegister ? 'tab active' : 'tab'}
            onClick={() => switchMode('register')}
            disabled={busy}
          >
            Register
          </button>
        </div>

        <div className="auth-header">
          <h1>{isRegister ? 'Create your account' : 'Welcome back'}</h1>
          <p>
            {isRegister
              ? 'Register a private workspace to upload documents and run grounded Q&A.'
              : 'Sign in to access your indexed documents and evidence studio.'}
          </p>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="field">
            <span>Username</span>
            <input
              required
              minLength={3}
              maxLength={64}
              pattern="^[a-zA-Z0-9_.-]+$"
              autoComplete="username"
              placeholder="e.g. praveen.ai"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
            {isRegister && (
              <small className="hint">3–64 characters: letters, numbers, ., _, or -</small>
            )}
          </label>

          <label className="field">
            <span className="field-row">
              <span>Password</span>
              <button
                type="button"
                className="link-btn"
                onClick={() => setShowPassword((v) => !v)}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </span>
            <input
              required
              type={showPassword ? 'text' : 'password'}
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              minLength={12}
              maxLength={128}
              placeholder="Minimum 12 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            {isRegister && <small className="hint">Minimum 12 characters</small>}
          </label>

          {isRegister && (
            <label className="field">
              <span>Confirm password</span>
              <input
                required
                type={showPassword ? 'text' : 'password'}
                autoComplete="new-password"
                minLength={12}
                maxLength={128}
                placeholder="Re-enter your password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
              />
            </label>
          )}

          {error && (
            <p role="alert" className="error auth-error">
              {error}
            </p>
          )}

          <button type="submit" className="auth-submit" disabled={busy}>
            {busy
              ? isRegister
                ? 'Creating account…'
                : 'Signing in…'
              : isRegister
                ? 'Create account'
                : 'Sign in'}
          </button>
        </form>

        <p className="auth-switch">
          {isRegister ? 'Already have an account?' : "Don't have an account?"}{' '}
          <button
            type="button"
            className="link-btn"
            disabled={busy}
            onClick={() => switchMode(isRegister ? 'login' : 'register')}
          >
            {isRegister ? 'Sign in' : 'Create one'}
          </button>
        </p>
      </section>
    </div>
  );
}

function App() {
  const [token, setToken] = useState('');
  const [currentUser, setCurrentUser] = useState('');
  const [file, setFile] = useState(null);
  const [docs, setDocs] = useState([]);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);

  async function upload() {
    if (!file || busy) return;
    setBusy('upload');
    setError('');
    try {
      const body = new FormData();
      body.append('file', file);
      const d = await api('/documents', { method: 'POST', body });
      setDocs((v) => [...v, d]);
      setFile(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy('');
    }
  }

  async function ask(e) {
    e.preventDefault();
    if (!question.trim() || busy) return;
    const q = question.trim();
    setBusy('ask');
    setError('');
    try {
      const d = await api('/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      });
      const m = { ...d, question: q };
      setMessages((v) => [...v, m]);
      setSelected(m);
      setQuestion('');
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy('');
    }
  }

  if (!token) {
    return (
      <AuthView
        onAuthenticated={(newToken, user) => {
          accessToken = newToken;
          setToken(newToken);
          setCurrentUser(user);
        }}
      />
    );
  }

  return (
    <>
      <header>
        <strong>
          RAG<span>Forge</span>
        </strong>
        <small>KNOWLEDGE STUDIO / V2{currentUser ? ` · ${currentUser}` : ''}</small>
        <button
          onClick={() => {
            accessToken = '';
            setToken('');
            setCurrentUser('');
            setDocs([]);
            setMessages([]);
            setSelected(null);
            setQuestion('');
            setFile(null);
            setError('');
          }}
          disabled={!!busy}
        >
          Sign out
        </button>
      </header>
      <main>
        <aside>
          <h2>Documents</h2>
          <p>Index PDF or TXT files up to 5 MB.</p>
          <input
            aria-label="Choose document"
            type="file"
            accept=".pdf,.txt"
            onChange={(e) => setFile(e.target.files[0])}
          />
          <button disabled={!file || !!busy} onClick={upload}>
            {busy === 'upload' ? 'Indexing…' : 'Index document'}
          </button>
          <h3>Session uploads</h3>
          {docs.map((d, i) => (
            <article key={i}>
              {d.source}
              <small>{d.chunks} passages</small>
            </article>
          ))}
          <p>
            Previously indexed documents remain searchable. This list shows only uploads from
            this browser session.
          </p>
        </aside>
        <section className="chat">
          <h1>Ask your knowledge base</h1>
          <p>Find evidence and explore document-backed answers.</p>
          <div className="messages">
            {!messages.length && (
              <article>Upload a document or ask about previously indexed content.</article>
            )}
            {messages.map((m, i) => (
              <article key={i}>
                <h3>{m.question}</h3>
                <p className="answer">
                  {m.answer || 'Retrieval-only mode. See source passages for evidence.'}
                </p>
                <button className="secondary" onClick={() => setSelected(m)}>
                  View {m.sources.length} sources
                </button>
              </article>
            ))}
          </div>
          <form onSubmit={ask}>
            <textarea
              aria-label="Question"
              maxLength={2000}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about your documents…"
            />
            <button disabled={!!busy || !question.trim()}>
              {busy === 'ask' ? 'Searching…' : 'Ask RAGForge'}
            </button>
          </form>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
        </section>
        <aside>
          <h2>Evidence</h2>
          {selected?.evaluation && (
            <article>
              <h3>Citation check</h3>
              <p>
                {selected.evaluation.all_citations_valid
                  ? 'All cited IDs exist'
                  : 'Missing or invalid citation IDs'}
              </p>
              <small>Not a factual accuracy guarantee.</small>
            </article>
          )}
          {selected?.sources.map((s) => (
            <article key={s.citation}>
              <h3>
                [{s.citation}] {s.source}
              </h3>
              <small>
                Page {s.page} · similarity {Number(s.score).toFixed(2)}
              </small>
              <p className="answer">{s.text}</p>
            </article>
          ))}
          {!selected && <p>Source passages will appear here.</p>}
        </aside>
      </main>
      <footer>
        Local single-user prototype. Configured LLM providers receive retrieved passages. Avoid
        sensitive documents.
      </footer>
    </>
  );
}

createRoot(document.getElementById('root')).render(<App />);
