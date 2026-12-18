import type { WorkUpdateOut } from "../updates/WorkUpdateForm";

export type DashboardData = {
  project: { id: string; name: string };
  task_summary: {
    total: number;
    todo: number;
    in_progress: number;
    blocked: number;
    completed: number;
  };
  blocked_tasks: {
    id: string;
    title: string;
    assignee: string;
    priority: "low" | "medium" | "high";
    latest_blocker_update: {
      blocker: string;
      created_at: string;
      author: { id: string; full_name: string };
    } | null;
  }[];
  recent_activity: {
    type: string;
    actor: { id: string; full_name: string };
    task: { id: string; title: string };
    created_at: string;
    blocker?: string | null;
  }[];
  recent_updates: WorkUpdateOut[];
};

type Props = { data: DashboardData };

export function DashboardCards({ data }: Props) {
  const summary = data.task_summary;
  return (
    <div className="dashboard-grid">
      <section className="dashboard-summary" aria-label="Task summary">
        <h3>Task summary</h3>
        <div className="summary-grid">
          <div className="summary-tile total"><span>Total tasks</span><strong>{summary.total}</strong></div>
          <div className="summary-tile todo"><span>To do</span><strong>{summary.todo}</strong></div>
          <div className="summary-tile progress"><span>In progress</span><strong>{summary.in_progress}</strong></div>
          <div className="summary-tile blocked"><span>Blocked</span><strong>{summary.blocked}</strong></div>
          <div className="summary-tile completed"><span>Completed</span><strong>{summary.completed}</strong></div>
        </div>
      </section>

      <section className="dashboard-panel" aria-label="Blocked tasks">
        <h3>Blocked tasks</h3>
        {data.blocked_tasks.length === 0 ? <p className="muted">No blocked tasks.</p> : (
          <div className="dashboard-list">
            {data.blocked_tasks.map((t) => (
              <article key={t.id} className="dashboard-list-item dashboard-list-item-block">
                <div className="dashboard-list-main">
                  <strong>{t.title}</strong>
                  <div className="dashboard-list-sub">Assignee: {t.assignee} · Priority: {t.priority}</div>
                  {t.latest_blocker_update ? (
                    <div className="dashboard-list-sub">Latest blocker: {t.latest_blocker_update.blocker}</div>
                  ) : <div className="dashboard-list-sub">No blocker update yet.</div>}
                </div>
                {t.latest_blocker_update && <span className="dashboard-list-meta">{t.latest_blocker_update.author.full_name} · {new Date(t.latest_blocker_update.created_at).toLocaleString()}</span>}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="dashboard-panel" aria-label="Recent activity">
        <h3>Recent activity</h3>
        {data.recent_activity.length === 0 ? <p className="muted">No recent activity.</p> : (
          <ul className="dashboard-list">
            {data.recent_activity.map((a, index) => (
              <li key={`${a.task.id}-${a.created_at}-${index}`} className="dashboard-list-item">
                <span className="dashboard-list-main">{a.actor.full_name} · {a.type} · {a.task.title}{a.blocker ? ` — ${a.blocker}` : ""}</span>
                <span className="dashboard-list-meta">{new Date(a.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="dashboard-panel" aria-label="Recent updates">
        <h3>Recent updates</h3>
        {data.recent_updates.length === 0 ? <p className="muted">No updates yet.</p> : (
          <ul className="dashboard-list">
            {data.recent_updates.map((u) => (
              <li key={u.id} className="dashboard-list-item">
                <span className="dashboard-list-main"><strong>{u.author.full_name}</strong> · <span className={`status-pill ${u.status}`}>{u.status.replace("_", " ")}</span> · {u.current_work}</span>
                <span className="dashboard-list-meta">{new Date(u.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
