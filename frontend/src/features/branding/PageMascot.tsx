import type { ReactNode } from "react";
import { Meshling } from "./Meshling";

type Theme = "projects" | "team" | "tasks" | "activity" | "details" | "account";
type Props = { theme: Theme; label: string };

const badges: Record<Theme, ReactNode> = {
  projects: <><rect x="4" y="5" width="7" height="6" rx="1.5"/><rect x="13" y="5" width="7" height="6" rx="1.5"/><rect x="4" y="13" width="7" height="6" rx="1.5"/><rect x="13" y="13" width="7" height="6" rx="1.5"/></>,
  team: <><circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0m.5-3a4.5 4.5 0 0 1 5.5 3"/></>,
  tasks: <><path d="m5 12 4 4L19 6"/><path d="M20 12a8 8 0 1 1-3-6.2"/></>,
  activity: <><circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/></>,
  details: <><path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5"/></>,
  account: <><circle cx="12" cy="8" r="3"/><path d="M5 20a7 7 0 0 1 14 0"/></>,
};

/** Small original WorkMesh character with a page-specific visual cue. */
export function PageMascot({ theme, label }: Props) {
  return (
    <div className={`page-mascot mascot-${theme}`} role="img" aria-label={label}>
      <span className="page-mascot-orbit" aria-hidden="true" />
      <Meshling className="page-mascot-character" />
      <span className="page-mascot-badge" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{badges[theme]}</svg>
      </span>
    </div>
  );
}
