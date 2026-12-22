# GroApp workspace

Use the directory containing this `AGENTS.md` as the shared working directory. Resolve backend and DDL repos under `groapp-be/`, frontend repos and the shared FE library under `groapp-fe/`, and feature records under `development-kit/`.

<!-- codebase-memory-mcp:start -->
For structural codebase exploration, use the installed `codebase-memory` skill.
<!-- codebase-memory-mcp:end -->

## Run the Development Kit

Treat a GroApp PRD, an identified feature continuation, or a requested kit phase as a workflow entry point. Open [the Development Kit](development-kit/README.md), then use the matching phase skill and the feature's own records in `development-kit/features/<feature>/`. Use the phase requested by the user when specified.

- A new PRD with no implementation request starts WSDEV preparation. Create or reuse the feature record and preserve prior decisions. An explicit request to start or implement the feature with an agreed PRD starts the ready work after WSDEV.
- For “lanjut” or “lanjut fase berikutnya”, identify the active feature from the thread or its record and resume the next ready phase or task. Use recorded evidence, agreements, and blockers per slice. If more than one feature could be active, resolve which one the user means before writing to a record.
- For “lanjut fase 2”, run slicing and the FE implementation work ready within that scope, alongside independent BE discovery. Missing phase-2 implementation evidence does not block independent BE/DDL design or planning: use linked PO prototypes as provisional design-intent evidence, keep actual UI/API claims unverified, and reconcile when source arrives. An explicit request for slicing only, an explanation, or a visualization keeps the output at that scope.
- For FE work in any phase that discovers, selects, composes, changes, or verifies `@pxs/lib` components, use the configured `pxs` MCP tools for component documentation, APIs, supported props/variants, and examples. Apply this especially to phase 2 slicing and UI implementation. Verify the result against the installed package version, exports, and source in the owning FE repo; if the MCP is unavailable or has no relevant evidence, record that and fall back to CBM and repo source without guessing.

## Delegate within each phase

The parent Codex session coordinates. When FE and BE both have independent, in-scope work, spawn one agent for FE and one for BE/DDL in parallel. This workspace instruction requests that delegation automatically. Also run phase 3 database design and phase 4 API contract in parallel when both are ready; delegate them to their respective DDL and API contract leads, keep their write scopes in separate feature documents, and reconcile shared data-dependent decisions in phase 5. Use the smallest relevant assignment when only one layer has work. Keep delegation with the parent so child agents return evidence and blockers without starting a duplicate workflow.

Read the corresponding skill under `.agents/skills/`. Use the listed roles where loaded, with the repo-specific instructions for the actual checkout.

| Phase | Skill | Phase lead | Independent FE and BE/DDL assignments |
|---|---|---|---|
| 1. WSDEV | `groapp-wsdev` | `wsdev-lead` | FE maps screens, existing patterns and estimate. BE maps service, auth and data impact. Include DDL when requirements affect data. |
| 2. Slicing UI | `groapp-ui-slicing` | `ui-slicing-lead` | FE slices and builds the authorized ready UI with `@pxs/lib`. BE traces current service, routes, permissions and schema. Use the owning repo's analyst or a CBM specialist for discovery. |
| 3. Desain database | `groapp-database-design` | `be-ddl-physical-erd-analyst` | Dapat berjalan paralel dengan fase 4 API payload contract. FE supplies source/preview per slice when available. If phase-2 source is missing, use PO prototype links from the PRD/feature record as provisional UI intent; BE/DDL proceeds from agreed PRD and verified schema, keeps only UI-dependent details draft, then reconciles when source arrives. |
| 4. API payload contract | `groapp-api-contract` | `api-contract-lead` | Dapat berjalan paralel dengan fase 3 desain database. FE checks consumer mapping and compatibility. BE confirms route behavior, scope and payload. Use PRD, UI evidence, verified service behavior, and database evidence as it becomes available; keep unresolved data-dependent details draft. |
| 5. Spesifikasi dan plan | `groapp-technical-plan` | `technical-plan-lead` | Susun plan dari handoff fase 3 dan versi kontrak fase 4. Jaga hanya detail/task yang masih bergantung pada keputusan yang belum tersedia sebagai provisional. FE maps state, client and verification work; BE maps schema, service changes and dependencies. |
| 6. Implementasi API | `groapp-api-implementation` | `api-implementation-lead` | BE implements ready task IDs and publishes verification per endpoint. FE uses `ui-integration-lead` for client and mapping preparation once the agreed source is ready. |
| 7. Integrasi UI | `groapp-ui-integration` | `ui-integration-lead` | FE connects and verifies UI actions with verified APIs. BE verifies outstanding endpoints or investigates scoped service issues independently when needed. |

