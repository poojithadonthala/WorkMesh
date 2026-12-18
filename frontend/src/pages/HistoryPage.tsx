import { useEffect, useState } from "react";
import { ApiRequestError, apiFetch } from "../api/client";
import { PageMascot } from "../features/branding/PageMascot";
import { UpdateHistoryList, type HistoryItem } from "../features/updates/UpdateHistoryList";
import type { WorkUpdateOut } from "../features/updates/WorkUpdateForm";

type Props = {
  projectId: string;
  onBack: () => void;
  onProjectChange: (projectId: string) => void;
};

type Project = { id: string; name: string };
type Member = { user_id: string; full_name: string; email: string };
type Task = { id: string; title: string };

function errMsg(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fields = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
    return fields ? `${err.message} (${fields})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

export function HistoryPage({ projectId, onBack, onProjectChange }: Props) {
  const [projects, setProjects] = useState<Project[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [taskId, setTaskId] = useState("");
  const [memberId, setMemberId] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setTaskId("");
    setMemberId("");
  }, [projectId]);

  useEffect(() => {
    void apiFetch<{ items: Project[] }>("/api/v1/projects?limit=100&offset=0")
      .then((res) => setProjects(res.items || []))
      .catch((e: unknown) => setError(errMsg(e, "Failed to load projects.")));
  }, []);

  useEffect(() => {
    void load();
  }, [projectId, taskId, memberId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function load() {
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "100", offset: "0" });
      if (taskId) params.set("task_id", taskId);
      if (memberId) params.set("member_id", memberId);
      const [memberRes, taskRes, updateRes] = await Promise.all([
        apiFetch<{ items: Member[] }>(`/api/v1/projects/${projectId}/members?limit=100&offset=0`),
        apiFetch<{ items: Task[] }>(`/api/v1/projects/${projectId}/tasks?limit=100&offset=0`),
        apiFetch<{ items: WorkUpdateOut[] }>(`/api/v1/projects/${projectId}/updates?${params}`),
      ]);
      setMembers(memberRes.items || []);
      setTasks(taskRes.items || []);
      const titles = new Map((taskRes.items || []).map((t) => [t.id, t.title]));
      setItems((updateRes.items || []).map((u) => ({ ...u, task_title: titles.get(u.task_id) })));
    } catch (e: unknown) {
      setError(errMsg(e, "Failed to load history."));
    }
  }

  return (
    <main className="page-history">
      <div className="screen-heading"><div><p className="kicker">TEAM MOMENTUM</p><h1 aria-label="History">Project activity</h1><p className="muted">A shared timeline of progress, decisions, and blockers.</p></div><PageMascot theme="activity" label="WorkMesh activity guide"/><button className="back-button" onClick={onBack} aria-label="Back to overview"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>Overview</button></div>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      <section className="history-filters"><div className="section-heading"><div><p className="kicker">MAKE IT YOUR VIEW</p><h2>Filter updates</h2></div></div><div className="filter-grid">
        <label>
          Project
          <select
            aria-label="Project filter"
            value={projectId}
            onChange={(e) => onProjectChange(e.target.value)}
          >
            {projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </label>
        <label>
          Task
          <select aria-label="Task filter" value={taskId} onChange={(e) => setTaskId(e.target.value)}>
            <option value="">All tasks</option>
            {tasks.map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
          </select>
        </label>
        <label>
          Member
          <select aria-label="Member filter" value={memberId} onChange={(e) => setMemberId(e.target.value)}>
            <option value="">All members</option>
            {members.map((m) => (
              <option key={m.user_id} value={m.user_id}>
                {m.full_name} ({m.email})
              </option>
            ))}
          </select>
        </label>
      </div></section>
      <section className="history-timeline"><div className="section-heading"><div><p className="kicker">READ ONLY · APPEND-ONLY RECORD</p><h2>Recent work updates <span className="count-pill">{items.length}</span></h2></div></div><UpdateHistoryList items={items} /></section>
    </main>
  );
}
