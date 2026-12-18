import { useEffect, useMemo, useState } from "react";
import { ApiRequestError, apiFetch } from "../api/client";
import { PageMascot } from "../features/branding/PageMascot";
import { TaskForm, type TaskCreatePayload, type TaskMember } from "../features/tasks/TaskForm";

type Props = { projectId: string; onBack: () => void; onOpenTask: (taskId: string) => void };

type ProjectDetail = { id: string; name: string; my_role: "manager" | "employee" };
type Member = { user_id: string; full_name: string; email: string; role: "manager" | "employee" };
type Task = {
  id: string;
  project_id: string;
  title: string;
  description: string;
  assignee_id: string;
  status: "todo" | "in_progress" | "blocked" | "completed";
  priority: "low" | "medium" | "high";
  created_by: string;
  created_at: string;
  updated_at: string;
};
const STATUS_OPTIONS: Task["status"][] = ["todo", "in_progress", "blocked", "completed"];
const PRIORITY_OPTIONS: Task["priority"][] = ["low", "medium", "high"];
const statusLabel: Record<Task["status"], string> = { todo: "To Do", in_progress: "In Progress", blocked: "Blocked", completed: "Completed" };

function errMsg(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fieldMsg = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
    return fieldMsg ? `${err.message} (${fieldMsg})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

export function TasksPage({ projectId, onBack, onOpenTask }: Props) {
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [members, setMembers] = useState<Member[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [meId, setMeId] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyTaskId, setBusyTaskId] = useState<string | null>(null);
  const [assigneeDrafts, setAssigneeDrafts] = useState<Record<string, string>>({});

  const membersById = useMemo(() => {
    const map = new Map<string, Member>();
    for (const m of members) map.set(m.user_id, m);
    return map;
  }, [members]);

  async function load() {
    setError(null);
    const [me, proj, mem, taskList] = await Promise.all([
      apiFetch<{ id: string }>(`/api/v1/auth/me`),
      apiFetch<ProjectDetail>(`/api/v1/projects/${projectId}`),
      apiFetch<{ items: Member[] }>(`/api/v1/projects/${projectId}/members?limit=100&offset=0`),
      apiFetch<{ items: Task[] }>(`/api/v1/projects/${projectId}/tasks?limit=100&offset=0`),
    ]);
    setMeId(me.id);
    setProject(proj);
    setMembers(mem.items || []);
    setTasks(taskList.items || []);
  }

  useEffect(() => {
    void load().catch((e: unknown) => setError(errMsg(e, "Failed to load tasks.")));
  }, [projectId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function createTask(payload: TaskCreatePayload) {
    setError(null);
    setNotice(null);
    await apiFetch<Task>(`/api/v1/projects/${projectId}/tasks`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setNotice("Task created.");
    await load();
  }

  async function patchTask(taskId: string, patch: Partial<Pick<Task, "status" | "priority" | "assignee_id">>) {
    setBusyTaskId(taskId);
    setError(null);
    setNotice(null);
    try {
      await apiFetch<Task>(`/api/v1/tasks/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      setNotice("Task updated.");
      await load();
    } catch (e: unknown) {
      setError(errMsg(e, "Failed to update task."));
    } finally {
      setBusyTaskId(null);
    }
  }

  const isManager = project?.my_role === "manager";

  return (
    <main className="page-tasks">
      <div className="screen-heading"><div><p className="kicker">PROJECT WORK</p><h1 aria-label={project ? `Tasks - ${project.name}` : "Tasks"}>{project ? project.name : "Tasks"}</h1><p className="muted">Plan, assign, and move work forward together.</p></div><PageMascot theme="tasks" label="WorkMesh task guide"/><button className="back-button" onClick={onBack} aria-label="Back to overview"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>Overview</button></div>
      <p>
        My role: <strong>{project?.my_role || "..."}</strong>
      </p>
      {notice && <p style={{ color: "green" }}>{notice}</p>}
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}

      {isManager && <TaskForm members={members as TaskMember[]} onCreate={createTask} />}

      <section className="tasks-section">
        <div className="section-heading"><div><p className="kicker">THE BOARD</p><h2>Project tasks <span className="count-pill">{tasks.length}</span></h2></div></div>
        {tasks.length === 0 ? <div className="empty-state"><strong>Nothing on the board yet</strong><p>When your team adds tasks, they’ll appear here with owners, priorities, and clear next steps.</p></div> : (
          <div className="tasks-list">
            {tasks.map((t) => {
              const assignee = membersById.get(t.assignee_id);
              const isAssignee = t.assignee_id === meId;
              const canEditStatus = isManager || isAssignee;
              const draftAssignee = assigneeDrafts[t.id] ?? t.assignee_id;
              return (
                <article key={t.id} className="task-card">
                  <div className="task-card-heading">
                    <div className="task-card-copy">
                      <h3>{t.title}</h3>
                      <p>{t.description || <em>No description</em>}</p>
                      <div className="task-assignee-line">
                        <span className="task-assignee-avatar">{assignee?.full_name.slice(0,1).toUpperCase() || "?"}</span>Assigned to {assignee ? assignee.full_name : "Unavailable member"}
                      </div>
                      <div className="task-badges">
                        <span className={`status-badge status-${t.status}`}>{statusLabel[t.status]}</span><span className={`priority-badge priority-${t.priority}`}>{t.priority} priority</span>
                      </div>
                    </div>
                    <div className="task-card-actions">
                      <button className="secondary-action" onClick={() => onOpenTask(t.id)}>View details</button>
                    </div>
                  </div>

                  <div className="task-card-controls">
                    <label>
                      Status
                      <select
                        aria-label={`Status for ${t.title}`}
                        value={t.status}
                        disabled={!canEditStatus || busyTaskId === t.id}
                        onChange={(e) => void patchTask(t.id, { status: e.target.value as Task["status"] })}
                      >
                        {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{statusLabel[s]}</option>)}
                      </select>
                    </label>

                    <label>
                      Priority
                      <select
                        aria-label={`Priority for ${t.title}`}
                        value={t.priority}
                        disabled={!isManager || busyTaskId === t.id}
                        onChange={(e) => void patchTask(t.id, { priority: e.target.value as Task["priority"] })}
                      >
                        {PRIORITY_OPTIONS.map((p) => <option key={p} value={p}>{p[0].toUpperCase()+p.slice(1)}</option>)}
                      </select>
                    </label>

                    {isManager && (
                      <label>
                        Reassign
                        <select
                          aria-label={`Assignee for ${t.title}`}
                          value={draftAssignee}
                          disabled={busyTaskId === t.id}
                          onChange={(e) => setAssigneeDrafts((prev) => ({ ...prev, [t.id]: e.target.value }))}
                        >
                          {members.map((m) => (
                            <option key={m.user_id} value={m.user_id}>
                              {m.full_name} ({m.email})
                            </option>
                          ))}
                        </select>
                      </label>
                    )}
                    {isManager && (
                      <button
                        disabled={busyTaskId === t.id || draftAssignee === t.assignee_id}
                        onClick={() => void patchTask(t.id, { assignee_id: draftAssignee })}
                      >
                        Save assignee
                      </button>
                    )}
                    {!isManager && !isAssignee && (
                      <span className="permission-note">Read-only: this task is assigned to another member.</span>
                    )}
                    {!isManager && isAssignee && (
                      <span className="permission-note">You can update this task’s status.</span>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}
