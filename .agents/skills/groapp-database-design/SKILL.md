---
name: groapp-database-design
description: Design GroApp data changes from an agreed PRD, available UI evidence, the owning migration/schema repository, and service code.
---

# GroApp Desain Database

Use database-design-lead when available. Start with the agreed PRD, the feature 02-slicing-ui.md if it exists, and any UI evidence linked from the feature. If the slice/source is absent, inspect prototype links in the PRD, WSDEV, or feature record. Write the design in development-kit/feature/03-database.md; preserve requirement and decision IDs.

Classify evidence explicitly: PRD/WSDEV decision, PO prototype (design intent), FE source/implemented preview (actual UI), or backend/API source (verified behavior). For each data-bearing slice, record observed fields, actions, filters and states with its evidence class. A prototype is not proof of persistence, permissions, API behavior, or runtime data. Verify those against backend source/contracts. If FE source is absent, continue schema analysis and draft the stable decisions; mark only UI-dependent details provisional, then reconcile when phase 2/source arrives. For mismatches, log the difference and decision owner. Record a justified `N/A` for a backend-only slice.

## Establish ownership and the current schema

- Resolve exact roots for the migration owner and affected service. Find migrations, entities, queries, and callers through local search or `codebase-memory`. If using the graph, check index status and coverage for cited paths. Verify material claims against SQL and source.
- Use repository documentation and source to confirm the schema, data owner, readers, writers, and tenant scope.
- Use the migration owner defined by the actual workspace. Confirm the supported schema and migration path before proposing files. Cite evidence if the affected service owns its migrations separately.
- Read the applicable existing technical skill as reference. Use PostgreSQL for Yugabyte/PostgreSQL work, or the DDL repo's StarRocks and Flink CDC guidance where the actual storage or ingestion design calls for it. Flag any required reference that cannot be verified.

## Design the smallest data change that supports the slice

1. Classify each data need as reuse, adjust, new, or no DB change. For reuse or no change, cite the existing schema, query, or API that satisfies it.
2. For new or adjusted data, record keys, types, nullability, defaults, constraints, relationships, and relevant indexes with reasons tied to queries. Specify tenant boundaries and, where relevant, sensitive data handling, duplicates, lifecycle, and behavior for older records.
3. Plan migration and seed separately. State intended `up`/`down` effects, where files would live, dependency order, and whether existing data needs backfill. Describe compatibility while old and new code overlap. Record recovery for any step whose data cannot be restored by a down migration. Check the target branch's latest migration number before naming or implementing files.
4. Record local/dev verification cases and hand off `DB-xx`, affected queries and services, rollout dependencies, remaining decisions, and impact on the WSDEV estimate to the phase 4 API contract and phase 5 technical plan. Phase 3 database design and phase 4 API payload contract can proceed in parallel; share stable decisions as they are verified and reconcile data-dependent contract details before phase 5. For a separate Physical ERD, use the format required by the owning team.

The default output is the design and migration plan. Prepare SQL only when requested. Apply migrations or seeds only when execution and the target database are explicitly in scope. If the user supplied no feature record, return the design in chat.
