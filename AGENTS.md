# AGENTS.md

## What this repo is
- Spec Kit workspace (v1.4.8, OpenCode integration, PowerShell scripts) — not an application codebase yet.
- No git repo, no package manifests, no build/test/lint commands configured. Do not invent them.
- Key paths: `.specify/` (templates, scripts, memory, workflow metadata), `.opencode/commands/` (speckit command prompts).

## Spec Kit workflow (use these, not ad-hoc files)
- Feature work is driven by `/speckit.*` commands (`.opencode/commands/speckit.*.md`). Follow the command's outline; they define required steps/gates.
- Core scripts (PowerShell, run from repo root):
  - `.specify/scripts/powershell/create-new-feature.ps1 [-Json] [-DryRun] [-AllowExistingBranch] [-ShortName <name>] [-Number N] [-Timestamp] <feature description>`
  - `.specify/scripts/powershell/setup-plan.ps1 [-Json]`
  - `.specify/scripts/powershell/setup-tasks.ps1 [-Json]` (requires `plan.md` and `spec.md` in the active feature dir)
  - `.specify/scripts/powershell/check-prerequisites.ps1 -Json [-RequireSpec] [-RequireTasks] [-IncludeTasks] [-PathsOnly] [-Template NAME]`
  - `.specify/scripts/powershell/resolve-template.ps1 <template-name> -Json` (returns composed template content; prefer this over copying raw template files when commands instruct)
- Scripts are the source of truth for feature paths. `-Json` output is meant for machine parsing; several scripts emit status/errors to stderr so stdout stays parseable.

## Feature context & paths
- Active feature is resolved by: `SPECIFY_FEATURE_DIRECTORY` env var (absolute or repo-relative) > `.specify/feature.json` (`feature_directory`) > error. `SPECIFY_FEATURE` env var provides branch/name context.
- `.specify/feature.json` is machine-local (gitignored by `.specify/.gitignore`); scripts may write/update it unless `-NoPersist` / `SPECIFY_FEATURE_NO_PERSIST=1|true` is used. Use `check-prerequisites.ps1 -PathsOnly -Json` for read-only path resolution.
- Default feature specs live under `specs/<NNN-short-name>/` (sequential) unless the workflow specifies otherwise; timestamp numbering is also supported by scripts/options.
- `create-new-feature.ps1` creates the feature dir + `spec.md` from the resolved `spec-template` and sets `SPECIFY_FEATURE`/`SPECIFY_FEATURE_DIRECTORY` for the session (it prints the assignments to persist).

## Template/constitution notes
- Templates live in `.specify/templates/` (`spec-template.md`, `plan-template.md`, `tasks-template.md`, checklist/constitution templates). Template resolution supports overrides/presets/extensions via `.specify/scripts/powershell/common.ps1` (`Resolve-Template*`); honor composed template content.
- `.specify/memory/constitution.md` is filled (version 1.0.0, ratified 2026-12-15). Constitution gates/principles are authoritative; do not invent policy beyond it.
- `.specify/init-options.json` / `.specify/integration.json` record Spec Kit init state (AI=`opencode`, script=`ps`, invoke separator=`.`). Keep them consistent with actual installed integration files if changing integrations.

## Environment / editing conventions
- Platform is Windows; prefer PowerShell-compatible commands. The bundled scripts are `.ps1` (bash variants are not present).
- Preserve existing file/style conventions in `.specify` scripts/templates; they include careful path/encoding/JSON behavior (e.g., ASCII JSON helpers, UTF-8 no BOM writes) relied on by the workflow.
- Do not create application scaffolding or generic docs unless the user asks; this workspace currently contains Spec Kit infrastructure only.
