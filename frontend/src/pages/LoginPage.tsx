import { useState } from "react";
import { login } from "../features/auth/session";
import { Meshling } from "../features/branding/Meshling";

type Props = { onLoggedIn: () => void; onGoRegister: () => void; notice?: string | null };

export function LoginPage({ onLoggedIn, onGoRegister, notice }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(null);
    try {
      await login({ email, password });
      onLoggedIn();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Sign in failed.";
      setError(msg);
    } finally { setBusy(false); }
  }

  return (
    <main className="auth-page login-page">
      <div className="auth-art"><div className="auth-mascot"><Meshling className="meshling-svg"/></div><div className="auth-art-message"><p className="kicker">A LITTLE MORE IN SYNC</p><h2>Work flows better<br/>when we work together.</h2></div><p className="auth-art-caption">Make space for good ideas, thoughtful progress, and the people who make it happen.</p></div>
      <div className="auth-form-side"><p className="kicker">WELCOME BACK</p><h1>Sign in</h1><p className="muted">Pick up right where your team left off.</p>
      <form onSubmit={submit} className="auth-form">
        <label>Email address <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span><input value={email} onChange={(e) => setEmail(e.target.value)} type="email" placeholder="you@example.com" required autoComplete="email" /></label>
        <label>Password <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · at least 8 characters</span><input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Enter your password" required minLength={8} maxLength={128} autoComplete="current-password" /></label>
        <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
        <button className="primary large-action" disabled={busy} type="submit">{busy ? <><span className="spinner"/> Signing you in…</> : "Sign in →"}</button>
      </form>
      {notice && <p className="success-banner" role="status">{notice}</p>}
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      <p className="auth-switch">New to WorkMesh? <button aria-label="Create one" onClick={onGoRegister}>Create your account</button></p></div>
    </main>
  );
}