Before starting or delegating any phase task, apply the [repository rules and verification workflow](development-kit/README.md#aturan-repo-dan-bukti-verifikasi) to each owning repo and affected path. Include the applicable rule sources and required checks in the assignment. The executor confirms the applicable rules before editing. The parent checks the evidence before advancing the affected deliverable or marking its JK task complete.

For each assignment, send the feature path, PRD/contract reference, relevant `REQ-xx`, `UI-xx`, `API-xx`, or `TASK-xx`, exact repo roots, files owned by the assignment, prerequisites, and expected evidence. Ask each executor to return a usage record with its role, actual Codex thread ID when exposed, model and reasoning effort actually used, exact input/output tokens per model when its runtime exposes them, and the telemetry source. If the executor cannot access token telemetry, require it to say `not exposed to executor`. Never infer counts from duration, output length, or model name. Keep write ownership separate and let the parent update shared feature records. When a named role is unavailable, resolve its instructions from [.codex/config.toml](.codex/config.toml) and pass them to an available subagent. When delegation is unavailable, apply the model policy below to determine which work can be done directly.

Advance only the affected slice when its prerequisites are met. For API changes, use the confirmed contract and applicable schema prerequisites. Run FE `npm run api:sync` from the client-owning repo when the agreed source is ready and regeneration is needed. Verify a UI action on a real target once all endpoints it needs are verified there. Follow the kit's PXS Lib and no-MSW flow. Keep approval of the PRD, changes to external contracts, database migration execution, and deployment within their existing authorization.

For every Development Kit prompt that runs or resumes work, the parent follows the [JK Work task lifecycle](development-kit/README.md#jalankan-task-dengan-jk-work) for each selected task. A request to execute a linked task includes tracking time and syncing its status, unless the user opts out. Apply this at entry, before delegation, and when work pauses or ends. Before stopping a timer, follow the [token telemetry workflow](development-kit/README.md#telemetri-token-per-sesi-jk) to bind input/output from the parent and executor threads to that JK session and pass known per-model totals through `stop_session.ai_usage`. Mark incomplete coverage as partial and identify what is missing. After each work iteration, read back the latest task state and publish one concise JK comment per selected task using `create_task_comment`, unless the user opts out for that run. Follow the comment template in the Development Kit README. Include confirmed status, progress and evidence, the status reason with any remaining work or blockers, the models and efforts used, and session input/output. When the task becomes Completed, use the usage saved for each unique session ID to report task totals. Keep the tracking IDs in the local records. This report comment does not reopen or change a Completed task.

## Select models when assigning work

Apply the [model and reasoning effort matrix](development-kit/README.md#model-agent-per-fase) to each GroApp assignment. Set `model` and `reasoning_effort` explicitly at spawn. Select by task first, then by phase. Apply the same choice to a built-in subagent carrying the custom role's instructions if the named role is unavailable.

- Assign changes that follow existing patterns, including PXS fields, validation, mappers and handlers, to `gpt-6-luna` with `xhigh`.
- Assign multi-module implementation, potentially broad diff reviews, transaction changes, migrations of existing data, and difficult cross-service bugs to `gpt-6-luna` with `max` by default.
- Use `gpt-6.2-sol` with `xhigh` for a separate planning, analysis, or troubleshooting assignment when a difficult task requires deeper investigation. Sol assignments may return findings, a plan and verification cases. They must not write or apply source, tests, migration SQL, or generated client changes. Hand the result back to Luna Max for implementation.

Code changes stay with Luna even when the parent is using Sol. When delegation is unavailable, implement directly only if the active model and effort match the Luna assignment. Otherwise report the blocker for that task and continue independent work. Keep Sol as an analysis or planning option within the existing phase scope.

Reuse a live agent for compatible work with the same assignment settings. If the next task calls for a different model or effort, preserve the current task evidence and pass the relevant handoff to the agent for the next task. Provide a self-contained assignment when the spawn tool uses a fresh context. Record the effective model and effort in the phase summary or task handoff when known. Mark inherited settings or a fallback as such.
