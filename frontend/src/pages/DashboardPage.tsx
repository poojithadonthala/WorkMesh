import { useEffect, useState } from "react";
import { ApiRequestError, apiFetch } from "../api/client";
import { DashboardCards, type DashboardData } from "../features/dashboard/DashboardCards";
import { Meshling } from "../features/branding/Meshling";

type Props = { projectId: string; onBack: () => void; onOpenMembers: () => void };

function errMsg(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError) {
    const fields = err.fieldErrors.map((f) => `${f.field}: ${f.message}`).join("; ");
    return fields ? `${err.message} (${fields})` : err.message;
  }
  return err instanceof Error ? err.message : fallback;
}

export function DashboardPage({ projectId, onBack, onOpenMembers }: Props) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function load() {
    setError(null);
    setLoading(true);
    try { setData(await apiFetch<DashboardData>(`/api/v1/projects/${projectId}/dashboard`)); }
    catch (e: unknown) { setError(errMsg(e, "Failed to load dashboard.")); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [projectId]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <main className="page-dashboard">
      <div className="screen-heading dashboard-heading">
        <div><p className="kicker">TEAM PULSE</p><h1 aria-label={data ? `Dashboard - ${data.project.name}` : "Dashboard"}>{data ? `Good to see you in ${data.project.name}` : "Project dashboard"}</h1><p className="muted">A clear view of what’s moving, what’s next, and where your team needs a hand.</p></div><div className="dashboard-mascot"><Meshling className="meshling-svg"/></div>
                <div className="dashboard-heading-actions">
          <button className="refresh-button" type="button" onClick={onOpenMembers}>Members</button>
          <button className="refresh-button" onClick={() => void load()} disabled={loading}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 7v5h-5M4 17v-5h5M5.6 9a7 7 0 0 1 11.6-2L20 12M4 12l2.8 5a7 7 0 0 0 11.6-2"/></svg>{loading ? "Refreshing?" : "Refresh"}</button>
        </div>
      </div>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      {loading && !data && <div className="dashboard-loading" aria-label="Loading dashboard"><div/><div/><div/><div/></div>}
      {data && <DashboardCards data={data} />}
    </main>
  );
}
