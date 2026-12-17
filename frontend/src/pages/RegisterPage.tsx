import { useState } from "react";
import { register } from "../features/auth/session";
import { Meshling } from "../features/branding/Meshling";

type Props = { onRegistered: () => void; onGoLogin: () => void };

export function RegisterPage({ onRegistered, onGoLogin }: Props) {
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(null); setMessage(null);
    try {
      const res = await register({ email, full_name: fullName, password });
      setMessage(res.message);
      onRegistered();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Registration failed.";
      setError(msg);
    } finally { setBusy(false); }
  }

  return (
    <main className="auth-page register-page">
      <div className="auth-art"><div className="auth-mascot"><Meshling className="meshling-svg"/></div><p className="kicker">MAKE ROOM FOR GREAT WORK</p><h2>Your team’s next chapter<br/>starts together.</h2><p>Build a shared space for ideas, progress, and the little wins along the way.</p></div>
      <div className="auth-form-side"><p className="kicker">LET’S GET YOU STARTED</p><h1>Create your account</h1><p className="muted">A few details and you’ll be ready to collaborate.</p>
      <form onSubmit={submit} className="auth-form">
        <label>Full name <span className="field-hint">Required · up to 120 characters</span><input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="e.g. Alex Morgan" required maxLength={120} autoComplete="name" /></label>
        <label>Email address <span className="field-hint">Required</span><input value={email} onChange={(e) => setEmail(e.target.value)} type="email" placeholder="you@example.com" required autoComplete="email" /></label>
        <label>Password <span className="field-hint">Required · 8–128 characters</span><input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Choose a secure password" required minLength={8} maxLength={128} autoComplete="new-password" /></label>
        <button aria-label={busy ? "Registering" : "Register"} className="primary large-action" disabled={busy} type="submit">{busy ? <><span className="spinner"/> Creating your account…</> : "Create account →"}</button>
      </form>
      {message && <p style={{ color: "green" }}>{message}</p>}
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      <p className="auth-switch">Already have an account? <button onClick={onGoLogin}>Sign in</button></p></div>
    </main>
  );
}
