import { useEffect, useRef, useState } from "react";
import { apiFetch } from "../api/client";
import { PageMascot } from "../features/branding/PageMascot";
import { InvitationsPanel } from "../features/projects/InvitationsPanel";

type Props = {
  projectId: string;
  onBack: () => void;
  onOpenTasks: () => void;
  onOpenHistory: () => void;
  onOpenDashboard: () => void;
  onOpenAssistant: () => void;
};
type Member = { id: string; full_name: string; email: string; designation: string | null; employee_id: string | null; role: string };
type ProjectDetail = { name: string; description: string; my_role: string };
type RequestItem = { id: string; status: string; requester?: { full_name: string } | null };

export function ProjectMembersPage({
  projectId,
  onBack,
  onOpenTasks: _onOpenTasks,
  onOpenHistory: _onOpenHistory,
  onOpenDashboard: _onOpenDashboard,
  onOpenAssistant: _onOpenAssistant,
}: Props) {
  const [members, setMembers] = useState<Member[]>([]);
  const [requests, setRequests] = useState<RequestItem[]>([]);
  const [myRole, setMyRole] = useState<string>("");
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busyRequestId, setBusyRequestId] = useState<string | null>(null);
  const [savingMember, setSavingMember] = useState(false);
  const [selectedMember, setSelectedMember] = useState<Member | null>(null);
  const profileDialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (selectedMember && profileDialog.current && !profileDialog.current.open) profileDialog.current.showModal();
  }, [selectedMember]);

  async function load() {
    setError(null);
    try {
      const detail = await apiFetch<ProjectDetail>(`/api/v1/projects/${projectId}`);
      setProject(detail);
      setMyRole(detail.my_role);
      const m = await apiFetch<{ items: Member[] }>(`/api/v1/projects/${projectId}/members?limit=50&offset=0`);
      setMembers(m.items || []);
      if (detail.my_role === "manager") {
        const r = await apiFetch<{ items: RequestItem[] }>(`/api/v1/projects/${projectId}/membership-requests?limit=50&offset=0`);
        setRequests(r.items || []);
      }
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Failed to load project";
      setError(msg);
    }
  }
  useEffect(() => { void load(); }, [projectId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function addMember(e: React.FormEvent) {
    e.preventDefault(); setError(null); setSavingMember(true);
    try {
      await apiFetch(`/api/v1/projects/${projectId}/members`, { method: "POST", body: JSON.stringify({ email, role: "employee" }) });
      setEmail(""); await load();
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Failed to add member";
      setError(msg);
    } finally { setSavingMember(false); }
  }
  async function decide(requestId: string, action: "approve" | "reject") {
    setError(null); setBusyRequestId(requestId);
    try { await apiFetch(`/api/v1/projects/${projectId}/membership-requests/${requestId}/${action}`, { method: "POST" }); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not update this request."); }
    finally { setBusyRequestId(null); }
  }

  return (
    <main className="page-project-members">
      <div className="project-detail-hero">
        <div>
          <p className="kicker">PROJECT SPACE ? {myRole || "member"}</p>
          <h1>{project?.name || "Project members"}</h1>
          <p>{project?.description || "Bring your team together and keep the work moving."}</p>
        </div>
        <PageMascot theme="team" label="WorkMesh team guide" />
        <button className="back-button" onClick={_onOpenDashboard} aria-label="Back to overview">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>
          Overview
        </button>
      </div>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      <p className="project-role-note">My role: <strong>{myRole || "..."}</strong></p>
      <section className="members-section">
        <div className="section-heading"><div><p className="kicker">THE PEOPLE BEHIND THE WORK</p><h2>Project members <span className="count-pill">{members.length}</span></h2></div></div>
        <div className="member-grid">
        {members.map((m, i) => (
          <article className="member-card" key={m.id}>
            <div className={`member-avatar avatar-${i % 4}`}>{m.full_name.split(/\s+/).map((part) => part[0]).slice(0, 2).join("").toUpperCase()}</div>
            <div className="member-card-copy">
              <strong>{m.full_name}</strong>
              <span className="member-designation">{m.designation || "Designation not shared"}</span>
              <button type="button" className="member-email" onClick={() => setSelectedMember(m)} aria-label={`View ${m.full_name}'s profile`}>{m.email}</button>
              <span className="member-id-line">User ID: {m.employee_id || "Not shared"}</span>
            </div>
            <span className={`role-badge-inline ${m.role}`}>{m.role === "manager" ? "Project manager" : "Project member"}</span>
          </article>
        ))}
      </div>
      </section>
      <dialog ref={profileDialog} className="profile-dialog" aria-labelledby="member-profile-title" onClose={() => setSelectedMember(null)}>
        {selectedMember && <><button type="button" className="profile-dialog-close icon-button" aria-label="Close member profile" onClick={() => profileDialog.current?.close()}>×</button><PageMascot theme="team" label="WorkMesh team guide"/><p className="kicker">PROJECT MEMBER</p><h2 id="member-profile-title">{selectedMember.full_name}</h2><p className="muted">{selectedMember.role === "manager" ? "Project manager" : "Project member"}</p><dl><div><dt>Company designation</dt><dd>{selectedMember.designation || "Not shared yet"}</dd></div><div><dt>User ID / Employee ID</dt><dd>{selectedMember.employee_id || "Not shared yet"}</dd></div><div><dt>Email</dt><dd><a href={`mailto:${selectedMember.email}`}>{selectedMember.email}</a></dd></div><div><dt>Project access</dt><dd>{selectedMember.role === "manager" ? "Manager" : "Employee"}</dd></div></dl></>}
      </dialog>
      {myRole === "manager" && (
        <>
          <section className="add-member-panel glass-panel">
            <h3>Add a team member</h3>
            <p className="muted">Add an existing WorkMesh account by email address.</p>
            <form onSubmit={addMember} className="add-member-form">
              <label>Email address <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span><input type="email" placeholder="name@example.com" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
              <button className="primary" type="submit" disabled={savingMember}>{savingMember ? "Adding…" : "Add member"}</button>
            </form>
          </section>
          <InvitationsPanel projectId={projectId} />
          <section className="requests-panel">
            <h3>Membership requests</h3>
            <ul className="request-list">
              {requests.length === 0 ? <li className="muted">No membership requests right now.</li> : requests.map((r) => (
                <li key={r.id} className="request-row">
                  <span>{(r.requester?.full_name || "User")} - {r.status}</span>
                    {r.status === "pending" && (
                    <span className="request-actions">
                      <button disabled={busyRequestId === r.id} onClick={() => void decide(r.id, "approve")}>{busyRequestId === r.id ? "Saving…" : "Approve"}</button>
                      <button disabled={busyRequestId === r.id} onClick={() => void decide(r.id, "reject")}>Reject</button>
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </main>
  );
}
