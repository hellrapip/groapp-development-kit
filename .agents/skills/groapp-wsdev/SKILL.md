---
name: groapp-wsdev
description: Prepare, run, or close a GroApp WSDEV by reviewing a PO's PRD across FE, BE and DDL with CBM, estimating DEV effort, and recording workshop decisions. Use for WSDEV pre-read, estimates, agenda, feedback and PRD agreement.
---

# GroApp WSDEV

Use the workspace's [WSDEV template](../../../development-kit/feature/01-wsdev.md). Use the `wsdev-lead` role when available. The lead consolidates evidence. DEV validates estimates, and PO owns product decisions and feedback.

## Intake and routing

- Read the supplied PRD path, link, or excerpt. Record its version or reference, goals, actors, scope, and requirement IDs. If the source is unavailable, ask for the missing PRD and carry forward any context already supplied. Use the connected document or task reader when the user supplies a matching reference.
- Take the exact repo roots from the task or match the feature to roots in CBM `list_projects`. Check `index_status` before structural analysis. Compare claims against the current checkout. Follow the `codebase-memory` skill for symbol search, dependency traces, evidence paths, and source fallback.
- Select specialists by the question: a frontend analyst for UI scope or code impact, a backend analyst for API feasibility, and a database analyst for schema/migration impact. Use roles from the owning repositories when available and keep database review conditional on a data impact signal.
- Pass each specialist the PRD version, requirement IDs, exact roots, relevant repo instructions, and expected evidence. Group related work by layer. The workspace `AGENTS.md` requests the parent session to delegate suitable FE and BE reviews. If a repo role is unavailable, use its instructions with an available CBM role or do the review directly. Label which path was used.

## Pick the requested mode

| Mode | What to deliver |
|---|---|
| **Persiapan** (default) | During the DEV's one hour pre-read, map requirements to candidate slices with FE/BE/DDL impact, reuse, effort ranges by layer, integration effort, confidence, and assumptions. Estimate elapsed time from actual dependencies and available DEV capacity, accounting for tasks that can overlap. Record active effort and waiting separately. Prepare the main questions for the 3–4 hour joint session. |
| **Sesi** | Use the supplied discussion notes to update the decision register. For each blocker give its requirement ID, evidence, impact, owner, and the decision or follow-up needed. Revise estimates when a decision changes scope or sequencing. |
| **Penutupan** | Reconcile feedback with the version confirmed by PO and DEV. Record final scope, revised estimates, unresolved items and handoff to UI slicing. If PO/DEV agreement is missing, leave the PRD state pending. |

When a feature record is provided or requested, update the feature's `01-wsdev.md` without overwriting existing feedback or decisions. Otherwise return the requested output in chat. Record paths and lines for verified code claims and keep proposed behavior separate. WSDEV stops at the agreed PRD and handoff. Slicing, migrations, contract authoring and implementation belong to the next phases.
