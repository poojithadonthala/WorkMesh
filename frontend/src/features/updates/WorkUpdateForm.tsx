import { useState } from "react";
import { ApiRequestError, apiFetch } from "../../api/client";

export type UpdateStatus = "todo" | "in_progress" | "blocked" | "completed";
export type UpdatePriority = "low" | "medium" | "high";
export type EvidenceOut = {
  id: string;
  reference_url?: string | null;
  document_text?: string | null;
  verification_status: string;
};
export type WorkUpdateOut = {
  id: string;
  project_id: string;
  task_id: string;
  author: { id: string; full_name: string };
  completed_work: string;
  current_work: string;
  status: UpdateStatus;
  priority: UpdatePriority;
  blocker: string;
  next_step: string;
  evidence: EvidenceOut[];
  created_at: string;
  message?: string | null;
};

type Props = {
  taskId: string;
  onSubmitted: (update: WorkUpdateOut) => void;
};

const STATUS_OPTIONS: UpdateStatus[] = ["todo", "in_progress", "blocked", "completed"];
const PRIORITY_OPTIONS: UpdatePriority[] = ["low", "medium", "high"];

function errorText(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fields = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
    return fields ? `${err.message} (${fields})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

export function WorkUpdateForm({ taskId, onSubmitted }: Props) {
  const [completedWork, setCompletedWork] = useState("");
  const [currentWork, setCurrentWork] = useState("");
  const [status, setStatus] = useState<UpdateStatus>("in_progress");
  const [priority, setPriority] = useState<UpdatePriority>("medium");
  const [blocker, setBlocker] = useState("");
  const [nextStep, setNextStep] = useState("");
  const [referenceUrl, setReferenceUrl] = useState("");
  const [documentText, setDocumentText] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);

    const fields = [completedWork, currentWork, blocker, nextStep];
    if (fields.some((value) => !value.trim())) {
      setError("Completed work, current work, blocker and next step are required.");
      return;
    }
    if (fields.some((value) => value.trim().length > 5000)) {
      setError("Structured text fields must be at most 5000 characters.");
      return;
    }

    const url = referenceUrl.trim();
    if (url) {
      if (url.length > 2048) {
        setError("Reference URL must be at most 2048 characters.");
        return;
      }
      try {
        const parsed = new URL(url);
        if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
          throw new Error("invalid scheme");
        }
      } catch {
        setError("Reference URL must be a valid HTTP or HTTPS URL.");
        return;
      }
    }

    const text = documentText.trim();
    if (text.length > 50000) {
      setError("Document text must be at most 50000 characters.");
      return;
    }

    const evidence = url || text
      ? {
          ...(url ? { reference_url: url } : {}),
          ...(text ? { document_text: text } : {}),
        }
      : undefined;

    setBusy(true);
    try {
      const created = await apiFetch<WorkUpdateOut>(`/api/v1/tasks/${taskId}/updates`, {
        method: "POST",
        body: JSON.stringify({
          completed_work: completedWork.trim(),
          current_work: currentWork.trim(),
          status,
          priority,
          blocker: blocker.trim(),
          next_step: nextStep.trim(),
          ...(evidence ? { evidence } : {}),
        }),
      });
      onSubmitted(created);
      setNotice(created.message ?? "Work update saved.");
      setCompletedWork("");
      setCurrentWork("");
      setBlocker("");
      setNextStep("");
      setReferenceUrl("");
      setDocumentText("");
    } catch (err: unknown) {
      setError(errorText(err, "Failed to submit work update."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <h3>Submit work update</h3>
      <form onSubmit={submit} aria-label="Work update form" style={{ display: "grid", gap: 8, maxWidth: 640 }}>
        <label>
          Completed work <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · up to 5,000 characters</span>
          <textarea aria-label="Completed work" value={completedWork} onChange={(e) => setCompletedWork(e.target.value)} placeholder="What did you finish since the last update?" rows={3} maxLength={5000} required />
        </label>
        <label>
          Current work <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · up to 5,000 characters</span>
          <textarea aria-label="Current work" value={currentWork} onChange={(e) => setCurrentWork(e.target.value)} placeholder="What are you working on now?" rows={3} maxLength={5000} required />
        </label>
        <label>
          Status <span className="field-hint">Choose the current task status.</span>
          <select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value as UpdateStatus)}>
            {STATUS_OPTIONS.map((s) => <option key={s} value={s}>{s === "todo" ? "To Do" : s === "in_progress" ? "In Progress" : s === "blocked" ? "Blocked" : "Completed"}</option>)}
          </select>
        </label>
        <label>
          Priority <span className="field-hint">Choose the current priority.</span>
          <select aria-label="Priority" value={priority} onChange={(e) => setPriority(e.target.value as UpdatePriority)}>
            {PRIORITY_OPTIONS.map((p) => <option key={p} value={p}>{p[0].toUpperCase()+p.slice(1)}</option>)}
          </select>
        </label>
        <label>
          Blocker <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · enter “No blockers” if clear</span>
          <textarea aria-label="Blocker" value={blocker} onChange={(e) => setBlocker(e.target.value)} placeholder="What is slowing you down? If nothing, write “No blockers.”" rows={3} maxLength={5000} required />
        </label>
        <label>
          Next step <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · up to 5,000 characters</span>
          <textarea aria-label="Next step" value={nextStep} onChange={(e) => setNextStep(e.target.value)} placeholder="What will you do next?" rows={3} maxLength={5000} required />
        </label>
        <label>
          Evidence URL <span className="field-hint">Optional · HTTP/HTTPS only · up to 2,048 characters</span>
          <input aria-label="Reference URL" type="url" maxLength={2048} value={referenceUrl} onChange={(e) => setReferenceUrl(e.target.value)} placeholder="https://example.com/document-or-reference" />
        </label>
        <label>
          Evidence text <span className="field-hint">Optional · up to 50,000 characters</span>
          <textarea aria-label="Document text" value={documentText} onChange={(e) => setDocumentText(e.target.value)} placeholder="Paste a relevant excerpt or supporting note." maxLength={50000} rows={4} />
        </label>
        <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
        <button className="primary" type="submit" disabled={busy}>{busy ? "Saving update…" : "＋ Share task update"}</button>
      </form>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      {notice && <p style={{ color: "green" }}>{notice}</p>}
    </section>
  );
}
