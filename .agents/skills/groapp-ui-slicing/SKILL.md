---
name: groapp-ui-slicing
description: Use for GroApp frontend feature slicing after WSDEV, selecting PXS Lib components, and handing off UI evidence to database, technical spec, or API design.
---

# GroApp Slicing UI

Use `ui-slicing-lead` when available and fill the feature's [02-slicing-ui.md](../../../development-kit/feature/02-slicing-ui.md). Read the approved PRD and WSDEV handoff first, including any ASCII previews/wireframes. The agreed PRD/ASCII is the primary Hi-Fi source for screen structure, fields, controls, actions, states, validation, and permissions. The PO prototype supports visual and flow interpretation where the PRD is silent; it does not override the PRD. Record PRD/ASCII references, PO prototype URLs/routes/states, and FE source/implemented previews separately. Never label a prototype as implemented UI or runtime behavior. If a PRD decision is missing or the prototype conflicts with it, record the discrepancy and ask for a PO decision or PRD update; block only the affected detail and continue independent slices.

Phase 2 does not require a Git worktree. Use the active workspace for slicing and the owning FE repository's normal checkout on the selected branch for authorized UI implementation. Do not create a worktree solely because the work is in phase 2; preserve existing local changes and ask before moving or discarding overlapping work.

## Discover the existing FE patterns

- Match the feature to the exact FE application and shared library roots. Follow the `codebase-memory` skill: check index status, search for analogous pages or symbols, trace relevant consumers, and verify cited paths against coverage and the checkout.
- Use the configured `pxs` MCP tools to find component documentation, APIs, supported props/variants, and examples before selecting or changing `@pxs/lib` components. Record MCP evidence alongside the component decision, then verify the installed package version, public export, and supported usage in the owning FE repo's package/source. Compose components in the app for feature behavior. If MCP is unavailable or has no relevant evidence, record that and fall back to CBM and repo source; do not guess unsupported APIs. Record missing PXS capabilities for the PXS maintainer and continue independent work. Read supplied design references when accessible and mark unavailable details.
- Use the FE impact analyst for Access and `prd-reviewer` for relevant UI-state, design, or permission questions when delegated. Use CBM plus the target repo's instructions for other FE apps. For a known API dependency, verify the existing contract or route. For a new API or ambiguous payload, record the capability and data needed for the later contract phase.

## Fill slices and handoff

1. Give each independently demonstrable user action a `UI-xx` linked to `REQ-xx`, with a screen/route, success criteria, and dependency order. Inspect each applicable ASCII preview and describe loading, empty, validation, denial, and recovery states where applicable.
2. Before implementation, map each applicable PRD/ASCII requirement to the supporting PO prototype route/state, chosen PXS components, and intended FE source. After implementation, reconcile source/preview against that map and record each item as aligned, divergent, or unverified with its follow-up.
3. Record component decisions with evidence, page/state boundaries, required permission and company scope, and data inputs or outputs. Flag assumptions that could change the WSDEV estimate.
4. Hand off data shape, lifecycle, filter/sort, and ownership needs to phase 3. Link existing APIs where confirmed and send unresolved request/response or authorization requirements to the technical spec and contract phases.

For a slice that affects data, attach its PO prototype link/route and observed intended actions/states when available, separately from actual FE source with branch/commit or an implemented preview. Use the prototype to support, not replace, PRD/ASCII requirements. Hand off the prototype-backed slice so data design can proceed while FE implementation continues; mark implementation status pending and record API availability. If the API is pending, implemented layout, navigation, or input validation can verify actual FE behavior; prototypes cannot verify persistence/API. The forward development flow excludes mock APIs and MSW.

For a supplied feature record, update its `02-slicing-ui.md` and preserve earlier decisions. Otherwise return the slicing plan in chat. Keep open product decisions linked to the WSDEV decision register.
