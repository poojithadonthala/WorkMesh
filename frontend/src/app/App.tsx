import { useEffect, useState } from "react";
import { getToken, logout, me } from "../features/auth/session";
import type { AuthUser } from "../features/auth/session";
import { apiFetch } from "../api/client";
import { AccountPage } from "../pages/AccountPage";
import { DashboardPage } from "../pages/DashboardPage";
import { HistoryPage } from "../pages/HistoryPage";
import { LoginPage } from "../pages/LoginPage";
import { MeshAssistantPage } from "../pages/MeshAssistantPage";
import { ProjectMembersPage } from "../pages/ProjectMembersPage";
import { ProjectsPage } from "../pages/ProjectsPage";
import { RegisterPage } from "../pages/RegisterPage";
import { TaskDetailPage } from "../pages/TaskDetailPage";
import { TasksPage } from "../pages/TasksPage";

type View =
  | { name: "login" }
  | { name: "register" }
  | { name: "projects" }
  | { name: "account" }
  | { name: "project"; projectId: string }
  | { name: "tasks"; projectId: string }
  | { name: "taskDetail"; projectId: string; taskId: string }
  | { name: "history"; projectId: string }
  | { name: "dashboard"; projectId: string }
  | { name: "assistant"; projectId: string };

function NavIcon({ name }: { name: "projects" | "overview" | "tasks" | "activity" | "assistant" | "account" | "bell" | "logout" }) {
  const paths = {
    projects: <><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/></>,
    overview: <><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-6v-6H10v6H4a1 1 0 0 1-1-1z"/></>,
    tasks: <><rect x="4" y="4" width="16" height="17" rx="2"/><path d="M8 9h8M8 13h8M8 17h5M9 4V2m6 2V2"/></>,
    activity: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
    assistant: <><path d="m12 3 1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7z"/><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></>,
    account: <><circle cx="12" cy="8" r="3.5"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12h4"/></>,
    logout: <><path d="M10 17l5-5-5-5m5 5H3"/><path d="M13 4h5a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-5"/></>,
  };
  return <svg className="ui-icon" viewBox="0 0 24 24" aria-hidden="true">{paths[name]}</svg>;
}

