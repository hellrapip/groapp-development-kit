#!/usr/bin/env python3
"""Validate Development Kit task manifests and report safe ready work.

This tool reads only the manifest and paths explicitly listed by that manifest.
It never executes commands contained in a manifest and never writes task state.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any


SCHEMA_VERSION = 1
REFERENCE_TYPES = ("REQ", "UI", "DB", "API")
TASK_STATUS = {"planned", "in_progress", "blocked", "complete"}
CHECK_KINDS = {"build", "lint", "test", "migration", "integration"}
CHECK_STATUS = {"passed", "failed", "not_run", "blocked", "not_applicable"}
PHASE_SKILLS = {
    1: ".agents/skills/groapp-wsdev/SKILL.md",
    2: ".agents/skills/groapp-ui-slicing/SKILL.md",
    3: ".agents/skills/groapp-database-design/SKILL.md",
    4: ".agents/skills/groapp-api-contract/SKILL.md",
    5: ".agents/skills/groapp-technical-plan/SKILL.md",
    6: ".agents/skills/groapp-api-implementation/SKILL.md",
    7: ".agents/skills/groapp-ui-integration/SKILL.md",
}

ID_PATTERNS = {
    prefix: re.compile(rf"^{prefix}-[A-Z0-9]+(?:-[A-Z0-9]+)*$")
    for prefix in (*REFERENCE_TYPES, "TASK")
}
TASK_KEYS = {
    "id",
    "phase",
    "summary",
    "status",
    "owner_repo",
    "write_paths",
    "refs",
    "depends_on",
    "handoffs",
    "required_checks",
    "checks",
    "blocked_reason",
}
TOP_LEVEL_KEYS = {"schema_version", "feature", "reference_catalog", "reference_links", "tasks"}


class ManifestError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def _is_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _safe_relative_path(raw: Any, label: str, errors: list[str]) -> str | None:
    """Validate portable repo-relative paths; return their normalized spelling."""
    if not _is_string(raw):
        errors.append(f"{label} must be a non-empty relative path")
        return None
    value = raw.strip()
    if "\\" in value:
        errors.append(f"{label} must use forward slashes: {value!r}")
        return None
    posix = PurePosixPath(value)
    windows = PureWindowsPath(value)
    if posix.is_absolute() or windows.is_absolute() or windows.drive:
        errors.append(f"{label} must be relative: {value!r}")
        return None
    if any(part in {"..", ""} for part in posix.parts):
        errors.append(f"{label} cannot contain parent traversal: {value!r}")
        return None
    normalized = posix.as_posix()
    if normalized in {".", ""}:
        errors.append(f"{label} cannot refer to the repository root")
        return None
    return normalized


def _path_target(raw: str, base: Path, label: str, errors: list[str]) -> Path | None:
    # A markdown anchor is retained in output, while its file part is checked.
    path_part = raw.split("#", 1)[0]
    normalized = _safe_relative_path(path_part, label, errors)
    if normalized is None:
        return None
    base_resolved = base.resolve()
    target = (base / Path(*PurePosixPath(normalized).parts)).resolve()
    try:
        target.relative_to(base_resolved)
    except ValueError:
        errors.append(f"{label} resolves outside its allowed root: {raw!r}")
        return None
    if not target.is_file():
        errors.append(f"{label} does not exist as a file: {raw!r}")
        return None
    return target


def _find_workspace_root(manifest_path: Path) -> Path | None:
    for candidate in (manifest_path.parent, *manifest_path.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / ".agents" / "skills").is_dir():
            return candidate.resolve()
    return None


def _explicit_anchor_exists(path: Path, anchor: str) -> bool:
    """Check only explicit HTML/HTML-comment anchors, never arbitrary prose."""
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    escaped = re.escape(anchor)
    patterns = (
        re.compile(rf"<a\s+id=[\"']{escaped}[\"']\s*></a>", re.IGNORECASE),
        re.compile(rf"<!--\s*id:\s*{escaped}\s*-->", re.IGNORECASE),
    )
    return any(pattern.search(content) for pattern in patterns)


def _expect_object(value: Any, label: str, errors: list[str], allowed: set[str] | None = None) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        errors.append(f"{label} must be an object")
        return None
    if allowed is not None:
        unknown = sorted(set(value) - allowed)
        if unknown:
            errors.append(f"{label} has unsupported keys: {', '.join(unknown)}")
    return value


def _expect_string_list(value: Any, label: str, errors: list[str]) -> list[str]:
    if not isinstance(value, list):
        errors.append(f"{label} must be an array")
        return []
    result: list[str] = []
    for index, item in enumerate(value):
        if not _is_string(item):
            errors.append(f"{label}[{index}] must be a non-empty string")
        else:
            result.append(item.strip())
    if len(result) != len(set(result)):
        errors.append(f"{label} must not contain duplicates")
    return result


def _task_map_for_dependencies(tasks: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {task["id"]: task for task in tasks if isinstance(task.get("id"), str)}


def load_manifest(path: Path) -> dict[str, Any]:
    errors: list[str] = []
    manifest_path = path.resolve()
    if not manifest_path.is_file():
        raise ManifestError([f"manifest does not exist as a file: {path}"])
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ManifestError([f"cannot read JSON manifest: {exc}"]) from exc

    root_obj = _expect_object(data, "manifest", errors, TOP_LEVEL_KEYS)
    if root_obj is None:
        raise ManifestError(errors)
    if root_obj.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")

    workspace_root = _find_workspace_root(manifest_path)
    if workspace_root is None:
        errors.append("cannot find workspace root containing AGENTS.md and .agents/skills")
        workspace_root = manifest_path.parent.resolve()
    feature_dir = manifest_path.parent.resolve()

    feature = _expect_object(root_obj.get("feature"), "feature", errors, {"slug", "synthetic", "prd"})
    if feature is None:
        feature = {}
    if not _is_string(feature.get("slug")):
        errors.append("feature.slug must be a non-empty string")
    if not isinstance(feature.get("synthetic"), bool):
        errors.append("feature.synthetic must be a boolean")
    synthetic = feature.get("synthetic") is True
    prd = _expect_object(feature.get("prd"), "feature.prd", errors, {"agreed", "evidence"})
    if prd is None:
        prd = {}
    if not isinstance(prd.get("agreed"), bool):
        errors.append("feature.prd.agreed must be a boolean")
    prd_evidence = prd.get("evidence")
    if synthetic:
        if not _is_string(prd_evidence):
            errors.append("synthetic feature.prd.evidence must explain the fixture")
    elif _is_string(prd_evidence):
        _path_target(prd_evidence.strip(), feature_dir, "feature.prd.evidence", errors)
    else:
        errors.append("feature.prd.evidence must point to a file in the feature record")

    catalog_obj = _expect_object(
        root_obj.get("reference_catalog"),
        "reference_catalog",
        errors,
        set(REFERENCE_TYPES),
    )
    if catalog_obj is None:
        catalog_obj = {}
    catalog: dict[str, dict[str, dict[str, Any]]] = {kind: {} for kind in REFERENCE_TYPES}
    for kind in REFERENCE_TYPES:
        entries = catalog_obj.get(kind, {})
        if not isinstance(entries, dict):
            errors.append(f"reference_catalog.{kind} must be an object keyed by IDs")
            continue
        for ref_id in sorted(entries):
            if not isinstance(ref_id, str) or not ID_PATTERNS[kind].fullmatch(ref_id):
                errors.append(f"reference_catalog.{kind} has invalid ID: {ref_id!r}")
                continue
            raw_entry = entries[ref_id]
            if isinstance(raw_entry, str):
                entry = {"path": raw_entry}
            else:
                entry_keys = {"path", "anchor"} | ({"requires_api"} if kind == "UI" else set())
                entry = _expect_object(raw_entry, f"reference_catalog.{kind}.{ref_id}", errors, entry_keys)
                entry = entry or {}
            source = entry.get("path")
            if not _is_string(source):
                errors.append(f"reference_catalog.{kind}.{ref_id}.path must be a non-empty path")
                continue
            target = _path_target(source.strip(), feature_dir, f"reference_catalog.{kind}.{ref_id}.path", errors)
            anchor = entry.get("anchor")
            requires_api = entry.get("requires_api") if kind == "UI" else False
            if kind == "UI" and not isinstance(requires_api, bool):
                errors.append(f"reference_catalog.UI.{ref_id}.requires_api must be an explicit boolean")
            if anchor is not None:
                if anchor != ref_id:
                    errors.append(f"reference_catalog.{kind}.{ref_id}.anchor must equal the ID")
                elif target is not None and not _explicit_anchor_exists(target, ref_id):
                    errors.append(
                        f"reference_catalog.{kind}.{ref_id} explicit anchor is missing from {source!r}"
                    )
            catalog[kind][ref_id] = {"path": source.strip(), "anchor": anchor, "requires_api": requires_api}

    raw_links = root_obj.get("reference_links", [])
    if not isinstance(raw_links, list):
        errors.append("reference_links must be an array")
        raw_links = []
    links: set[tuple[str, str]] = set()
    for index, raw_link in enumerate(raw_links):
        link = _expect_object(raw_link, f"reference_links[{index}]", errors, {"from", "to"})
        if link is None:
            continue
        source, target = link.get("from"), link.get("to")
        if not _is_string(source) or not _is_string(target):
            errors.append(f"reference_links[{index}] requires non-empty from and to IDs")
            continue
        source, target = source.strip(), target.strip()
        source_kind = next((kind for kind in REFERENCE_TYPES if ID_PATTERNS[kind].fullmatch(source)), None)
        target_kind = next((kind for kind in REFERENCE_TYPES if ID_PATTERNS[kind].fullmatch(target)), None)
        valid_pairs = {("UI", "REQ"), ("DB", "REQ"), ("DB", "UI"), ("API", "REQ"), ("API", "UI"), ("API", "DB")}
        if source_kind is None or target_kind is None or (source_kind, target_kind) not in valid_pairs:
            errors.append(f"reference_links[{index}] has unsupported link {source!r} -> {target!r}")
            continue
        if source not in catalog[source_kind] or target not in catalog[target_kind]:
            errors.append(f"reference_links[{index}] points to an ID missing from reference_catalog")
            continue
        pair = (source, target)
        if pair in links:
            errors.append(f"reference_links contains duplicate link {source} -> {target}")
        links.add(pair)

    linked_ui_reqs = {
        ui_id: {req_id for source, req_id in links if source == ui_id}
        for ui_id in catalog["UI"]
    }
    linked_db_reqs = {
        db_id: {req_id for source, req_id in links if source == db_id and ID_PATTERNS["REQ"].fullmatch(req_id)}
        | {
            req_id
            for source, ui_id in links
            if source == db_id and ID_PATTERNS["UI"].fullmatch(ui_id)
            for req_id in linked_ui_reqs.get(ui_id, set())
        }
        for db_id in catalog["DB"]
    }
    for ui_id, req_ids in sorted(linked_ui_reqs.items()):
        if not req_ids:
            errors.append(f"reference_catalog.UI.{ui_id} has no reference_links path to a REQ ID")
    for db_id, req_ids in sorted(linked_db_reqs.items()):
        if not req_ids:
            errors.append(f"reference_catalog.DB.{db_id} has no reference_links path to a REQ ID")
    for api_id in sorted(catalog["API"]):
        linked_req_ids = {target for source, target in links if source == api_id and ID_PATTERNS["REQ"].fullmatch(target)}
        linked_req_ids.update(
            req_id
            for source, ui_id in links
            if source == api_id and ID_PATTERNS["UI"].fullmatch(ui_id)
            for req_id in linked_ui_reqs.get(ui_id, set())
        )
        linked_req_ids.update(
            req_id
            for source, db_id in links
            if source == api_id and ID_PATTERNS["DB"].fullmatch(db_id)
            for req_id in linked_db_reqs.get(db_id, set())
        )
        if not linked_req_ids:
            errors.append(f"reference_catalog.API.{api_id} has no reference_links path to a REQ ID")
    for ui_id in sorted(catalog["UI"]):
        if catalog["UI"][ui_id]["requires_api"] is True:
            linked_api_ids = {source for source, target in links if target == ui_id and ID_PATTERNS["API"].fullmatch(source)}
            if not linked_api_ids:
                errors.append(f"reference_catalog.UI.{ui_id} requires an API but has no API -> UI reference_links entry")

    raw_tasks = root_obj.get("tasks")
    if not isinstance(raw_tasks, list):
        errors.append("tasks must be an array")
        raw_tasks = []
    tasks: list[dict[str, Any]] = []
    task_ids: set[str] = set()
    for index, raw_task in enumerate(raw_tasks):
        task = _expect_object(raw_task, f"tasks[{index}]", errors, TASK_KEYS)
        if task is None:
            continue
        task_id = task.get("id")
        if not _is_string(task_id) or not ID_PATTERNS["TASK"].fullmatch(task_id.strip()):
            errors.append(f"tasks[{index}].id must match TASK-... using uppercase letters and digits")
            continue
        task_id = task_id.strip()
        if task_id in task_ids:
            errors.append(f"duplicate task id: {task_id}")
        task_ids.add(task_id)

        phase = task.get("phase")
        if not isinstance(phase, int) or isinstance(phase, bool) or phase not in PHASE_SKILLS:
            errors.append(f"{task_id}.phase must be an integer from 1 to 7")
            phase = 1
        if not _is_string(task.get("summary")):
            errors.append(f"{task_id}.summary must be a non-empty string")
        status = task.get("status")
        if not isinstance(status, str) or status not in TASK_STATUS:
            errors.append(f"{task_id}.status must be one of: {', '.join(sorted(TASK_STATUS))}")
        if status == "blocked" and not _is_string(task.get("blocked_reason")):
            errors.append(f"{task_id}.blocked_reason is required when status is blocked")

        owner_repo = _safe_relative_path(task.get("owner_repo"), f"{task_id}.owner_repo", errors)
        raw_write_paths = task.get("write_paths", [])
        write_paths = _expect_string_list(raw_write_paths, f"{task_id}.write_paths", errors)
        normalized_write_paths: list[str] = []
        for write_path in write_paths:
            if "#" in write_path:
                errors.append(f"{task_id}.write_paths must identify files, not anchors: {write_path!r}")
                continue
            normalized = _safe_relative_path(write_path, f"{task_id}.write_paths", errors)
            if normalized is not None:
                normalized_write_paths.append(normalized)

        raw_refs = _expect_object(task.get("refs", {}), f"{task_id}.refs", errors, {"REQ", "UI", "DB", "API", "TASK"})
        raw_refs = raw_refs or {}
        refs: dict[str, list[str]] = {kind: [] for kind in (*REFERENCE_TYPES, "TASK")}
        for kind in (*REFERENCE_TYPES, "TASK"):
            values = _expect_string_list(raw_refs.get(kind, []), f"{task_id}.refs.{kind}", errors)
            for value in values:
                if not ID_PATTERNS[kind].fullmatch(value):
                    errors.append(f"{task_id}.refs.{kind} contains invalid ID: {value!r}")
                elif kind in REFERENCE_TYPES and value not in catalog[kind]:
                    errors.append(f"{task_id}.refs.{kind} refers to undeclared ID {value}")
            refs[kind] = sorted(values)

        dependencies = _expect_string_list(task.get("depends_on", []), f"{task_id}.depends_on", errors)
        if sorted(refs["TASK"]) != sorted(dependencies):
            errors.append(f"{task_id}.refs.TASK must exactly match depends_on")

        handoffs = _expect_string_list(task.get("handoffs", []), f"{task_id}.handoffs", errors)
        for handoff in handoffs:
            _path_target(handoff, feature_dir, f"{task_id}.handoffs", errors)

        required_checks = _expect_string_list(task.get("required_checks", []), f"{task_id}.required_checks", errors)
        for kind in required_checks:
            if kind not in CHECK_KINDS:
                errors.append(f"{task_id}.required_checks contains unsupported check kind {kind!r}")

        raw_checks = task.get("checks", [])
        if not isinstance(raw_checks, list):
            errors.append(f"{task_id}.checks must be an array")
            raw_checks = []
        checks: list[dict[str, Any]] = []
        seen_check_kinds: set[str] = set()
        for check_index, raw_check in enumerate(raw_checks):
            check = _expect_object(
                raw_check,
                f"{task_id}.checks[{check_index}]",
                errors,
                {"kind", "status", "evidence", "reason"},
            )
            if check is None:
                continue
            kind, check_status = check.get("kind"), check.get("status")
            if not isinstance(kind, str) or kind not in CHECK_KINDS:
                errors.append(f"{task_id}.checks[{check_index}].kind must be one of: {', '.join(sorted(CHECK_KINDS))}")
            if not isinstance(check_status, str) or check_status not in CHECK_STATUS:
                errors.append(f"{task_id}.checks[{check_index}].status must be one of: {', '.join(sorted(CHECK_STATUS))}")
            if isinstance(kind, str):
                if kind in seen_check_kinds:
                    errors.append(f"{task_id} has duplicate check metadata for {kind}")
                seen_check_kinds.add(kind)
            evidence = _expect_string_list(check.get("evidence", []), f"{task_id}.checks[{check_index}].evidence", errors)
            if check_status == "passed" and not evidence:
                errors.append(f"{task_id} passed {kind!r} check requires at least one evidence path")
            if check_status == "not_applicable" and not _is_string(check.get("reason")):
                errors.append(f"{task_id} not_applicable {kind!r} check requires a reason")
            for evidence_path in evidence:
                _path_target(evidence_path, feature_dir, f"{task_id}.checks[{check_index}].evidence", errors)
            checks.append(
                {
                    "kind": kind,
                    "status": check_status,
                    "evidence": sorted(evidence),
                    **({"reason": check["reason"].strip()} if _is_string(check.get("reason")) else {}),
                }
            )
        missing_check_metadata = sorted(set(required_checks) - seen_check_kinds)
        if missing_check_metadata:
            errors.append(f"{task_id} is missing check metadata for: {', '.join(missing_check_metadata)}")

        task_obj = {
            "id": task_id,
            "phase": phase,
            "summary": task.get("summary", "").strip() if _is_string(task.get("summary")) else "",
            "status": status,
            "owner_repo": owner_repo or "",
            "write_paths": sorted(normalized_write_paths),
            "refs": refs,
            "depends_on": sorted(dependencies),
            "handoffs": sorted(handoffs),
            "required_checks": sorted(required_checks),
            "checks": sorted(checks, key=lambda item: str(item.get("kind"))),
        }
        if _is_string(task.get("blocked_reason")):
            task_obj["blocked_reason"] = task["blocked_reason"].strip()
        tasks.append(task_obj)

    if len(tasks) != len(raw_tasks):
        # Invalid task IDs were skipped from the normalized representation.
        pass
    task_by_id = _task_map_for_dependencies(tasks)
    for task in tasks:
        task_id = task["id"]
        for dependency in task["depends_on"]:
            if dependency == task_id:
                errors.append(f"{task_id} cannot depend on itself")
            elif dependency not in task_by_id:
                errors.append(f"{task_id} depends on unknown task {dependency}")
            elif task_by_id[dependency]["phase"] > task["phase"]:
                errors.append(f"{task_id} cannot depend on later phase task {dependency}")

    # Validate coverage from each typed reference to the adjacent types carried
    # by that task. A multi-slice task only needs each ID to connect to at least
    # one relevant ID; unrelated IDs are not forced into a Cartesian product.
    for task in tasks:
        refs = task["refs"]
        link_checks: list[tuple[str, list[str], list[str]]] = []
        if refs["REQ"]:
            link_checks.extend(
                [(ui, ["REQ"], refs["REQ"]) for ui in refs["UI"]]
                + [(db, ["REQ"], refs["REQ"]) for db in refs["DB"]]
                + [(api, ["REQ"], refs["REQ"]) for api in refs["API"]]
            )
        if refs["UI"]:
            link_checks.extend(
                [(db, ["UI"], refs["UI"]) for db in refs["DB"]]
                + [(api, ["UI"], refs["UI"]) for api in refs["API"]]
            )
        if refs["DB"]:
            link_checks.extend((api, ["DB"], refs["DB"]) for api in refs["API"])
        for source, kinds, targets in link_checks:
            if not any((source, target) in links for target in targets):
                errors.append(
                    f"{task['id']} reference {source} has no explicit relationship link to task refs {targets}"
                )

    def matching_dependency(task: dict[str, Any], phase: int, ref_kind: str, ref_ids: list[str]) -> list[dict[str, Any]]:
        return [
            task_by_id[dependency]
            for dependency in task["depends_on"]
            if dependency in task_by_id
            and task_by_id[dependency]["phase"] == phase
            and set(task_by_id[dependency]["refs"][ref_kind]).intersection(ref_ids)
        ]

    for task in tasks:
        phase, refs = task["phase"], task["refs"]
        if phase == 5:
            for db_id in refs["DB"]:
                if not matching_dependency(task, 3, "DB", [db_id]):
                    errors.append(f"{task['id']} phase 5 DB reconciliation needs a direct phase 3 dependency for {db_id}")
            for api_id in refs["API"]:
                if not matching_dependency(task, 4, "API", [api_id]):
                    errors.append(f"{task['id']} phase 5 API reconciliation needs a direct phase 4 dependency for {api_id}")
        if phase == 6:
            for api_id in refs["API"]:
                contract_tasks = matching_dependency(task, 4, "API", [api_id])
                if not contract_tasks:
                    errors.append(f"{task['id']} phase 6 API {api_id} needs a direct matching phase 4 contract dependency")
                elif refs["REQ"] and not any(set(refs["REQ"]).intersection(item["refs"]["REQ"]) for item in contract_tasks):
                    errors.append(f"{task['id']} phase 6 API {api_id} has no REQ overlap with its phase 4 dependency")
            for db_id in refs["DB"]:
                schema_tasks = matching_dependency(task, 3, "DB", [db_id])
                if not schema_tasks:
                    errors.append(f"{task['id']} phase 6 DB {db_id} needs a direct matching phase 3 dependency")
        if phase == 7:
            required_api_uis = {
                ui_id
                for ui_id in refs["UI"]
                if catalog["UI"].get(ui_id, {}).get("requires_api") is True
            }
            if refs["API"] and not refs["UI"]:
                errors.append(f"{task['id']} phase 7 API work must reference the UI slice it integrates")
            if required_api_uis and not refs["API"]:
                errors.append(
                    f"{task['id']} phase 7 UI refs {sorted(required_api_uis)} require at least one API ref"
                )
            for ui_id in refs["UI"]:
                linked_apis = {api_id for api_id in refs["API"] if (api_id, ui_id) in links}
                if refs["API"] and not linked_apis:
                    errors.append(f"{task['id']} phase 7 UI {ui_id} has no explicit link to its API refs")
                for api_id in sorted(linked_apis):
                    implementation_tasks = matching_dependency(task, 6, "API", [api_id])
                    if not implementation_tasks:
                        errors.append(f"{task['id']} phase 7 UI {ui_id} needs a direct phase 6 dependency for API {api_id}")
                        continue
                    if not any("integration" in item["required_checks"] for item in implementation_tasks):
                        errors.append(f"{task['id']} phase 7 API {api_id} dependency must require an integration check")
                    if not any(ui_id in item["refs"]["UI"] for item in implementation_tasks):
                        errors.append(f"{task['id']} phase 7 API {api_id} dependency must cover UI {ui_id}")

    # Dependency graph cycle detection gives stable, useful diagnostics.
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(task_id: str, trail: list[str]) -> None:
        if task_id in visiting:
            cycle = trail[trail.index(task_id) :] + [task_id] if task_id in trail else [task_id]
            errors.append(f"dependency cycle: {' -> '.join(cycle)}")
            return
        if task_id in visited:
            return
        visiting.add(task_id)
        task = task_by_id.get(task_id)
        if task:
            for dependency in task["depends_on"]:
                if dependency in task_by_id:
                    visit(dependency, [*trail, task_id])
        visiting.discard(task_id)
        visited.add(task_id)

    for task_id in sorted(task_by_id):
        visit(task_id, [])

    if errors:
        raise ManifestError(errors)
    return {
        "path": manifest_path,
        "feature_dir": feature_dir,
        "workspace_root": workspace_root,
        "feature": {
            "slug": feature["slug"].strip(),
            "synthetic": synthetic,
            "prd": {"agreed": prd["agreed"], "evidence": prd_evidence.strip()},
        },
        "catalog": catalog,
        "links": links,
        "tasks": sorted(tasks, key=lambda task: (task["phase"], task["id"])),
        "task_by_id": task_by_id,
    }


def _quality_gate(manifest: dict[str, Any], task: dict[str, Any], check_dependencies: bool = True) -> dict[str, Any]:
    failures: list[str] = []
    if task["status"] == "blocked":
        failures.append(f"task is explicitly blocked: {task.get('blocked_reason', 'no reason recorded')}")
    if task["phase"] > 1 and not manifest["feature"]["prd"]["agreed"]:
        failures.append("PRD is not marked agreed")
    if not task["handoffs"]:
        failures.append("task has no handoff evidence path")

    check_by_kind = {check["kind"]: check for check in task["checks"]}
    for kind in task["required_checks"]:
        check = check_by_kind.get(kind)
        if check is None:
            failures.append(f"required {kind} check has no metadata")
        elif check["status"] != "passed":
            failures.append(f"required {kind} check status is {check['status']!r}, expected 'passed'")
        elif not check["evidence"]:
            failures.append(f"required {kind} check has no evidence")

    if check_dependencies:
        for dependency_id in task["depends_on"]:
            dependency = manifest["task_by_id"].get(dependency_id)
            if dependency is None:
                failures.append(f"dependency {dependency_id} does not exist")
            elif dependency["status"] != "complete":
                failures.append(f"dependency {dependency_id} status is {dependency['status']!r}")
            else:
                # Walk the complete dependency chain, not only the direct parent.
                dependency_gate = _quality_gate(manifest, dependency, check_dependencies=True)
                if dependency_gate["status"] != "passed":
                    failures.append(f"dependency {dependency_id} quality gate failed")

    return {
        "task_id": task["id"],
        "status": "passed" if not failures else "failed",
        "task_status": task["status"],
        "handoff_evidence": {
            "status": "present" if task["handoffs"] else "missing",
            "paths": task["handoffs"],
            "validation": "non-empty paths exist; content correctness is owned by the executor",
        },
        "required_checks": [
            {
                "kind": kind,
                "status": check_by_kind.get(kind, {}).get("status", "missing"),
                "evidence": check_by_kind.get(kind, {}).get("evidence", []),
            }
            for kind in task["required_checks"]
        ],
        "failures": failures,
    }


def _dependency_ancestors(task: dict[str, Any], task_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []

    def add(task_id: str) -> None:
        if task_id in seen or task_id not in task_by_id:
            return
        seen.add(task_id)
        ancestor = task_by_id[task_id]
        for dependency in ancestor["depends_on"]:
            add(dependency)
        result.append(ancestor)

    for dependency in task["depends_on"]:
        add(dependency)
    return result


def _context_allowlist(manifest: dict[str, Any], task: dict[str, Any]) -> list[str]:
    paths = {PHASE_SKILLS[task["phase"]]}
    source_tasks = [*_dependency_ancestors(task, manifest["task_by_id"]), task]
    for source_task in source_tasks:
        paths.update(source_task["handoffs"])
        for kind in REFERENCE_TYPES:
            for ref_id in source_task["refs"][kind]:
                entry = manifest["catalog"][kind].get(ref_id)
                if entry:
                    paths.add(entry["path"])
    return sorted(paths)


def _dependency_reasons(manifest: dict[str, Any], task: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    if task["status"] == "complete":
        gate = _quality_gate(manifest, task, check_dependencies=True)
        if gate["status"] != "passed":
            reasons.extend(f"quality gate: {failure}" for failure in gate["failures"])
        return reasons
    if task["status"] == "blocked":
        reasons.append(f"explicitly blocked: {task.get('blocked_reason', 'no reason recorded')}")
        return reasons
    if task["status"] == "in_progress":
        reasons.append("already in progress")
        return reasons
    if task["phase"] > 1 and not manifest["feature"]["prd"]["agreed"]:
        reasons.append("PRD agreement is required before phase 2 or later")
    for dependency_id in task["depends_on"]:
        dependency = manifest["task_by_id"][dependency_id]
        if dependency["status"] != "complete":
            reasons.append(f"dependency {dependency_id} status is {dependency['status']!r}")
        else:
            gate = _quality_gate(manifest, dependency, check_dependencies=True)
            if gate["status"] != "passed":
                reasons.append(f"dependency {dependency_id} quality gate failed")
    return sorted(set(reasons))


def _prerequisite_reasons(manifest: dict[str, Any], task: dict[str, Any]) -> list[str]:
    reasons: list[str] = []
    if task["phase"] > 1 and not manifest["feature"]["prd"]["agreed"]:
        reasons.append("PRD agreement is required before phase 2 or later")
    for dependency_id in task["depends_on"]:
        dependency = manifest["task_by_id"][dependency_id]
        if dependency["status"] != "complete":
            reasons.append(f"dependency {dependency_id} status is {dependency['status']!r}")
        else:
            gate = _quality_gate(manifest, dependency, check_dependencies=True)
            if gate["status"] != "passed":
                reasons.append(f"dependency {dependency_id} quality gate failed")
    return sorted(set(reasons))


def _normalize_repo_path(path: str) -> str:
    return "/".join(part for part in PurePosixPath(path).parts if part not in {"", "."}).casefold()


def _paths_overlap(left: str, right: str) -> bool:
    left_norm, right_norm = _normalize_repo_path(left), _normalize_repo_path(right)
    return (
        left_norm == right_norm
        or left_norm.startswith(right_norm + "/")
        or right_norm.startswith(left_norm + "/")
    )


def _batch_conflict(left: dict[str, Any], right: dict[str, Any]) -> str | None:
    if left["owner_repo"].casefold() != right["owner_repo"].casefold():
        return None
    left_paths, right_paths = left["write_paths"], right["write_paths"]
    if not left_paths or not right_paths:
        return (
            f"same owner repo {left['owner_repo']} requires explicit non-empty, disjoint write_paths "
            f"for both {left['id']} and {right['id']}"
        )
    overlaps = sorted(
        (left_path, right_path)
        for left_path in left_paths
        for right_path in right_paths
        if _paths_overlap(left_path, right_path)
    )
    if overlaps:
        left_path, right_path = overlaps[0]
        return f"same owner repo {left['owner_repo']} write_paths overlap ({left_path!r}, {right_path!r})"
    return None


def build_readiness(manifest: dict[str, Any], phase_filter: int | None = None) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    resumable: list[dict[str, Any]] = []
    all_tasks: list[dict[str, Any]] = []
    for task in manifest["tasks"]:
        reasons = _dependency_reasons(manifest, task)
        if task["status"] == "in_progress":
            readiness = "in_progress"
        else:
        readiness = "ready" if not reasons else "blocked"
        if task["status"] == "complete" and not reasons:
            readiness = "complete"
        record = {
            "id": task["id"],
            "phase": task["phase"],
            "summary": task["summary"],
            "status": task["status"],
            "readiness": readiness,
            "owner_repo": task["owner_repo"],
            "write_paths": task["write_paths"],
            "refs": task["refs"],
            "depends_on": task["depends_on"],
            "context_allowlist": _context_allowlist(manifest, task),
            "reasons": reasons,
        }
        if phase_filter is None or task["phase"] == phase_filter:
            all_tasks.append(record)
            if readiness == "ready":
                candidates.append(record)
            elif readiness == "in_progress":
                resumable.append(
                    {
                        **record,
                        "resume_blockers": _prerequisite_reasons(manifest, task),
                        "gate": _quality_gate(manifest, task),
                    }
                )
            elif readiness != "complete":
                blocked.append(record)

    candidates.sort(key=lambda item: (item["phase"], item["id"]))
    blocked.sort(key=lambda item: (item["phase"], item["id"]))
    resumable.sort(key=lambda item: (item["phase"], item["id"]))
    all_tasks.sort(key=lambda item: (item["phase"], item["id"]))

    # Greedy deterministic selection gives an inclusion-maximal safe batch:
    # each omitted ready task conflicts with at least one selected task.
    selected: list[dict[str, Any]] = []
    deferred: list[dict[str, Any]] = []
    for candidate in candidates:
        conflicts = [
            _batch_conflict(candidate, chosen)
            for chosen in selected
            if _batch_conflict(candidate, chosen) is not None
        ]
        if conflicts:
            deferred.append({"id": candidate["id"], "reasons": sorted(set(conflicts))})
        else:
            selected.append(candidate)

    by_phase: dict[int, list[str]] = defaultdict(list)
    for candidate in candidates:
        by_phase[candidate["phase"]].append(candidate["id"])
    ready_groups = [
        {
            "group_id": f"phase-{phase:02d}",
            "phase": phase,
            "wave": 1,
            "task_ids": sorted(task_ids),
            "parallel_with_other_groups": True,
        }
        for phase, task_ids in sorted(by_phase.items())
    ]
    ready_phases = sorted(by_phase)
    return {
        "ok": True,
        "command": "ready",
        "manifest": manifest["path"].relative_to(manifest["workspace_root"]).as_posix(),
        "synthetic_fixture": manifest["feature"]["synthetic"],
        "prd_agreed": manifest["feature"]["prd"]["agreed"],
        "phase_filter": phase_filter,
        "next_ready_phase": ready_phases[0] if ready_phases else None,
        "ready_phases": ready_phases,
        "reference_validation": {
            "checked": "catalog membership, declared relationship links, listed source path existence, and optional explicit anchors",
            "prose_relationships_inferred": False,
        },
        "ready_groups": ready_groups,
        "parallel_batch": [candidate["id"] for candidate in selected],
        "parallel_batch_tasks": selected,
        "deferred_ready_tasks": deferred,
        "blocked_tasks": blocked,
        "resume_tasks": resumable,
        "tasks": all_tasks,
    }


def _json_output(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return exit_code


def _default_manifest_path() -> Path:
    return Path(__file__).resolve().parent / "feature" / "workflow.json"


def _add_manifest_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("manifest", nargs="?", type=Path, default=None, help="manifest JSON (default: development-kit/feature/workflow.json)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and select GroApp Development Kit work from a JSON manifest.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="validate manifest schema, references, handoffs and dependencies")
    _add_manifest_argument(validate_parser)

    ready_parser = subparsers.add_parser("ready", help="list ready tasks, their bounded context and safe parallel batch")
    _add_manifest_argument(ready_parser)
    ready_parser.add_argument("--phase", type=int, choices=range(1, 8), help="include one phase only")

    gate_parser = subparsers.add_parser("gate", help="evaluate completion evidence for one task")
    gate_parser.add_argument("task_id", help="task ID to gate")
    _add_manifest_argument(gate_parser)

    resume_parser = subparsers.add_parser("resume", help="return bounded context and blockers for an in-progress task")
    resume_parser.add_argument("task_id", help="in-progress task ID to resume")
    _add_manifest_argument(resume_parser)

    args = parser.parse_args(argv)
    manifest_path = args.manifest or _default_manifest_path()
    try:
        manifest = load_manifest(manifest_path)
    except ManifestError as exc:
        return _json_output(
            {"ok": False, "command": args.command, "manifest": str(manifest_path), "errors": exc.errors},
            exit_code=2,
        )

    relative_manifest = manifest["path"].relative_to(manifest["workspace_root"]).as_posix()
    if args.command == "validate":
        return _json_output(
            {
                "ok": True,
                "command": "validate",
                "manifest": relative_manifest,
                "synthetic_fixture": manifest["feature"]["synthetic"],
                "task_count": len(manifest["tasks"]),
                "reference_counts": {kind: len(manifest["catalog"][kind]) for kind in REFERENCE_TYPES},
                "reference_validation": {
                    "checked": "catalog membership, declared relationship links, listed source path existence, and optional explicit anchors",
                    "prose_relationships_inferred": False,
                },
                "errors": [],
            }
        )

    if args.command == "ready":
        result = build_readiness(manifest, phase_filter=args.phase)
        return _json_output(result)

    task = manifest["task_by_id"].get(args.task_id)
    if task is None:
        return _json_output(
            {"ok": False, "command": "gate", "manifest": relative_manifest, "task_id": args.task_id, "errors": ["unknown task ID"]},
            exit_code=2,
        )
    if args.command == "resume":
        if task["status"] != "in_progress":
            return _json_output(
                {
                    "ok": False,
                    "command": "resume",
                    "manifest": relative_manifest,
                    "task_id": task["id"],
                    "task_status": task["status"],
                    "errors": ["resume requires task status 'in_progress'; reconcile status with the task owner first"],
                },
                exit_code=1,
            )
        blockers = _prerequisite_reasons(manifest, task)
        return _json_output(
            {
                "ok": True,
                "command": "resume",
                "manifest": relative_manifest,
                "synthetic_fixture": manifest["feature"]["synthetic"],
                "task_id": task["id"],
                "task_status": task["status"],
                "phase": task["phase"],
                "owner_repo": task["owner_repo"],
                "refs": task["refs"],
                "depends_on": task["depends_on"],
                "resume_allowed": not blockers,
                "resume_blockers": blockers,
                "context_allowlist": _context_allowlist(manifest, task),
                "quality_gate": _quality_gate(manifest, task),
            },
            exit_code=0,
        )
    gate = _quality_gate(manifest, task)
    return _json_output(
        {
            "ok": gate["status"] == "passed",
            "command": "gate",
            "manifest": relative_manifest,
            "synthetic_fixture": manifest["feature"]["synthetic"],
            **gate,
        },
        exit_code=0 if gate["status"] == "passed" else 1,
    )


if __name__ == "__main__":
    raise SystemExit(main())
