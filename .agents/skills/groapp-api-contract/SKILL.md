---
name: groapp-api-contract
description: Draft, review, or reconcile a GroApp API payload contract in phase 4 before API implementation. Use for FE/BE request and response alignment, endpoint semantics, backward compatibility, and the phase 6 handoff.
---

# GroApp API Payload Contract

Use `api-contract-lead` when available. Fill [04-api-contract.md](../../../development-kit/feature/04-api-contract.md) in parallel with phase 3 database design. Use the agreed PRD, available phase 2 consumer evidence (PO prototype and/or FE source), verified API behavior, and database decisions as they become available. Keep data-dependent contract details provisional until they can be reconciled with phase 3. A prototype expresses intent but cannot verify API payload/runtime behavior. Keep requirement, slice, DB, API, task, and decision IDs connected.

## Collect existing evidence

- Resolve the exact FE and owning BE projects. Locate the route, DTO, authorization, consumers, and similar contracts through local search or `codebase-memory`. If using the graph, check index status and coverage for cited paths. Verify with source or OpenAPI. Capture current behavior and the proposal separately. Use FE-generated clients as integration evidence.
- Follow the owning service API and identifier conventions for naming, responses, and errors. Ask backend and frontend specialists to review compatibility when available and relevant.

## Describe what consumers can rely on

1. For each UI action, record reuse, new/changed, or no API. Distinguish the FE-facing gateway path from the internal route and identify the owner and consumers. Use a prototype to understand intent only; verify consumer fields against source when available and route/payload behavior against the owning API. Keep prototype-only mappings provisional.
2. Specify meaningful headers, permissions and tenant scope, field types, requiredness, omission vs null vs empty, defaults, success and relevant errors. Provide redacted example requests and responses. Match UI states to response behavior and preserve existing caller semantics. Add list, retry/idempotency, file or async job details only where the endpoint needs them.
3. Call out changes in generated clients, legacy callers or data written by the old API. Record rollout order and answerable blockers. Keep only affected capabilities draft if behavior is still unresolved. Confirm expected changes with the responsible DEV before recording an agreed version.

## Handoff

- Record the agreed contract version and link requests, response/error scenarios, and auth/scope to the affected FE and BE tasks. Include schema prerequisites in the [BE implementation handoff](../../../development-kit/feature/06-implementasi-api.md) when applicable. Reconcile the phase 5 plan's task scope, dependencies, and estimates against the agreed version before affected work proceeds.
- Record the canonical contract location. Author local OpenAPI or publish/sync to the selected contract platform only when requested. Follow the owning repository's documented contract sync and generated client workflow.
