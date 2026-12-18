import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { PageMascot } from "../features/branding/PageMascot";
import { JoinProjectForm } from "../features/projects/JoinProjectForm";

type Project = { id: string; name: string; description: string; my_role: "manager" | "employee"; members: { id: string; full_name: string; role: string }[]; taskTotal: number | null; latestActivity: string | null };
type MyRequest = { id: string; project_id: string; project_name?: string | null; status: string; requested_at: string };

type Props = { onOpenProject: (id: string) => void };

export function ProjectsPage({ onOpenProject }: Props) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [requests, setRequests] = useState<MyRequest[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const p = await apiFetch<{ items: Omit<Project, "members" | "taskTotal" | "latestActivity">[] }>("/api/v1/projects?limit=20&offset=0");
      const withMembers = await Promise.all(p.items.map(async (project) => {
        const [membersResult, dashboard] = await Promise.all([
          apiFetch<{ items: Project["members"] }>(`/api/v1/projects/${project.id}/members?limit=100&offset=0`).catch(() => ({ items: [] })),
          apiFetch<{ task_summary: { total: number }; recent_activity: { created_at: string }[] }>(`/api/v1/projects/${project.id}/dashboard`).catch(() => null),
        ]);
        return { ...project, members: membersResult.items || [], taskTotal: dashboard?.task_summary.total ?? null, latestActivity: dashboard?.recent_activity[0]?.created_at ?? null };
      }));
      setProjects(withMembers);
      const r = await apiFetch<{ items: MyRequest[] }>("/api/v1/me/membership-requests?limit=20&offset=0");
      setRequests(r.items);
    } finally { setLoading(false); }
  }
  useEffect(() => {
    void load().catch((e: unknown) => {
      const msg = e instanceof Error ? e.message : "Failed to load";
      setError(msg);
    });
  }, []);

  async function createProject(e: React.FormEvent) {
    e.preventDefault(); setError(null); setSuccess(null); setSaving(true);
    try {
      const created = await apiFetch<{ id: string }>("/api/v1/projects", { method: "POST", body: JSON.stringify({ name, description }) });
      setName(""); setDescription(""); await load(); setSuccess("Your project is ready. Let’s make great work happen.");
      onOpenProject(created.id);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to create project";
      setError(msg);
    } finally { setSaving(false); }
  }

  return (
    <main className="projects-page">
      <div className="projects-hero"><div className="hero-copy"><p className="kicker">YOUR WORKSPACE</p><h1>Good things happen<br/><span>when teams connect.</span></h1><p>Bring your people, projects, and progress together in one calm place to work.</p></div><div className="hero-art" aria-hidden="true"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="hero-core"><PageMascot theme="projects" label="WorkMesh project guide"/></div><i className="hero-dot dot-one"/><i className="hero-dot dot-two"/><i className="hero-dot dot-three"/></div><div className="hero-caption"><strong>One workspace.</strong><span>All your team’s momentum.</span></div></div>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {success && <p className="success-banner" role="status">✓ {success}</p>}
      <div className="project-actions-grid">
        <section className="action-panel create-panel"><div className="action-icon create-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></div><div className="action-heading"><div><p className="kicker">START SOMETHING NEW</p><h2>Create a project</h2></div><p>Give your team a clear space to plan and make progress.</p></div>
          <form onSubmit={createProject} className="create-project-form">
          <label>Project name <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required ? 1?120 characters</span><input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Customer Support Platform" required minLength={1} maxLength={120} /></label>
          <label>Project description <span className="field-hint">Optional ? up to 2,000 characters</span><textarea value={description} onChange={(e) => setDescription(e.target.value)} placeholder="What should the team accomplish together?" maxLength={2000} rows={3} /></label>
          <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
          <button className="primary large-action" type="submit" disabled={saving}>{saving ? <><span className="spinner"/> Creating your space…</> : <><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg> Create project</>}</button>
        </form>
        </section>
        <JoinProjectForm className="action-panel join-panel" onSubmitted={() => void load()} />
      </div>
      <section className="projects-section">
        <div className="section-heading"><div><p className="kicker">BUILT TOGETHER</p><h2>Your projects <span className="count-pill">{projects.length}</span></h2><p>Every team effort, all in one view.</p></div><button className="refresh-button" onClick={() => void load()} disabled={loading} aria-label="Refresh projects"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5M5.6 9a7 7 0 0 1 11.6-2L20 12M4 12l2.8 5a7 7 0 0 0 11.6-2"/></svg>{loading ? "Refreshing…" : "Refresh"}</button></div>
        {loading ? <div className="project-grid loading-grid" aria-label="Loading projects">{[0,1,2].map((i)=><div key={i} className="project-skeleton"><i/><i/><i/></div>)}</div> : projects.length === 0 ? <div className="empty-state"><span className="empty-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7.5A2.5 2.5 0 0 1 6.5 5h11A2.5 2.5 0 0 1 20 7.5v9a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 16.5zM8 5V3m8 2V3M4 10h16"/></svg></span><strong>Your next big thing starts here</strong><p>Create a project or join your team with an invitation code. Your workspace will grow from there.</p></div> : <div className="project-grid">
          {projects.map((p) => (
            <article key={p.id} className="project-card"><div className={`project-card-art art-${Math.abs(p.name.length)%4}`}><div className="art-shape shape-a"/><div className="art-shape shape-b"/><span className="project-monogram">{p.name.trim().slice(0,1).toUpperCase()}</span><span className={`role-badge ${p.my_role}`}>{p.my_role === "manager" ? "Manager" : "Member"}</span></div><div className="project-card-body"><h3>{p.name}</h3><p className="project-description">{p.description || "A shared space for your team to organize work and move forward."}</p><div className="project-card-meta"><div className="member-stack" aria-label={`${p.members.length} project members`}>{p.members.slice(0,4).map((m,index)=><span key={m.id} className={`member-avatar avatar-${index}`} title={m.full_name}>{m.full_name.split(/\s+/).map((part)=>part[0]).slice(0,2).join("").toUpperCase()}</span>)}{p.members.length>4&&<span className="member-overflow">+{p.members.length-4}</span>}{p.members.length===0&&<span className="member-empty">No members yet</span>}</div><span className="member-count"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20m6.5-9a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Zm5.5-6.7a3.5 3.5 0 0 1 0 6.8M17 14.5a4 4 0 0 1 4 4V20"/></svg>{p.members.length} {p.members.length===1?"member":"members"}</span></div><div className="project-activity-line"><span className={p.latestActivity ? "activity-indicator active" : "activity-indicator"}/>{p.latestActivity ? <>Last update <time dateTime={p.latestActivity}>{new Date(p.latestActivity).toLocaleDateString(undefined,{month:"short",day:"numeric"})}</time></> : "No recent activity"}<span className="task-count">{p.taskTotal === null ? "" : `${p.taskTotal} ${p.taskTotal===1?"task":"tasks"}`}</span></div><button className="open-project" onClick={() => onOpenProject(p.id)}>Open project <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg></button></div></article>
          ))}
        </div>}
      </section>
      {requests.length > 0 && <section className="requests-panel">
        <div className="section-heading"><div><p className="kicker">KEEPING YOU POSTED</p><h2>Membership requests</h2></div></div>
        {requests.length === 0 ? <p className="muted">No membership requests yet.</p> : <ul>
          {requests.map((r) => (
            <li key={r.id}>{r.project_name || r.project_id} — <strong>{r.status}</strong></li>
          ))}
        </ul>}
      </section>}
    </main>
  );
}
