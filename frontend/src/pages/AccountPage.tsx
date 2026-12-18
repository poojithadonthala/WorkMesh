import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import type { AuthUser } from "../features/auth/session";
import { PageMascot } from "../features/branding/PageMascot";

type ProjectRole = { id: string; name: string; my_role: "manager" | "employee" };
type Props = { user: AuthUser; onOpenProject: (projectId: string) => void; onProfileUpdated: (user: AuthUser) => void; onPasswordChanged: () => void };

export function AccountPage({ user, onOpenProject, onProfileUpdated, onPasswordChanged }: Props) {
  const [profile, setProfile] = useState(user);
  const [fullName, setFullName] = useState(user.full_name);
  const [designation, setDesignation] = useState(user.designation || "");
  const [employeeId, setEmployeeId] = useState(user.employee_id || "");
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileNotice, setProfileNotice] = useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordSaving, setPasswordSaving] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [passwordNotice, setPasswordNotice] = useState<string | null>(null);
  const [projects, setProjects] = useState<ProjectRole[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void apiFetch<{ items: ProjectRole[] }>("/api/v1/projects?limit=100&offset=0")
      .then((result) => { if (active) setProjects(result.items || []); })
      .catch((err: unknown) => { if (active) setError(err instanceof Error ? err.message : "Couldn't load your project roles."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    setProfile(user);
    setFullName(user.full_name);
    setDesignation(user.designation || "");
    setEmployeeId(user.employee_id || "");
  }, [user]);

  async function saveProfile(event: React.FormEvent) {
    event.preventDefault();
    setProfileSaving(true); setProfileError(null); setProfileNotice(null);
    try {
      const updated = await apiFetch<AuthUser>("/api/v1/auth/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, designation: designation.trim() || null, employee_id: employeeId.trim() || null }),
      });
      setProfile(updated); setFullName(updated.full_name); setDesignation(updated.designation || ""); setEmployeeId(updated.employee_id || "");
      onProfileUpdated(updated); setProfileNotice("Your profile is up to date.");
    } catch (err: unknown) {
      setProfileError(err instanceof Error ? err.message : "Couldn't save your profile.");
    } finally { setProfileSaving(false); }
  }

  async function changePassword(event: React.FormEvent) {
    event.preventDefault(); setPasswordError(null); setPasswordNotice(null);
    if (newPassword !== confirmPassword) { setPasswordError("The new passwords don't match."); return; }
    if (currentPassword === newPassword) { setPasswordError("Choose a new password different from your current one."); return; }
    setPasswordSaving(true);
    try {
      const result = await apiFetch<{ message: string }>("/api/v1/auth/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword(""); setNewPassword(""); setConfirmPassword(""); setPasswordNotice(result.message);
      onPasswordChanged();
    } catch (err: unknown) {
      setPasswordError(err instanceof Error ? err.message : "Couldn't change your password.");
    } finally { setPasswordSaving(false); }
  }

  return (
    <main className="page-account page-wrap">
      <div className="screen-heading">
        <div><p className="kicker">YOUR WORKMESH PROFILE</p><h1>Account</h1><p className="muted">Your profile and the projects you belong to.</p></div>
        <PageMascot theme="account" label="WorkMesh account guide" />
      </div>
      <div className="account-layout">
        <section className="account-panel glass-panel" aria-labelledby="account-profile-title">
          <div className="account-profile-heading"><div className="account-avatar">{profile.full_name.trim().slice(0, 1).toUpperCase()}</div><div><p className="kicker">PERSONAL DETAILS</p><h2 id="account-profile-title">Your profile</h2><p className="muted">Your email, designation, and user ID are visible to members of projects you belong to.</p></div></div>
          <form className="account-form" onSubmit={saveProfile}>
            <label>Full name <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · 1–120 characters</span><input value={fullName} onChange={(event) => setFullName(event.target.value)} required minLength={1} maxLength={120} autoComplete="name" /></label>
            <label>Work email <span className="field-hint">Read only · managed by your account</span><input value={profile.email} readOnly /></label>
            <label>Company designation <span className="field-hint">Optional · up to 120 characters</span><input value={designation} onChange={(event) => setDesignation(event.target.value)} placeholder="e.g. Product Designer" maxLength={120} autoComplete="organization-title" /></label>
            <label>User ID / Employee ID <span className="field-hint">Optional · visible to authorized project members, up to 64 characters</span><input value={employeeId} onChange={(event) => setEmployeeId(event.target.value)} placeholder="e.g. WM-204" maxLength={64} /></label>
            <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
            {profileError && <p role="alert" className="account-error">{profileError}</p>}
            {profileNotice && <p role="status" className="success-banner">{profileNotice}</p>}
            <button className="primary" type="submit" disabled={profileSaving || !fullName.trim()}>{profileSaving ? "Saving profile…" : "Save profile"}</button>
          </form>
        </section>
        <section className="account-panel glass-panel" aria-labelledby="project-roles-title">
          <div className="section-heading"><div><p className="kicker">HOW YOU COLLABORATE</p><h2 id="project-roles-title">Your project roles</h2></div></div>
          {error && <p className="account-error" role="alert">{error}</p>}
          {loading ? <p className="muted" role="status">Loading your projects…</p> : projects.length === 0 ? <div className="account-empty"><p>You’re not part of a project yet.</p><p className="muted">Join a project or ask a manager to invite you.</p></div> : <ul className="account-project-list">{projects.map((project) => <li key={project.id}><button type="button" onClick={() => onOpenProject(project.id)}><span className="account-project-mark">{project.name.trim().slice(0, 1).toUpperCase()}</span><span className="account-project-copy"><strong>{project.name}</strong><small>Open project</small></span><span className={`role-badge ${project.my_role}`}>{project.my_role === "manager" ? "Manager" : "Employee"}</span></button></li>)}</ul>}
        </section>
        <section className="account-panel account-security glass-panel" aria-labelledby="account-security-title">
          <div className="account-security-heading"><p className="kicker">SIGN-IN & SECURITY</p><h2 id="account-security-title">Change password</h2><p>Confirm your current password, then choose a new one.</p></div>
          <form className="account-form password-form" onSubmit={changePassword}>
            <label>Current password <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required</span><input type="password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} required minLength={8} maxLength={128} autoComplete="current-password" /></label>
            <label>New password <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · 8–128 characters</span><input type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required minLength={8} maxLength={128} autoComplete="new-password" /></label>
            <label>Confirm new password <span className="required-mark" aria-hidden="true">*</span> <span className="field-hint">Required · must match the new password</span><input type="password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required minLength={8} maxLength={128} autoComplete="new-password" /></label>
            <p className="form-required-note"><span className="required-mark" aria-hidden="true">*</span> Required field</p>
            {passwordError && <p role="alert" className="account-error">{passwordError}</p>}
            {passwordNotice && <p role="status" className="success-banner">{passwordNotice}</p>}
            <button className="primary" type="submit" disabled={passwordSaving || !currentPassword || !newPassword || !confirmPassword}>{passwordSaving ? "Updating password…" : "Update password"}</button>
          </form>
        </section>
      </div>
    </main>
  );
}
