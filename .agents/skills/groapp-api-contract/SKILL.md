---
name: groapp-api-contract
description: Draft, review, or reconcile a GroApp API payload contract in phase 4 before API implementation. Use for FE/BE request and response alignment, endpoint semantics, backward compatibility, and the phase 6 handoff.
---

# GroApp API Payload Contract

Use `api-contract-lead` when available. Fill [04-api-contract.md](../../../development-kit/feature/04-api-contract.md) in parallel with phase 3 database design. Use the agreed PRD, available phase 2 consumer evidence (PO prototype and/or FE source), verified API behavior, and database decisions as they become available. Keep data-dependent contract details provisional until they can be reconciled with phase 3. A prototype expresses intent but cannot verify API payload/runtime behavior. Keep requirement, slice, DB, API, task, and decision IDs connected.

## Apply the owning service's contract rules

- Follow the [Development Kit rules for each owning repo and path](../../../development-kit/README.md#aturan-repo-dan-bukti-verifikasi) before drafting or delegating. Apply the service's contract workflow and record its rule sources, canonical artifact format and location, and required phase 4 checks once per service in `04-api-contract.md`. Link the affected API IDs to those entries. If a service has no explicit workflow, cite the current canonical contract and relevant source for the conventions used. Record any unresolved choice that needs DEV confirmation.
- For Access, follow the [PRD to API contract workflow](../../../groapp-be/be-groapp-access/docs/workflow-api-analyst-prd-to-api-contract.md), the [API contract skill](../../../groapp-be/be-groapp-access/.github/skills/api-contract/SKILL.md), and the [API ID string guide](../../../groapp-be/be-groapp-access/.github/skills/api-id-string/SKILL.md). For Accounting, follow the [API Contract Constitution](../../../groapp-be/be-groapp-accounting/docs/openapi/api-contract-constitution.md) for the canonical OpenAPI, Markdown index, and checks that apply to the deliverable.

## Collect existing evidence

- Use the codebase-memory skill to locate the exact FE and owning BE projects, check index status, and find the route, DTO, authorization, consumers, and similar contracts. Check coverage for cited paths and read relevant source or OpenAPI to verify. Capture current behavior and the proposal separately. Use FE-generated clients as integration evidence.
- Use `be-access-api-contract-analyst` and FE `compatibility-analyst` where relevant, requested and available. If a repository-local OpenAPI 3.x file and actual FE scope exist, use the shared library's `api-alignment` skill for a dedicated alignment review when requested.

## Describe what consumers can rely on

1. For each UI action, record reuse, new/changed, or no API. Distinguish the FE-facing gateway path from the internal route and identify the owner and consumers. Use a prototype to understand intent only; verify consumer fields against source when available and route/payload behavior against the owning API. Keep prototype-only mappings provisional.
2. Specify meaningful headers, permissions and tenant scope, field types, requiredness, omission vs null vs empty, defaults, success and relevant errors. Link concrete, redacted request and response examples from the canonical artifact, or provide them in the feature record if they are unavailable there. Match UI states to response behavior and preserve existing caller semantics. Add list, retry/idempotency, file or async job details only where the endpoint needs them.
3. Call out changes in generated clients, legacy callers or data written by the old API. Record rollout order and answerable blockers.

## Confirm readiness per endpoint or slice

Mark the contract `Disepakati` for an endpoint or slice when the applicable service rules and canonical artifact are documented, material decisions and rule conflicts are resolved, the responsible DEV has confirmed the version, and every mandatory phase 4 check has passed. Record the check result as `Lulus`, `Gagal`, `Belum dijalankan`, or `N/A` in the service entry, with evidence or a reason. Use `N/A` only if the check does not apply.

Keep the affected endpoint or slice `Draft` when a required artifact, decision, confirmation, or check is pending or a mandatory check fails. Include the blocker and proceed with independent endpoints and slices that meet the gate. Record runtime verification cases and expected results for phase 6.

## Handoff

- Record the agreed contract version and link requests, response/error scenarios, and auth/scope to the affected FE and BE tasks. Include schema prerequisites in the [BE implementation handoff](../../../development-kit/feature/06-implementasi-api.md) when applicable. Reconcile the phase 5 plan's task scope, dependencies, and estimates against the agreed version before affected work proceeds.
- Record the canonical contract location. Author local OpenAPI or publish/sync to Apidog only when requested. For Apidog changes, use the shared library's `apidog-contract-sync` skill with the stated project and branch. Generated FE clients are updated through the repo's generation flow during implementation or integration as needed.
