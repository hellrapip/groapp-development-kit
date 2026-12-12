---
name: groapp-technical-plan
description: Reconcile a GroApp technical spec and implementation plan in phase 5 from the agreed PRD, UI evidence, phase 3 database design and phase 4 API contract.
---

# GroApp Spesifikasi Teknis dan Plan

Use `technical-plan-lead` when available. Fill [05-spesifikasi-plan.md](../../../development-kit/feature/05-spesifikasi-plan.md) from the agreed PRD, available phase 2 slices/UI evidence (PO prototype and/or FE implementation), phase 3 database design, and phase 4 API contract. Record prototype intent separately from actual behavior. Mark only decisions or tasks that still depend on unresolved evidence as provisional. Use the owning service spec and blocking-decision conventions when available.

## Establish the technical design

- Keep PRD decisions, current UI behavior, actual schema, and proposed changes distinct. Carry the same `REQ-xx`, `UI-xx`, `DB-xx`, and `BQ-xx` IDs forward. For actions waiting for an API, record the data needed by the UI and verify existing API behavior against the service. For unresolved evidence or scope, mark only affected tasks as blocked or draft.
- Use the codebase-memory skill for existing structural evidence. Resolve exact repos and index status, search comparable symbols, trace relevant callers/dependencies, check coverage, and verify material claims against source, SQL, or an existing contract.
- Document the main execution path, ownership and permissions, error and edge behavior, and any transaction, cache, audit, event or worker effects that apply. Describe rollout and backward compatibility for old callers or old records.
- Map each UI action to an existing API or a draft capability for the phase 4 contract. Record needed inputs/outputs at the meaning level, permission/scope, expected scenarios, and open questions. Reuse existing contracts where confirmed; leave proposed field names, payload shape and error codes provisional.

## Plan and handoff

1. Create `TASK-xx` rows by layer, owning repo, and deliverable. Record owner, status, concrete prerequisites, effort, waiting, and expected evidence. Map the changes to real files or symbols where already known and label proposed files.
2. Identify FE and BE tasks that can run in parallel. Use the agreed contract as the shared dependency for client preparation and API implementation. Depend on verified endpoints and FE readiness for real UI verification. Scope blockers to affected tasks. Use the FE `implementation-planner` for task review if requested and available.
3. Map each API-dependent action to [04-api-contract.md](../../../development-kit/feature/04-api-contract.md), including its confirmed contract version or any remaining blocker. If an API change isn't needed, record why and link the verified existing contract when applicable.
4. Reconcile the plan with phase 3 database decisions and the agreed phase 4 contract. Confirm field behavior, HTTP statuses, errors, permissions, callers, task prerequisites, and estimates before releasing affected implementation tasks.

Phase 5 consolidates the phase 3 database and phase 4 API contract handoffs into the technical spec and implementation plan. Keep code changes, migration execution, and contract publication for their relevant phases.
