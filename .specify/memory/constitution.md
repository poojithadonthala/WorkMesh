<!--
Sync Impact Report
- Version change: 0.0.0 (unfilled template) -> 1.0.0
- Modified principles:
  - [PRINCIPLE_1_NAME] placeholder -> I. Simple, Understandable, Maintainable Code
  - [PRINCIPLE_2_NAME] placeholder -> II. Modular Monolith Architecture
  - [PRINCIPLE_3_NAME] placeholder -> III. Security, Authorization, and Project Isolation
  - [PRINCIPLE_4_NAME] placeholder -> IV. PostgreSQL as Source of Truth
  - [PRINCIPLE_5_NAME] placeholder -> V. Immutable Historical Work Updates
- Added sections:
  - Principle VI. Human Review and Accountability for AI Outputs
  - Principle VII. AI Factual Integrity
  - Principle VIII. Authorized Project-Scoped RAG
  - Principle IX. Testing and Quality Gates Per Stage
  - Principle X. Beginner-Friendly Documentation and Reproducible Setup
  - Principle XI. Strict MVP Scope and Sequencing
  - Principle XII. No Git or GitHub Until Final Delivery
  - Delivery Constraints
  - Development Workflow & Quality Gates
  - Governance rules (filled)
- Removed sections:
  - Template placeholder comments and unused placeholder sections
- Templates requiring updates:
  - ✅ .specify/templates/plan-template.md (Constitution Check is filled at plan time; no change needed)
  - ✅ .specify/templates/spec-template.md (no constitution coupling requiring edit)
  - ✅ .specify/templates/tasks-template.md (no constitution coupling requiring edit)
  - ✅ .specify/templates/checklist-template.md (no constitution coupling requiring edit)
- Follow-up TODOs: None.
-->
# WorkMesh Constitution

## Core Principles

### I. Simple, Understandable, Maintainable Code
- All implementation MUST favor the simplest design that satisfies the current requirement.
- Code MUST use clear names, small focused modules/functions, and explicit control flow over clever
  abstractions.
- New dependencies, patterns, or indirection MUST be justified in the plan/spec when they are not
  already used in the codebase.
- Rationale: WorkMesh is beginner-friendly; maintainability reduces onboarding and defect risk.
- Measurable implications: Reviews reject unexplained abstractions; each change includes a short
  purpose; lint/format checks pass; no dead code or unused dependencies are merged.

### II. Modular Monolith Architecture
- The system MUST be built as a modular monolith with clear module boundaries (e.g., auth, projects,
  updates, knowledge, AI assistance) and explicit interfaces.
- Microservices MUST NOT be introduced for MVP. Separate deployable services are allowed only when a
  documented constraint cannot be met in-process and the constitution is amended.
- Modules MUST NOT access another module's private data stores or internals directly; cross-module
  use goes through defined interfaces.
- Rationale: A modular monolith keeps local development simple while preserving future seams.
- Measurable implications: One deployable application for MVP; dependency graph shows no circular
  module imports; architecture notes in plans identify module ownership for each change.

### III. Security, Authorization, and Project Isolation
- Every protected action MUST require authenticated identity and explicit authorization checks.
- Authorization MUST be enforced server-side for every read/write; UI hiding is not sufficient.
- All project-scoped data (updates, documents, embeddings, AI outputs, metadata) MUST be isolated by
  project and accessible only to authorized project members/roles.
- Secrets and credentials MUST come from environment/configuration, never hard-coded or committed.
- Rationale: WorkMesh handles team project knowledge and must prevent cross-project data leakage.
- Measurable implications: Security tests cover unauthenticated, unauthorized, and cross-project
  access; no endpoint/query returns data outside the caller's authorized project scope.

### IV. PostgreSQL as Source of Truth
- PostgreSQL MUST be the system of record for application data, including users, projects,
  memberships, work updates, permissions, and audit-relevant metadata.
- Derived stores (search indexes, vector indexes, caches, files) MAY be used for performance but MUST
  be rebuildable from PostgreSQL and/or source documents and MUST NOT be the only copy of critical
  data.
- Schema changes MUST be managed through versioned migrations committed with the change.
- Rationale: A single authoritative datastore keeps behavior predictable and debuggable.
- Measurable implications: Every persisted domain entity has a PostgreSQL schema/migration; no
  feature merges with manual undocumented schema steps; rebuild procedure exists for derived data.

### V. Immutable Historical Work Updates
- Historical work updates MUST be append-only. Existing update records MUST NOT be overwritten or
  deleted as part of normal editing.
- Corrections MUST be represented as new entries or explicit amendments linked to the original update,
  preserving who made the change and when.
- UI/API views MAY show the latest state, but the full history MUST remain queryable.
- Rationale: Team status and AI summaries depend on trustworthy historical records.
- Measurable implications: Data model has immutable update records plus amendment/audit fields;
  tests prove original content remains retrievable after correction.

### VI. Human Review and Accountability for AI Outputs
- AI-generated content (summaries, suggestions, drafts, answers) MUST be clearly labeled as
  AI-generated and MUST NOT be treated as authoritative without human review.
- Actions with external or persistent impact (publishing, assigning, changing records, sending
  messages) MUST require explicit human confirmation.
- The system MUST record enough metadata to trace AI outputs to their source inputs/context.
- Rationale: AI assists the team; humans remain accountable for decisions.
- Measurable implications: UI/API responses include AI-origin metadata; no autonomous write path
  performs high-impact actions without a user confirmation step.

