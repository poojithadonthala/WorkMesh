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

const cardStyle = { border: "1px solid #ddd", padding: 12, borderRadius: 6, minWidth: 110 };

export function DashboardCards({ data }: Props) {
  const summary = data.task_summary;
  return (
    <div className="dashboard-grid">
      <section className="dashboard-summary" aria-label="Task summary">
        <h3>Task summary</h3>
        <div className="summary-grid">
          <div className="summary-tile total"><strong>Total tasks</strong><div>{summary.total}</div></div>
          <div className="summary-tile todo"><strong>To do</strong><div>{summary.todo}</div></div>
          <div className="summary-tile progress"><strong>In progress</strong><div>{summary.in_progress}</div></div>
          <div className="summary-tile blocked"><strong>Blocked</strong><div>{summary.blocked}</div></div>
          <div className="summary-tile completed"><strong>Completed</strong><div>{summary.completed}</div></div>
        </div>
      </section>

      <section className="dashboard-panel" aria-label="Blocked tasks">
        <h3>Blocked tasks</h3>
        {data.blocked_tasks.length === 0 ? <p>No blocked tasks.</p> : (
          <div style={{ display: "grid", gap: 8 }}>
            {data.blocked_tasks.map((t) => (
              <article key={t.id} style={cardStyle}>
                <strong>{t.title}</strong>
                <div>Assignee: {t.assignee} | Priority: {t.priority}</div>
                {t.latest_blocker_update ? (
                  <div>
                    Latest blocker: {t.latest_blocker_update.blocker}
                    {" "}<span style={{ color: "#666" }}>
                      ({t.latest_blocker_update.author.full_name}, {new Date(t.latest_blocker_update.created_at).toLocaleString()})
                    </span>
                  </div>
                ) : <div style={{ color: "#666" }}>No blocker update yet.</div>}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="dashboard-panel" aria-label="Recent activity">
        <h3>Recent activity</h3>
        {data.recent_activity.length === 0 ? <p>No recent activity.</p> : (
          <ul>
            {data.recent_activity.map((a, index) => (
              <li key={`${a.task.id}-${a.created_at}-${index}`}>
                {a.actor.full_name} · {a.type} · {a.task.title}
                {a.blocker ? ` · ${a.blocker}` : ""}
                {" "}<span style={{ color: "#666" }}>{new Date(a.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="dashboard-panel" aria-label="Recent updates">
        <h3>Recent updates</h3>
        {data.recent_updates.length === 0 ? <p>No updates yet.</p> : (
          <ul>
            {data.recent_updates.map((u) => (
              <li key={u.id}>
                <strong>{u.task_id}</strong> · {u.author.full_name} · {u.status} · {u.current_work}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
