import { useEffect, useState } from "react";
import { ApiRequestError, apiFetch } from "../api/client";
import { PageMascot } from "../features/branding/PageMascot";
import {
  WorkUpdateForm,
  type UpdatePriority,
  type UpdateStatus,
  type WorkUpdateOut,
} from "../features/updates/WorkUpdateForm";

type Props = { taskId: string; onBack: () => void };

type TaskDetail = {
  id: string;
  project_id: string;
  title: string;
  description: string;
  assignee_id: string;
  status: UpdateStatus;
  priority: UpdatePriority;
  assignee: { id: string; full_name: string; email: string };
  project: { id: string; name: string };
};

function errMsg(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fields = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
    return fields ? `${err.message} (${fields})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

export function TaskDetailPage({ taskId, onBack }: Props) {
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [meId, setMeId] = useState<string>("");
  const [updates, setUpdates] = useState<WorkUpdateOut[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setError(null);
    setLoading(true);
    try {
      const [me, detail, history] = await Promise.all([
        apiFetch<{ id: string }>("/api/v1/auth/me"),
        apiFetch<TaskDetail>(`/api/v1/tasks/${taskId}`),
        apiFetch<{ items: WorkUpdateOut[] }>(`/api/v1/tasks/${taskId}/updates?limit=100&offset=0`),
      ]);
      setMeId(me.id);
      setTask(detail);
      setUpdates(history.items || []);
    } catch (e: unknown) {
      setError(errMsg(e, "Failed to load task detail."));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
  }, [taskId]); // eslint-disable-line react-hooks/exhaustive-deps

  const canSubmit = Boolean(meId && task && task.assignee_id === meId);

  return (
    <main className="page-task-detail">
      <div className="screen-heading"><div><p className="kicker">TASK DETAILS</p><h1 aria-label={task ? `Task - ${task.title}` : "Task details"}>{task?.title || "Task details"}</h1><p className="muted">{task?.project.name || "Your project"}</p></div><PageMascot theme="details" label="WorkMesh task details guide"/><button className="back-button" onClick={onBack} aria-label="Back to tasks"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>Tasks</button></div>
      {loading && <p>Loading...</p>}
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}

      {task && (
        <section className="task-overview-panel">
          <p><strong>Project:</strong> {task.project.name}</p>
          <p><strong>Description:</strong> {task.description || <em>No description</em>}</p>
          <p><strong>Assignee:</strong> {task.assignee.full_name} ({task.assignee.email})</p>
          <p><strong>Status:</strong> {task.status} | <strong>Priority:</strong> {task.priority}</p>
        </section>
      )}

      {task && !canSubmit && (
        <p style={{ color: "#555" }}>Only the current assignee can submit work updates.</p>
      )}
      {canSubmit && (
        <WorkUpdateForm
          taskId={taskId}
          onSubmitted={(update) => setUpdates((prev) => [update, ...prev])}
        />
      )}

      <section className="update-history-section">
        <div className="section-heading"><div><p className="kicker">PROGRESS LOG</p><h2 aria-label="Work update history">Task updates</h2></div></div>
        {updates.length === 0 ? <p>No updates yet.</p> : (
          <div className="task-updates-list">
            {updates.map((u) => (
              <article key={u.id} className="update-card">
                <div className="update-meta">
                  {u.author.full_name} · {new Date(u.created_at).toLocaleString()}
                </div>
                <div>Status: <strong>{u.status}</strong> | Priority: <strong>{u.priority}</strong></div>
                <div><strong>Completed work:</strong> {u.completed_work}</div>
                <div><strong>Current work:</strong> {u.current_work}</div>
                <div><strong>Blocker:</strong> {u.blocker}</div>
                <div><strong>Next step:</strong> {u.next_step}</div>
                {u.evidence.length === 0 ? (
                  <div className="evidence-empty">No evidence supplied.</div>
                ) : (
                  u.evidence.map((e) => (
                    <div key={e.id}>
                      <strong>Evidence:</strong>{" "}
                      {e.reference_url && <a href={e.reference_url}>{e.reference_url}</a>}
                      {e.reference_url && e.document_text ? " · " : ""}
                      {e.document_text && <span>{e.document_text}</span>}{" "}
                      <em>({e.verification_status})</em>
                    </div>
                  ))
                )}
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