### VII. AI Factual Integrity
- AI responses MUST be grounded in available evidence (user input, PostgreSQL records, or retrieved
  project documents) and MUST state uncertainty when evidence is missing.
- The system MUST NOT invent facts, people, dates, requirements, or project history.
- AI MUST NOT claim that retrieved evidence, tests, or analysis proves code correctness; it may only
  report what was observed (e.g., tests passed, checks ran, evidence found).
- Rationale: False confidence is more harmful than an incomplete answer.
- Measurable implications: Prompts/evaluations include "insufficient evidence" behavior; outputs with
  no supporting evidence are flagged or refused; tests/checklists reject absolute correctness claims.

### VIII. Authorized Project-Scoped RAG
- Retrieval-augmented generation MUST only index and retrieve content the current user is authorized
  to access within the current project.
- Every retrievable chunk/document MUST carry project and source identifiers used for access filtering
  before prompt assembly.
- Cross-project retrieval MUST be denied by default; there is no global unrestricted knowledge pool for
  project answers.
- Rationale: RAG improves usefulness only when it preserves project confidentiality.
- Measurable implications: Retrieval tests include cross-project leakage cases; indexed records store
  project ownership metadata; queries without valid project authorization return no protected content.

### IX. Testing and Quality Gates Per Stage
- Every implementation stage MUST include appropriate automated checks before it is considered done.
- New behavior MUST have tests at the lowest effective level (unit/integration/contract) that prove
  the expected behavior and relevant failure or authorization cases.
- Changes MUST pass the project's configured lint, format, type/build, and test checks for the touched
  scope before review/merge.
- Rationale: Small, verified increments prevent regressions and keep the MVP reliable.
- Measurable implications: Plan/tasks for a feature list verification commands; no stage closes with
  failing required checks; bug fixes include a regression test when feasible.

### X. Beginner-Friendly Documentation and Reproducible Setup
- Documentation MUST be written for beginner contributors and kept current with behavior and commands.
- Setup MUST be reproducible from documented steps, including prerequisites, environment variables,
  database setup/migrations, and run/test commands.
- Project-specific commands and workflows MUST be recorded in repository docs (README/quickstart/AGENTS)
  rather than assumed tribal knowledge.
- Rationale: Reproducible onboarding is required for a student/beginner-friendly project.
- Measurable implications: A new contributor can follow docs to run the app locally; command examples
  are copy-pasteable; config samples list required environment variables without secrets.

### XI. Strict MVP Scope and Sequencing
- Delivery MUST follow this sequence: Full Stack foundation first, then AI/ML, then RAG, then MCP, then
  final delivery/polish.
- Features outside the current stage MUST be deferred unless required to unblock the current stage.
- The MVP MUST NOT include unnecessary microservices, speculative platforms, or unrequested product
  features.
- Rationale: Sequencing controls complexity and ensures a usable core before advanced integrations.
- Measurable implications: Specs/plans identify the current stage; tasks for later-stage capabilities
  are blocked until prior-stage acceptance criteria pass.

### XII. No Git or GitHub Until Final Delivery
- Until the final delivery stage, the team/agent MUST NOT initialize a Git repository, create commits,
  push to GitHub, or publish the project remotely.
- Local file changes and documentation are allowed; version-control/release actions are deferred.
- Final delivery planning MUST include an explicit review step before any Git/GitHub action.
- Rationale: This avoids premature publication and keeps focus on MVP delivery.
- Measurable implications: No `.git/` directory, remote config, commit, or GitHub publish action is
  created before final delivery approval.

## Delivery Constraints

- WorkMesh is a team collaboration and project knowledge assistant for software development teams; scope
  is limited to capabilities needed for that MVP.
- Preferred implementation choices MUST support beginner-friendly local development and the modular
  monolith design. New technology requires documented justification in the relevant plan.
- PostgreSQL data, migrations, and project-isolation rules are non-negotiable constraints for feature
  design.
- AI, RAG, and MCP work MUST be additive to a working Full Stack baseline, not a prerequisite for core
  CRUD/project-tracking workflows.

## Development Workflow & Quality Gates

- Every feature starts with a spec/plan/tasks flow and a Constitution Check in the plan.
- Plans MUST identify: affected modules, data model/migration impact, auth/project-isolation impact,
  verification commands, and the MVP stage.
- Work is done in small verifiable increments. Each increment states what changed, how it was verified,
  and any remaining risk or uncertainty.
- Code review (or agent self-review) MUST confirm constitution compliance before a task is marked done.
- AI/RAG changes MUST include evidence-grounding checks and project-isolation checks.
- No Git initialization or remote publishing steps are included in normal implementation stages.

## Governance

- This constitution supersedes local conventions, templates, and agent habits for WorkMesh.
- Amendments MUST be made by updating this file with a Sync Impact Report, a version bump, and an
  updated amendment date.
- Versioning policy: MAJOR for incompatible principle/governance removals or redefinitions; MINOR for
  new principles/sections or materially expanded guidance; PATCH for clarifications or non-semantic
  edits.
- Compliance review: every spec, plan, task list, and implementation review MUST include a constitution
  check. Violations require either a design change or a documented amendment.
- Runtime guidance: use `AGENTS.md` for repository working instructions; keep it consistent with this
  constitution.

**Version**: 1.0.0 | **Ratified**: 2026-12-15 | **Last Amended**: 2026-12-15