function parseHash(): View | null {
  const h = window.location.hash.replace(/^#/, "");
  if (h === "/account") return { name: "account" };
  const assistant = h.match(/^\/projects\/([^/]+)\/assistant$/);
  if (assistant) return { name: "assistant", projectId: decodeURIComponent(assistant[1]) };
  const dash = h.match(/^\/projects\/([^/]+)\/dashboard$/);
  if (dash) return { name: "dashboard", projectId: decodeURIComponent(dash[1]) };
  const hist = h.match(/^\/projects\/([^/]+)\/history$/);
  if (hist) return { name: "history", projectId: decodeURIComponent(hist[1]) };
  const d = h.match(/^\/projects\/([^/]+)\/tasks\/([^/]+)$/);
  if (d) return { name: "taskDetail", projectId: decodeURIComponent(d[1]), taskId: decodeURIComponent(d[2]) };
  const m = h.match(/^\/projects\/([^/]+)\/tasks$/);
  if (m) return { name: "tasks", projectId: decodeURIComponent(m[1]) };
  const p = h.match(/^\/projects\/([^/]+)$/);
  if (p) return { name: "project", projectId: decodeURIComponent(p[1]) };
  return null;
}

export function App() {
  const [view, setView] = useState<View>(getToken() ? { name: "projects" } : { name: "login" });
  const [userLabel, setUserLabel] = useState<string>("");
  const [userProfile, setUserProfile] = useState<AuthUser | null>(null);
  const [authNotice, setAuthNotice] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [projectLabel, setProjectLabel] = useState("");
  const projectId = "projectId" in view ? view.projectId : "";

  useEffect(() => {
    async function boot() {
      if (!getToken()) { setReady(true); return; }
      try {
        const u = await me();
        setUserProfile(u);
        setUserLabel(`${u.full_name} (${u.email})`);
        setView(parseHash() ?? { name: "projects" });
      } catch {
        logout();
        setView({ name: "login" });
      } finally { setReady(true); }
    }
    void boot();
  }, []);

  useEffect(() => {
    function onHashChange() {
      if (!getToken()) return;
      const parsed = parseHash();
      if (parsed) setView(parsed);
    }
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    if (!navOpen) return;
    function closeOnEscape(event: KeyboardEvent) { if (event.key === "Escape") setNavOpen(false); }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [navOpen]);

  useEffect(() => {
    if (!projectId) { setProjectLabel(""); return; }
    let active = true;
    void apiFetch<{ name: string }>(`/api/v1/projects/${projectId}`).then((project) => { if (active) setProjectLabel(project.name); }).catch(() => { if (active) setProjectLabel(""); });
    return () => { active = false; };
  }, [projectId]);

  function onLoggedIn() {
    setAuthNotice(null);
    void me().then((u) => { setUserProfile(u); setUserLabel(`${u.full_name} (${u.email})`); });
    setView(parseHash() ?? { name: "projects" });
  }
  function doLogout() { logout(); window.location.hash = ""; setUserLabel(""); setUserProfile(null); setAuthNotice(null); setNavOpen(false); setView({ name: "login" }); }
  function finishPasswordChange() { logout(); window.location.hash = ""; setUserLabel(""); setUserProfile(null); setNavOpen(false); setAuthNotice("Password changed. Sign in with your new password."); setView({ name: "login" }); }

  if (!ready) return <main style={{ padding: 24 }}>Loading...</main>;

  const authenticated = Boolean(getToken()) && view.name !== "login" && view.name !== "register";
  const navigate = (name: "projects" | "account" | "project" | "tasks" | "taskDetail" | "history" | "dashboard" | "assistant", taskId?: string) => {
    setNavOpen(false);
    if (name === "projects") { window.location.hash = ""; setView({ name: "projects" }); return; }
    if (name === "account") { window.location.hash = "/account"; setView({ name: "account" }); return; }
    if (!projectId) return;
    const paths = { project: `/projects/${projectId}`, tasks: `/projects/${projectId}/tasks`, taskDetail: `/projects/${projectId}/tasks/${taskId}`, history: `/projects/${projectId}/history`, dashboard: `/projects/${projectId}/dashboard`, assistant: `/projects/${projectId}/assistant` };
    window.location.hash = paths[name];
    if (name === "project") setView({ name, projectId });
    else if (name === "tasks") setView({ name, projectId });
    else if (name === "taskDetail" && taskId) setView({ name, projectId, taskId });
    else if (name === "history") setView({ name, projectId });
    else if (name === "dashboard") setView({ name, projectId });
    else if (name === "assistant") setView({ name, projectId });
  };

  return (
    <div className={`${authenticated ? "app-shell" : "auth-shell"}${sidebarCollapsed ? " sidebar-collapsed" : ""}`}>
      {authenticated && navOpen && <button aria-label="Close navigation" className="nav-backdrop" onClick={() => setNavOpen(false)} />}
      {authenticated && <aside className={`sidebar${navOpen ? " nav-open" : ""}`}>
        <button className="brand" onClick={() => navigate("projects")} aria-label="WorkMesh home"><span className="brand-mark">W</span><span>workmesh</span></button>
        <nav aria-label="Main navigation">
          <div className="nav-section">
            <p className="nav-section-label">WORKSPACE</p>
            <button title="Projects" className={view.name === "projects" ? "nav-item active" : "nav-item"} onClick={() => navigate("projects")}><NavIcon name="projects"/><span>Projects</span></button>
            <button title="Account" className={view.name === "account" ? "nav-item active" : "nav-item"} onClick={() => navigate("account")}><NavIcon name="account"/><span>Account</span></button>
          </div>
          <div className="nav-section">
            <p className="nav-section-label">PROJECT</p>
            {!projectId && <p className="nav-context-note" role="status">Open a project to access its sections.</p>}
            <button title="Overview" className={view.name === "project" || view.name === "dashboard" ? "nav-item active" : "nav-item"} onClick={() => navigate("dashboard")} disabled={!projectId}><NavIcon name="overview"/><span>Overview</span></button>
            <button title="Tasks" className={view.name === "tasks" || view.name === "taskDetail" ? "nav-item active" : "nav-item"} onClick={() => navigate("tasks")} disabled={!projectId}><NavIcon name="tasks"/><span>Tasks</span></button>
            <button title="Project activity" className={view.name === "history" ? "nav-item active" : "nav-item"} onClick={() => navigate("history")} disabled={!projectId}><NavIcon name="activity"/><span>Project activity</span></button>
            <button title="Knowledge Assistant" className={view.name === "assistant" ? "nav-item active" : "nav-item"} onClick={() => navigate("assistant")} disabled={!projectId}><NavIcon name="assistant"/><span>Knowledge Assistant</span></button>
          </div>
        </nav>
        <div className="sidebar-bottom"><div className="profile-avatar">{userLabel.slice(0,1).toUpperCase() || "W"}</div><div className="profile-copy"><strong>{userLabel.split(" (")[0] || "Your account"}</strong><span>Workspace member</span></div><button className="icon-button" aria-label="Sign out" onClick={doLogout}><NavIcon name="logout"/></button></div>
      </aside>}
      <div className="app-main">
      <header className="topbar">
        <div className="topbar-leading">{authenticated && <button className="icon-button nav-menu-button" aria-label="Open navigation" onClick={() => setNavOpen(true)}><svg className="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>}{authenticated && <button className="icon-button sidebar-toggle" aria-label={sidebarCollapsed ? "Expand navigation" : "Collapse navigation"} onClick={() => setSidebarCollapsed((value) => !value)}><svg className="ui-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v14H4zM9 5v14m4-7 3-3m-3 3 3 3"/></svg></button>}<div className="breadcrumb">{authenticated ? <><button className="breadcrumb-link" onClick={() => navigate("projects")}>Workspace</button>{projectId && <><b>/</b><button className="breadcrumb-link" onClick={() => navigate("dashboard")}>{projectLabel || "Project"}</button><b>/</b><span>{view.name === "taskDetail" ? "Task details" : view.name === "tasks" ? "Tasks" : view.name === "history" ? "Project activity" : view.name === "assistant" ? "Knowledge Assistant" : view.name === "project" ? "Members" : "Overview"}</span></>}</> : <strong className="auth-brand">WorkMesh</strong>}</div></div>
        {authenticated && <div className="topbar-actions"><span className="topbar-user">{userLabel.split(" (")[0]}</span><div className="topbar-avatar">{userLabel.slice(0,1).toUpperCase() || "W"}</div></div>}
      </header>
      {view.name === "login" && <LoginPage notice={authNotice} onLoggedIn={onLoggedIn} onGoRegister={() => setView({ name: "register" })} />}
      {view.name === "register" && <RegisterPage onRegistered={() => setView({ name: "login" })} onGoLogin={() => setView({ name: "login" })} />}
      {view.name === "projects" && <ProjectsPage onOpenProject={(nextProjectId) => { window.location.hash = `/projects/${nextProjectId}/dashboard`; setView({ name: "dashboard", projectId: nextProjectId }); }} />}
      {view.name === "account" && userProfile && <AccountPage user={userProfile} onProfileUpdated={(updated) => { setUserProfile(updated); setUserLabel(`${updated.full_name} (${updated.email})`); }} onPasswordChanged={finishPasswordChange} onOpenProject={(nextProjectId) => { window.location.hash = `/projects/${nextProjectId}/dashboard`; setView({ name: "dashboard", projectId: nextProjectId }); }} />}
      {view.name === "project" && (
        <ProjectMembersPage
          projectId={view.projectId}
          onBack={() => navigate("projects")}
          onOpenTasks={() => navigate("tasks")}
          onOpenHistory={() => navigate("history")}
          onOpenDashboard={() => navigate("dashboard")}
          onOpenAssistant={() => navigate("assistant")}
        />
      )}
      {view.name === "tasks" && (
        <TasksPage
          projectId={view.projectId}
          onBack={() => navigate("project")}
          onOpenTask={(taskId) => navigate("taskDetail", taskId)}
        />
      )}
      {view.name === "taskDetail" && (
        <TaskDetailPage
          taskId={view.taskId}
          onBack={() => navigate("tasks")}
        />
      )}
      {view.name === "history" && (
        <HistoryPage
          projectId={view.projectId}
          onBack={() => navigate("project")}
          onProjectChange={(nextProjectId) => { window.location.hash = `/projects/${nextProjectId}/history`; setView({ name: "history", projectId: nextProjectId }); }}
        />
      )}
      {view.name === "dashboard" && (
        <DashboardPage
          projectId={view.projectId}
          onBack={() => navigate("project")}
          onOpenMembers={() => navigate("project")}
        />
      )}
      {view.name === "assistant" && (
        <MeshAssistantPage
          projectId={view.projectId}
          onBack={() => navigate("project")}
        />
      )}
      </div>
    </div>
  );
}
