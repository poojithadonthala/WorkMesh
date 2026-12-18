
import { useState } from "react";
import { ApiRequestError, apiFetch } from "../api/client";
import { Meshling } from "../features/branding/Meshling";

type Citation = {
  index: number;
  source_type?: string;
  source_id?: string;
  title?: string;
  created_at?: string;
};

type AskResponse = {
  answer: string;
  citations: Citation[];
  grounded: boolean;
  project_id?: string;
  note?: string;
};

type Props = {
  projectId: string;
  onBack: () => void;
};

function errMsg(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fields = err.fieldErrors
      .map((f) => `${f.field}: ${f.message}`)
      .join("; ");
    return fields ? `${err.message} (${fields})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

function cleanMarkdown(text: string): string {
  return (text || "")
    .replace(/\\([*#_`])/g, "$1")
    .replace(/\r\n/g, "\n")
    .trim();
}

function removeModelSourcesSection(text: string): string {
  return text
    .replace(/\n#{1,4}\s*Sources\s*\n[\s\S]*$/i, "")
    .replace(/\n\*\*Sources:?\*\*\s*\n[\s\S]*$/i, "")
    .trim();
}

function renderInline(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[[0-9]+\])/g);

  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }

    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={index}>{part.slice(1, -1)}</code>;
    }

    if (/^\[[0-9]+\]$/.test(part)) {
      return (
        <sup key={index} style={{ color: "var(--wm-primary)", fontWeight: 600 }}>
          {part}
        </sup>
      );
    }

    return part;
  });
}

function MarkdownAnswer({ text }: { text: string }) {
  const cleaned = removeModelSourcesSection(cleanMarkdown(text));
  const lines = cleaned.split("\n");
  const blocks: React.ReactNode[] = [];
  let paragraph: string[] = [];
  let listItems: string[] = [];

  function flushParagraph() {
    if (paragraph.length) {
      blocks.push(
        <p key={`p-${blocks.length}`} style={{ margin: "0 0 12px" }}>
          {renderInline(paragraph.join(" "))}
        </p>,
      );
      paragraph = [];
    }
  }

  function flushList() {
    if (listItems.length) {
      blocks.push(
        <ul
          key={`ul-${blocks.length}`}
          style={{ margin: "0 0 12px", paddingLeft: 24 }}
        >
          {listItems.map((item, index) => (
            <li key={index} style={{ marginBottom: 6 }}>
              {renderInline(item)}
            </li>
          ))}
        </ul>,
      );
      listItems = [];
    }
  }

  lines.forEach((rawLine) => {
    const line = rawLine.trim();

    if (!line) {
      flushParagraph();
      flushList();
      return;
    }

    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();

      const content = renderInline(heading[2]);
      const style = { margin: "12px 0 8px" };

      if (heading[1].length === 1) {
        blocks.push(<h3 key={`h-${blocks.length}`} style={style}>{content}</h3>);
      } else if (heading[1].length === 2) {
        blocks.push(<h4 key={`h-${blocks.length}`} style={style}>{content}</h4>);
      } else {
        blocks.push(<h5 key={`h-${blocks.length}`} style={style}>{content}</h5>);
      }
      return;
    }

    const bullet = line.match(/^(?:[-*]|\u2022)\s+(.+)$/);
    if (bullet) {
      flushParagraph();
      listItems.push(bullet[1]);
      return;
    }

    const numbered = line.match(/^\d+[.)]\s+(.+)$/);
    if (numbered) {
      flushParagraph();
      listItems.push(numbered[1]);
      return;
    }

    flushList();
    paragraph.push(line);
  });

  flushParagraph();
  flushList();

  return <div style={{ lineHeight: 1.65 }}>{blocks}</div>;
}

