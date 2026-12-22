---
name: groapp-ui-integration
description: Integrate an implemented GroApp FE slice with a verified backend API using npm run api:sync and the owning repository's generated client. Use for phase 7 UI integration, client regeneration, and end-to-end verification.
---

# GroApp Integrasi UI

Use `ui-integration-lead` when available. Record decisions and evidence in the feature's [07-integrasi-ui.md](../../../development-kit/feature/07-integrasi-ui.md).

## Resolve the slice and client owner

- Start client and mapping preparation from the implemented UI reference in phase 2 and the agreed contract in phase 4 for the same `REQ-xx / UI-xx / API-xx`. BE may still be implementing the endpoint. For runtime verification, use the phase 6 handoff for each required endpoint. Check method/path, target environment, auth and tenant scope, test data, and endpoint verification.
- Read the application and client-owner repo instructions, branches and working changes. Use the codebase-memory skill to find the route, state/query, data mapping, repository or adapter, and client callers. Check graph coverage and verify the source for the affected files. Consume UI components from `@pxs/lib` and follow the data flow established in the repository.
- If the task adds, replaces, composes, or verifies a PXS component, use the configured `pxs` MCP tools for component API, props/variants, and examples. Verify the result against the installed package version, public export, and repo source; record MCP and source evidence separately from contract/runtime API evidence. If MCP is unavailable or has no relevant evidence, say so and use CBM/repo source without guessing.

## Sync the FE contract

1. Locate the owner of the generated API operation via the imports and `package.json`. In this workspace, both `lib-groapp-web-frontend` and `fe-groapp-accounting-web` define `api:sync`. If the app consumes `@groapp/lib`, follow the app's existing local or package resolution workflow for that client.
2. Confirm the Apidog project, branch and agreed contract reference match the generator's source. Run `npm run api:sync` from the client-owner repo when the source or transformer changed or generated output is missing or stale. Follow the repository prerequisites. Reuse the [FE Apidog sync skill](../../../groapp-fe/lib-groapp-web-frontend/.codex/skills/apidog-contract-sync/SKILL.md) for repository guidance. Apidog publication follows the phase 4 decision.
3. Review the export under `docs/openapi/generated/` and Orval output under `src/core/api/generated/` in these owners. Verify the operation, request and response types, exports, and diff. If outputs already match the agreed version, record the source and checked operation. If the export omits the endpoint or disagrees with the contract, trace the issue to the source or generator configuration and resolve it before wiring that slice. Keep generated files under generator ownership and use the generated client for calls.

## Wire and verify

- Connect the slice through the app's existing query/state, mapper, and repository boundaries as applicable. Map optional/nullable values, errors, auth and tenant headers, pagination, and mutation refresh per the contract.
- Run applicable FE checks and exercise each UI action once its required endpoints are verified in the target environment. Continue independent actions when one is blocked. Check relevant states and persisted results after reload or refetch. Include polling or status for async work when required. Compare the browser Network method, route, scope, and response with the contract, then trace backend logs by safe request or job ID if available.
- Record FE repo and branch, generator run or previously verified outputs, the client version used by the app, verification evidence per acceptance criterion, and exact blockers. A synced client supports the build. Mark UI integration verified after exercising it through the real API. Keep tokens and sensitive request data out of evidence.
