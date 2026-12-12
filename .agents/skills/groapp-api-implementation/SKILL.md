---
name: groapp-api-implementation
description: Implement a GroApp backend API task from a reconciled technical plan, confirmed payload contract, and database prerequisites. Use for phase 6 API coding, contract verification, debugging, and handoff to UI integration.
---

# GroApp Implementasi API

Use `api-implementation-lead` when available and record outcomes in the feature's [06-implementasi-api.md](../../../development-kit/feature/06-implementasi-api.md).

## Start one agreed slice

- Resolve the requested `TASK-xx`, `API-xx`, `REQ-xx`, and `UI-xx` in the reconciled phase 5 plan and the confirmed phase 4 contract. Record the version, owning service, and schema/seed prerequisites from phase 3 when applicable. Identify blockers by affected task and continue authorized independent work.
- Read the repo instructions, check the branch and local changes, and use the codebase-memory skill to find comparable routes, auth middleware, DTOs, service logic, repositories, callers, and relevant checks. Validate cited paths with coverage and verify source before editing. Consult the owning repository implementation and API execution guidance for local patterns.
- Implement within the requested slice. Retain the service's validation, authorization and tenant scoping, error response, data transaction and compatibility patterns. Follow the agreed behavior for omitted fields, null, defaults, and existing rows. Where applicable, verify any worker, audit, cache or other side effect. Avoid adding layers or interfaces when the existing ones fit.

## Verify the result and hand off

1. Use the relevant build or verification specified by the user, plan or repo. Check the actual HTTP response in an available local or dev environment when in scope. Reuse existing verification patterns. Check only applicable cases: expected success, validation, caller compatibility, wrong tenant or role, data persistence, and async state/side effects.
2. If an authorized runtime is unavailable, report the exact blocker. Mark the task as code ready or build verified only if you have the evidence; mark the API ready for UI integration only after the endpoint was verified on the target environment. For debugging, follow the request from route to handler, service, DB or worker using safe request or job IDs.
3. Publish the handoff per endpoint in the feature record as verification becomes available. Include `TASK-xx`/`API-xx`, contract version, branch/PR, FE-facing method and path, base URL or environment, auth and scope requirements, example requests/responses, prerequisites, and verification results. Exclude credential values. For async APIs include verified polling or callback behavior. Link to [07-integrasi-ui.md](../../../development-kit/feature/07-integrasi-ui.md).

If implementation exposes a contract mismatch, log the proposed change and caller impact, then reconcile phases 4 and 5 and notify the affected FE task once the decision is made. Apply migrations, seed data, or deploy only when the action and target are in scope. The BE handoff can be delivered while FE prepares client and mapping work in parallel.
