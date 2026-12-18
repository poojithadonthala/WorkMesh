import { useState } from "react";
import { apiFetch } from "../../api/client";
import { invitationErrorMessage } from "./invitationErrors";

type Props = { onSubmitted?: (msg: string) => void; className?: string };

export function JoinProjectForm({ onSubmitted, className }: Props) {
  const [code, setCode] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null); setMessage(null);
    try {
      const res = await apiFetch<{ message: string }>(`/api/v1/invitations/redeem`, {
        method: "POST",
        body: JSON.stringify({ code: code.trim() }),
      });
      setMessage(res.message);
      setCode("");
      onSubmitted?.(res.message);
    } catch (err) {
      setError(invitationErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={className}>
      <div className="action-icon join-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4M10 17l5-5-5-5m5 5H3"/></svg></div><div className="action-heading"><div><p className="kicker">ALREADY HAVE AN INVITE?</p><h2>Join a project</h2></div><p>Enter the code your project manager shared with you.</p></div>
      <form onSubmit={submit} className="join-project-form">
        <label>Invitation code <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · up to 256 characters</span><input value={code} onChange={(e) => setCode(e.target.value)} placeholder="Paste your invitation code" required maxLength={256} /></label>
        <button className="join-action" disabled={busy || !code.trim()} type="submit">{busy ? <><span className="spinner"/> Checking your invite…</> : <>Join workspace <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg></>}</button>
        {message && <p className="success-banner" role="status">✓ {message}</p>}
        {error && <p role="alert">{error}</p>}
      </form>
    </section>
  );
}
