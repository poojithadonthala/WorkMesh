import { useState } from "react";
import { ApiRequestError } from "../../api/client";

export type TaskMember = { user_id: string; full_name: string; email: string; role: string };
export type TaskCreatePayload = {
  title: string;
  description: string;
  assignee_id: string;
  status: "todo" | "in_progress" | "blocked" | "completed";
  priority: "low" | "medium" | "high";
};

type Props = {
  members: TaskMember[];
  onCreate: (payload: TaskCreatePayload) => Promise<void>;
};

export function TaskForm({ members, onCreate }: Props) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [status, setStatus] = useState<TaskCreatePayload["status"]>("todo");
  const [priority, setPriority] = useState<TaskCreatePayload["priority"]>("medium");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!assigneeId) {
      setError("Please select an assignee.");
      return;
    }
    setBusy(true);
    try {
      await onCreate({ title, description, assignee_id: assigneeId, status, priority });
      setTitle("");
      setDescription("");
      setStatus("todo");
      setPriority("medium");
    } catch (err: unknown) {
      if (err instanceof ApiRequestError) {
        const fieldMsg = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
        setError(fieldMsg ? `${err.message} (${fieldMsg})` : err.message);
      } else {
        setError(err instanceof Error ? err.message : "Failed to create task.");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h3>Create a task</h3>
      <form onSubmit={submit} style={{ display: "grid", gap: 8, maxWidth: 560 }}>
        <label>
          Task title <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · 1–200 characters</span>
          <input aria-label="Title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Add password reset to the login page" required minLength={1} maxLength={200} />
        </label>
        <label>
          Description <span className="field-hint">Optional · up to 5,000 characters</span>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            maxLength={5000}
            rows={3}
            placeholder="Explain what needs to be done and any important details."
          />
        </label>
        <label>
          Assignee <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span>
          <select value={assigneeId} onChange={(e) => setAssigneeId(e.target.value)} required>
            <option value="">Select member...</option>
            {members.map((m) => (
              <option key={m.user_id} value={m.user_id}>
                {m.full_name} ({m.email}) - {m.role}
              </option>
            ))}
          </select>
        </label>
        <label>
          Priority <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span>
          <select value={priority} onChange={(e) => setPriority(e.target.value as TaskCreatePayload["priority"])}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
        </label>
        <label>
          Status <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span>
          <select value={status} onChange={(e) => setStatus(e.target.value as TaskCreatePayload["status"])}>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="blocked">Blocked</option>
            <option value="completed">Completed</option>
          </select>
        </label>
        <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
        <button className="primary" type="submit" disabled={busy}>{busy ? "Creating..." : "Create task"}</button>
      </form>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
    </section>
  );
}
