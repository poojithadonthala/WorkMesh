import { useEffect, useState } from "react";
import { apiFetch, ApiRequestError } from "../../api/client";
import type { WorkUpdateOut } from "./WorkUpdateForm";

export type HistoryItem = WorkUpdateOut & { task_title?: string };

type Comment = {
  id: string;
  work_update_id: string;
  project_id: string;
  author: { id: string; full_name: string };
  body: string;
  created_at: string;
};

type Props = { items: HistoryItem[] };

function CommentsSection({ updateId }: { updateId: string }) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [body, setBody] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadComments() {
    setError(null);
    try {
      const result = await apiFetch<Comment[]>(
      `/api/v1/updates/${updateId}/comments?limit=100&offset=0`
       );
      setComments(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load comments.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadComments();
  }, [updateId]);

  async function submitComment(e: React.FormEvent) {
    e.preventDefault();
    const text = body.trim();
    if (!text || sending) return;

    setSending(true);
    setError(null);

    try {
      const created = await apiFetch<Comment>(
        `/api/v1/updates/${updateId}/comments`,
        {
          method: "POST",
          body: JSON.stringify({ body: text }),
        }
      );
      setComments((previous) => [...previous, created]);
      setBody("");
    } catch (e) {
      setError(
        e instanceof ApiRequestError
          ? e.message
          : "Failed to post comment."
      );
    } finally {
      setSending(false);
    }
  }

  return (
    <section
      aria-label="Update comments"
      style={{
        marginTop: 14,
        paddingTop: 12,
        borderTop: "1px solid #ddd",
        display: "grid",
        gap: 10,
      }}
    >
      <strong>Discussion ({comments.length})</strong>

      {loading && <p>Loading comments…</p>}

      {!loading && comments.length === 0 && (
        <p style={{ color: "#666" }}>No comments yet. Start the discussion.</p>
      )}

      {comments.map((comment) => (
        <div
          key={comment.id}
          className="comment-card"
        >
          <div className="update-meta">
            <strong>{comment.author.full_name}</strong>
            {" · "}
            {new Date(comment.created_at).toLocaleString()}
          </div>
          <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>{comment.body}</p>
        </div>
      ))}

      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}

      <form onSubmit={submitComment} style={{ display: "grid", gap: 8 }}>
        <label>
          Add a comment
          <textarea
            aria-label="Add a comment"
            value={body}
            onChange={(e) => setBody(e.target.value)}
            placeholder="Share feedback, ask a question, or offer help…"
            maxLength={2000}
            required
            rows={3}
            style={{ width: "100%", boxSizing: "border-box" }}
          />
        </label>
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <small>{body.length}/2000 characters</small>
          <button type="submit" disabled={sending || !body.trim()}>
            {sending ? "Posting…" : "Post comment"}
          </button>
        </div>
      </form>
    </section>
  );
}

export function UpdateHistoryList({ items }: Props) {
  if (items.length === 0) {
    return <p>No updates match the selected filters.</p>;
  }

  return (
    <div aria-label="Work update history list" className="task-updates-list">
      {items.map((u) => (
        <article
          key={u.id}
          className="update-card"
        >
          <div className="update-meta">
            {u.author.full_name} · {new Date(u.created_at).toLocaleString()}
            {u.task_title ? ` · ${u.task_title}` : ""}
          </div>

          <div>
            Status: <strong>{u.status}</strong> | Priority: <strong>{u.priority}</strong>
          </div>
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
                {e.reference_url && (
                  <a href={e.reference_url} target="_blank" rel="noopener noreferrer">
                    {e.reference_url}
                  </a>
                )}
                {e.reference_url && e.document_text ? " · " : ""}
                {e.document_text && <span>{e.document_text}</span>}{" "}
                <em>({e.verification_status})</em>
              </div>
            ))
          )}

          <CommentsSection updateId={u.id} />
        </article>
      ))}
    </div>
  );
}
