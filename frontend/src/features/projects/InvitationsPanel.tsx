import { useEffect, useState } from "react";
import { apiFetch } from "../../api/client";

type Invitation = {
  id: string; project_id: string; code_prefix: string; status: "active" | "revoked";
  expires_at: string | null; revoked_at: string | null; created_at: string; last_used_at: string | null;
};

type Props = { projectId: string };

export function InvitationsPanel({ projectId }: Props) {
  const [items, setItems] = useState<Invitation[]>([]);
  const [oneTimeCode, setOneTimeCode] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [revokingId, setRevokingId] = useState<string | null>(null);

  async function load() {
    setError(null);
    try {
      const res = await apiFetch<{ items: Invitation[] }>(`/api/v1/projects/${projectId}/invitations?limit=20&offset=0`);
      setItems(res.items);
    } catch (e) { setError(e instanceof Error ? e.message : "Could not load invitations."); }
    finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [projectId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function createInvite() {
    setError(null);
    setBusy(true);
    try {
      const res = await apiFetch<{ code: string }>(`/api/v1/projects/${projectId}/invitations`, {
        method: "POST", body: JSON.stringify({})
      });
      setOneTimeCode(res.code); // shown once
      await load();
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Failed to create invitation";
      setError(msg);
    } finally { setBusy(false); }
  }

  async function revoke(id: string) {
    setError(null);
    setRevokingId(id);
    try { await apiFetch(`/api/v1/projects/${projectId}/invitations/${id}/revoke`, { method: "POST" }); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not revoke this invitation."); }
    finally { setRevokingId(null); }
  }

  return (
    <section>
      <div className="section-heading"><div><p className="kicker">BRING YOUR PEOPLE IN</p><h2>Invitations</h2></div><button aria-label="Generate invitation code" className="primary" disabled={busy} onClick={() => void createInvite()}>{busy ? "Creating…" : "＋ Create invite"}</button></div>
      {oneTimeCode && (
        <p className="invite-code-banner" role="status">
          <strong>Copy this one-time code now:</strong> <code>{oneTimeCode}</code>
        </p>
      )}
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {loading ? <p className="muted">Loading invitations…</p> : items.length === 0 ? <p className="muted">No invitations yet. Create one to welcome a teammate.</p> : <ul className="invitation-list">
        {items.map((i) => (
          <li key={i.id}>
            <div><code>{i.code_prefix}…</code><span className={`status-badge status-${i.status === "active" ? "completed" : "blocked"}`}>{i.status}</span><small>Created {new Date(i.created_at).toLocaleDateString()}</small></div>
            {i.status === "active" && <button disabled={revokingId === i.id} onClick={() => void revoke(i.id)}>{revokingId === i.id ? "Revoking…" : "Revoke invite"}</button>}
          </li>
        ))}
      </ul>}
    </section>
  );
}