export function MeshAssistantPage({ projectId, onBack }: Props) {
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AskResponse | null>(null);

  async function ask() {
    setError(null);
    setResult(null);

    const q = question.trim();

    if (!q) {
      setError("Enter a question about this project.");
      return;
    }

    setBusy(true);

    try {
      const res = await apiFetch<AskResponse>(
        `/api/v1/projects/${projectId}/knowledge/ask`,
        {
          method: "POST",
          body: JSON.stringify({ question: q }),
        },
      );
      setResult(res);
    } catch (e: unknown) {
      setError(errMsg(e, "Mesh Assistant is unavailable right now."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page-wrap page-assistant">
      <section className="assistant-hero">
        <div className="assistant-mark"><Meshling className="meshling-svg"/></div><div><p className="kicker">GROUNDED IN YOUR PROJECT</p><h1>Knowledge Assistant</h1>
        <p className="muted" style={{ margin: 0 }}>
          Ask questions, summarize project progress, and explore approved
          project knowledge. Answers are grounded in authorized evidence.
          AI suggestions require human review.
        </p>
        </div><button className="back-button" onClick={onBack} aria-label="Back to overview"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18 9 12l6-6"/></svg>Overview</button>
      </section>

      {!result && !busy && <section className="assistant-welcome"><span className="welcome-spark">✧</span><h2>Your project, understood.</h2><p>Ask about the work your team has shared. I’ll connect the answer to project evidence and show where it came from.</p><div className="suggested-prompts"><button onClick={() => setQuestion("What is the current project progress?")}>How is the project progressing? <span>→</span></button><button onClick={() => setQuestion("What blockers need attention right now?")}>Which blockers need attention? <span>→</span></button><button onClick={() => setQuestion("What are the latest next steps?")}>What are the latest next steps? <span>→</span></button></div></section>}

      <section className="assistant-composer-panel">
        <label>
          Ask about your project <span className="field-hint">Answers use only project evidence you’re allowed to access.</span>
          <textarea
            aria-label="Question"
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about this project, its tasks, decisions, or recent updates…"
          />
        </label>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button
            className="primary"
            onClick={() => void ask()}
            disabled={busy}
          >
            {busy ? <><span className="spinner"/> Reviewing project evidence…</> : <>Ask a question <span aria-hidden="true">→</span></>}
          </button>
        </div>

        {error && (
          <p role="alert" style={{ color: "var(--wm-danger)", margin: 0 }}>
            {error}
          </p>
        )}
      </section>

      {busy && <div className="assistant-thinking" role="status"><span className="assistant-thinking-mark">✦</span><div><strong>Connecting the dots</strong><p>Looking through the approved project evidence…</p></div><span className="thinking-dots"><i/><i/><i/></span></div>}
      {result && (
        <section className="assistant-response">
          <div className="question-bubble"><span className="bubble-avatar">You</span><p>{question}</p></div>
          <div className="answer-surface"><div className="answer-heading"><span className="assistant-mini-mark">✦</span><div><strong>Knowledge Assistant</strong><span>{result.grounded ? "Grounded in project evidence" : "Evidence may be incomplete"}</span></div></div><div className="answer-content">
            <MarkdownAnswer text={result.answer} />
          </div></div>

          {result.citations?.length ? (
            <div
              style={{
                borderTop: "1px solid var(--wm-border)",
                paddingTop: 12,
              }}
            >
              <h4 style={{ margin: "0 0 8px" }}>Sources</h4>
              <ul style={{ margin: 0, paddingLeft: 20 }}>
                {result.citations.map((c) => (
                  <li
                    key={`${c.index}-${c.source_id ?? "na"}`}
                    style={{ marginBottom: 6 }}
                  >
                    <strong>[{c.index}]</strong>{" "}
                    {c.title || c.source_type || "Project evidence"}
                    {c.source_type && (
                      <span className="muted"> · {c.source_type}</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          ) : (
            <p className="muted" style={{ margin: 0 }}>
              No source citations were returned for this answer.
            </p>
          )}

          {!result.grounded && (
            <p
              style={{
                margin: 0,
                color: "var(--wm-warning)",
              }}
            >
              The available project evidence may not fully answer this question.
            </p>
          )}
        </section>
      )}
    </main>
  );
}
