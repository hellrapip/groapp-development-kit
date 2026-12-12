---
name: groapp-ui-integration
description: Integrate an implemented GroApp FE slice with a verified backend API using npm run api:sync and the owning repository's generated client. Use for phase 7 UI integration, client regeneration, and end-to-end verification.
---

# GroApp Integrasi UI

Use `ui-integration-lead` when available. Record decisions and evidence in the feature's [07-integrasi-ui.md](../../../development-kit/feature/07-integrasi-ui.md).

## Resolve the slice and client owner

- Start client and mapping preparation from the implemented UI reference in phase 2 and the agreed contract in phase 4 for the same `REQ-xx / UI-xx / API-xx`. BE may still be implementing the endpoint. For runtime verification, use the phase 6 handoff for each required endpoint. Check method/path, target environment, auth and tenant scope, test data, and endpoint verification.
- Read the application and client-owner repo instructions, branches and working changes. Use the codebase-memory skill to find the route, state/query, data mapping, repository or adapter, and client callers. Check graph coverage and verify the source for the affected files. Use the shared component library and follow the data flow established in the repository.

## Sync the FE contract

1. Locate the owner of the generated API operation via imports and package.json. Follow the application existing shared-client resolution workflow.
2. Confirm the contract source and agreed revision match the generator source. Run the documented client sync command when the source changed or generated output is missing/stale. Follow the client-owner repository guidance.
3. Review the generated OpenAPI snapshot and client output at locations defined by the owning repository. Verify operation, request/response types, exports, and diff. Resolve mismatches at the source before wiring the slice.

## Wire and verify

- Connect the slice through the app's existing query/state, mapper, and repository boundaries as applicable. Map optional/nullable values, errors, auth and tenant headers, pagination, and mutation refresh per the contract.
- Run applicable FE checks and exercise each UI action once its required endpoints are verified in the target environment. Continue independent actions when one is blocked. Check relevant states and persisted results after reload or refetch. Include polling or status for async work when required. Compare the browser Network method, route, scope, and response with the contract, then trace backend logs by safe request or job ID if available.
- Record FE repo and branch, generator run or previously verified outputs, the client version used by the app, verification evidence per acceptance criterion, and exact blockers. A synced client supports the build. Mark UI integration verified after exercising it through the real API. Keep tokens and sensitive request data out of evidence.
