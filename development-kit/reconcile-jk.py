#!/usr/bin/env python3
"""Read-only reconciliation of a local task plan with a paginated JK snapshot.

The runner owns MCP access and exports a normalized JSON snapshot. This script
does not make network calls, change JK records, or write a mapping file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any


SCHEMA_VERSION = 1
TASK_ID = re.compile(r"^TASK-[A-Z0-9]+(?:-[A-Z0-9]+)*$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LOCAL_STATUSES = {"planned", "in_progress", "blocked", "complete"}
STATUS_SEMANTICS = {
    "planned": {"planned", "todo", "to-do"},
    "in_progress": {"in-progress", "on-progress"},
    "blocked": {"blocked", "blocker", "block"},
    "complete": {"complete", "completed", "done"},
}


class InputError(ValueError):
    """Raised for malformed, inconsistent, or unsafe input."""


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _read_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {label} JSON at {path}: {exc}") from exc


def _expect_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{label} must be a JSON object")
    return value


def _scope_value(task: dict[str, Any], snake: str, camel: str) -> Any:
    return task.get(snake, task.get(camel))


def _check_task_scope(task: dict[str, Any], workspace_id: str, list_id: str, label: str) -> None:
    item_workspace = _scope_value(task, "workspace_id", "workspaceId")
    item_list = _scope_value(task, "list_id", "listId")
    if item_workspace is not None and item_workspace != workspace_id:
        raise InputError(f"{label} workspace_id does not match snapshot scope")
    if item_list is not None and item_list != list_id:
        raise InputError(f"{label} list_id does not match snapshot scope")


def _load_snapshot(path: Path) -> dict[str, Any]:
    raw = _expect_object(_read_json(path, "snapshot"), "snapshot")
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise InputError(f"snapshot schema_version must be {SCHEMA_VERSION}")
    workspace_id, list_id = raw.get("workspace_id"), raw.get("list_id")
    if not _non_empty_string(workspace_id) or not _non_empty_string(list_id):
        raise InputError("snapshot requires non-empty workspace_id and list_id")
    provenance_raw = raw.get("provenance", {})
    provenance = _expect_object(provenance_raw, "snapshot.provenance")
    for key in ("observed_at", "source", "freshness"):
        if provenance.get(key) is not None and not isinstance(provenance.get(key), str):
            raise InputError(f"snapshot.provenance.{key} must be a string")
    provenance = {key: provenance.get(key) for key in ("observed_at", "source", "freshness")}
    if any(value is not None and not value.strip() for value in provenance.values() if isinstance(value, str)):
        raise InputError("snapshot.provenance values must not be empty strings")

    pages = raw.get("pages")
    if not isinstance(pages, list) or not pages:
        raise InputError("snapshot.pages must be a non-empty array of paginated list results")

    listed: dict[str, dict[str, Any]] = {}
    truncations: list[bool] = []
    for page_number, raw_page in enumerate(pages, start=1):
        page = _expect_object(raw_page, f"snapshot.pages[{page_number - 1}]")
        truncated = page.get("truncated")
        if not isinstance(truncated, bool):
            raise InputError(f"snapshot.pages[{page_number - 1}].truncated must be a boolean")
        truncations.append(truncated)
        entries = page.get("tasks", page.get("items"))
        if not isinstance(entries, list):
            raise InputError(f"snapshot.pages[{page_number - 1}].tasks must be an array")
        for item_number, raw_task in enumerate(entries):
            label = f"snapshot.pages[{page_number - 1}].tasks[{item_number}]"
            task = _expect_object(raw_task, label)
            graph_id, title = task.get("id"), task.get("title")
            if not _non_empty_string(graph_id) or not _non_empty_string(title):
                raise InputError(f"{label} requires non-empty id and title")
            if graph_id in listed:
                raise InputError(f"duplicate JK task id in snapshot pages: {graph_id}")
            _check_task_scope(task, workspace_id, list_id, label)
            listed[graph_id] = task

    if any(flag is False for flag in truncations[:-1]):
        raise InputError("a page before the last page has truncated=false; pagination order is inconsistent")
    list_complete = truncations[-1] is False

    raw_details = raw.get("details", [])
    if not isinstance(raw_details, list):
        raise InputError("snapshot.details must be an array when provided")
    details: dict[str, dict[str, Any]] = {}
    for index, raw_detail in enumerate(raw_details):
        label = f"snapshot.details[{index}]"
        detail = _expect_object(raw_detail, label)
        graph_id = detail.get("id")
        if not _non_empty_string(graph_id):
            raise InputError(f"{label}.id must be a non-empty string")
        if graph_id in details:
            raise InputError(f"duplicate JK task id in snapshot details: {graph_id}")
        _check_task_scope(detail, workspace_id, list_id, label)
        details[graph_id] = detail

    raw_pre_reviewed = raw.get("pre_reviewed_mappings", {})
    if not isinstance(raw_pre_reviewed, dict):
        raise InputError("snapshot.pre_reviewed_mappings must be an object keyed by TASK IDs")
    pre_reviewed: dict[str, str] = {}
    for task_id, graph_id in raw_pre_reviewed.items():
        if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
            raise InputError(f"snapshot.pre_reviewed_mappings has invalid task ID: {task_id!r}")
        if not _non_empty_string(graph_id):
            raise InputError(f"snapshot.pre_reviewed_mappings.{task_id} must be a non-empty graph ID")
        pre_reviewed[task_id] = graph_id.strip()

    return {
        "workspace_id": workspace_id.strip(),
        "list_id": list_id.strip(),
        "provenance": provenance,
        "pages": len(pages),
        "listed": listed,
        "details": details,
        "list_complete": list_complete,
        "pre_reviewed_mappings": pre_reviewed,
    }


def _load_mapping(path: Path | None, workspace_id: str, list_id: str) -> dict[str, str]:
    if path is None:
        return {}
    data = _expect_object(_read_json(path, "mapping"), "mapping")
    if data.get("workspace_id") != workspace_id:
        raise InputError("mapping workspace_id does not match snapshot scope")
    if data.get("list_id") != list_id:
        raise InputError("mapping list_id does not match snapshot scope")
    tasks = data.get("tasks")
    if not isinstance(tasks, dict):
        raise InputError("mapping.tasks must be an object keyed by TASK IDs")
    mapping: dict[str, str] = {}
    for task_id, graph_id in tasks.items():
        if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
            raise InputError(f"mapping.tasks has invalid task ID: {task_id!r}")
        if not _non_empty_string(graph_id):
            raise InputError(f"mapping.tasks.{task_id} must be a non-empty JK graph ID")
        mapping[task_id] = graph_id.strip()
    return mapping


def _load_plan(
    manifest_path: Path | None,
    planned_id_groups: list[list[str]] | None,
    slug_arg: str | None,
) -> tuple[str, list[str], dict[str, Any], dict[str, list[str]], Path | None]:
    local_statuses: dict[str, Any] = {}
    handoffs: dict[str, list[str]] = {}
    manifest_dir: Path | None = None

    if manifest_path is not None:
        raw = _expect_object(_read_json(manifest_path, "manifest"), "manifest")
        feature = _expect_object(raw.get("feature"), "manifest.feature")
        slug = feature.get("slug")
        if not _non_empty_string(slug) or not SLUG.fullmatch(slug.strip()):
            raise InputError("manifest.feature.slug must be a lowercase kebab-case slug")
        slug = slug.strip()
        if slug_arg is not None and slug_arg != slug:
            raise InputError("--slug does not match manifest.feature.slug")
        raw_tasks = raw.get("tasks")
        if not isinstance(raw_tasks, list):
            raise InputError("manifest.tasks must be an array")
        planned: list[str] = []
        for index, raw_task in enumerate(raw_tasks):
            task = _expect_object(raw_task, f"manifest.tasks[{index}]")
            task_id = task.get("id")
            if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
                raise InputError(f"manifest.tasks[{index}].id is not a valid TASK ID")
            if task_id in local_statuses:
                raise InputError(f"manifest has duplicate task ID: {task_id}")
            planned.append(task_id)
            local_statuses[task_id] = task.get("status")
            raw_handoffs = task.get("handoffs", [])
            if not isinstance(raw_handoffs, list) or any(not isinstance(item, str) for item in raw_handoffs):
                raise InputError(f"manifest.tasks[{index}].handoffs must be an array of paths")
            handoffs[task_id] = [item for item in raw_handoffs if item.strip()]
        manifest_dir = manifest_path.resolve().parent
        return slug, planned, local_statuses, handoffs, manifest_dir

    if planned_id_groups is None:
        raise InputError("provide --manifest or --planned-ids")
    if not _non_empty_string(slug_arg) or not SLUG.fullmatch(slug_arg.strip()):
        raise InputError("--slug is required with --planned-ids and must be lowercase kebab-case")
    planned: list[str] = []
    for group in planned_id_groups:
        for raw_id in group:
            planned.extend(part.strip() for part in raw_id.split(",") if part.strip())
    for task_id in planned:
        if not TASK_ID.fullmatch(task_id):
            raise InputError(f"invalid planned task ID: {task_id!r}")
    if not planned:
        raise InputError("--planned-ids requires at least one TASK ID")
    if len(planned) != len(set(planned)):
        raise InputError("--planned-ids contains duplicate task IDs")
    return slug_arg.strip(), planned, local_statuses, handoffs, None


def _status_text(raw: Any) -> str | None:
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    if isinstance(raw, dict):
        for key in ("semantic", "category", "name", "label", "status"):
            value = raw.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _status_semantic(raw: Any) -> str | None:
    text = _status_text(raw)
    if text is None:
        return None
    token = re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")
    for semantic, aliases in STATUS_SEMANTICS.items():
        if token in aliases:
            return semantic
    return None


def _marker_text(value: Any, slug: str, task_id: str) -> bool:
    return isinstance(value, str) and f"[{slug}/{task_id}]" in value


def _has_any_stable_marker(value: Any) -> bool:
    return isinstance(value, str) and re.search(r"\[[a-z0-9]+(?:-[a-z0-9]+)*/TASK-[A-Z0-9]+(?:-[A-Z0-9]+)*\]", value) is not None


def _explicit_scope_matches(task: dict[str, Any], workspace_id: str, list_id: str) -> bool:
    return (
        _scope_value(task, "workspace_id", "workspaceId") == workspace_id
        and _scope_value(task, "list_id", "listId") == list_id
    )


def _artifact_target(raw: str, feature_dir: Path, label: str) -> tuple[str, bool]:
    if not _non_empty_string(raw):
        raise InputError(f"{label} must be a non-empty relative path")
    path_part = raw.strip().split("#", 1)[0]
    if not path_part or "\\" in path_part:
        raise InputError(f"{label} must use a relative path with forward slashes: {raw!r}")
    posix = PurePosixPath(path_part)
    windows = PureWindowsPath(path_part)
    if posix.is_absolute() or windows.is_absolute() or windows.drive or ".." in posix.parts or not posix.parts:
        raise InputError(f"{label} must stay inside the feature directory: {raw!r}")
    root = feature_dir.resolve()
    target = (root / Path(*posix.parts)).resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise InputError(f"{label} resolves outside the feature directory: {raw!r}") from exc
    return path_part, target.is_file()


def _artifact_report(
    planned: list[str],
    handoffs: dict[str, list[str]],
    explicit_artifacts: list[tuple[str, str]],
    artifact_paths: list[str],
    feature_dir: Path | None,
) -> list[dict[str, Any]]:
    if not handoffs and not explicit_artifacts and not artifact_paths:
        return []
    if feature_dir is None:
        raise InputError("--feature-dir is required for artifact checks without --manifest")
    artifacts: list[tuple[str | None, str]] = []
    for task_id, paths in handoffs.items():
        artifacts.extend((task_id, path) for path in paths)
    for task_id, path in explicit_artifacts:
        if task_id not in planned:
            raise InputError(f"--artifact task {task_id} is not in the planned task set")
        artifacts.append((task_id, path))
    artifacts.extend((None, path) for path in artifact_paths)

    seen: set[tuple[str | None, str]] = set()
    result: list[dict[str, Any]] = []
    for task_id, path in artifacts:
        key = (task_id, path)
        if key in seen:
            continue
        seen.add(key)
        label = f"artifact for {task_id}" if task_id else "artifact path"
        normalized, available = _artifact_target(path, feature_dir, label)
        result.append({"task_id": task_id, "path": normalized, "available": available})
    return result


def _reconcile_task(
    task_id: str,
    slug: str,
    local_status: Any,
    graph_id: str | None,
    pre_reviewed_id: str | None,
    duplicate_target: bool,
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    listed = snapshot["listed"]
    details = snapshot["details"]
    marker = f"[{slug}/{task_id}]"
    candidate_ids = sorted(
        graph_task_id
        for graph_task_id, task in listed.items()
        if _marker_text(task.get("title"), slug, task_id)
    )

    effective_id = graph_id or pre_reviewed_id
    attestation_matches = pre_reviewed_id is not None and (graph_id is None or graph_id == pre_reviewed_id)
    chosen_id: str | None = None
    mapping_state = "unmapped"
    marker_state = "unmapped"
    if duplicate_target:
        mapping_state = "duplicate_target"
    elif graph_id is not None and pre_reviewed_id is not None and graph_id != pre_reviewed_id:
        mapping_state = "stale"
    elif effective_id is not None:
        list_task = listed.get(effective_id)
        detail = details.get(effective_id)
        if list_task is None:
            mapping_state = "unknown" if not snapshot["list_complete"] else "stale"
        elif detail is None:
            mapping_state = "unverified"
            chosen_id = effective_id
        else:
            titles = [list_task.get("title"), detail.get("title")]
            has_wrong_marker = any(
                _has_any_stable_marker(title) and not _marker_text(title, slug, task_id)
                for title in titles
            )
            title_mismatch = bool(detail.get("title")) and detail.get("title") != list_task.get("title")
            explicit_scope = (
                _explicit_scope_matches(list_task, snapshot["workspace_id"], snapshot["list_id"])
                and _explicit_scope_matches(detail, snapshot["workspace_id"], snapshot["list_id"])
            )
            list_marker = _marker_text(list_task.get("title"), slug, task_id)
            detail_marker = _marker_text(detail.get("title"), slug, task_id)
            if has_wrong_marker:
                mapping_state = "stale"
                marker_state = "conflict"
            elif title_mismatch:
                mapping_state = "unverified"
                marker_state = "conflict"
            elif not explicit_scope:
                mapping_state = "unverified"
                marker_state = "legacy_unmarked" if not list_marker and not detail_marker else "candidate_unverified"
            elif list_marker and (detail.get("title") is None or detail_marker):
                mapping_state = "verified"
            elif not list_marker and not detail_marker and attestation_matches:
                mapping_state = "pre_reviewed"
                marker_state = "legacy_unmarked"
            else:
                mapping_state = "unverified"
                marker_state = "legacy_unmarked" if not list_marker and not detail_marker else "candidate_unverified"
            chosen_id = effective_id

    if len(candidate_ids) > 1:
        marker_state = "ambiguous"
    elif len(candidate_ids) == 0:
        if effective_id is not None and effective_id in listed and marker_state != "conflict":
            list_task = listed[effective_id]
            detail = details.get(effective_id, {})
            titles = (list_task.get("title"), detail.get("title"))
            if any(_has_any_stable_marker(title) for title in titles):
                marker_state = "conflict"
            elif mapping_state in {"verified", "pre_reviewed", "unverified"}:
                marker_state = "legacy_unmarked"
            else:
                marker_state = "missing" if snapshot["list_complete"] else "unknown"
        elif marker_state != "conflict":
            marker_state = "missing" if snapshot["list_complete"] else "unknown"
    elif not snapshot["list_complete"]:
        marker_state = "incomplete"
    else:
        candidate_id = candidate_ids[0]
        candidate_task = listed[candidate_id]
        detail = details.get(candidate_id)
        detail_confirms = (
            detail is not None
            and _explicit_scope_matches(candidate_task, snapshot["workspace_id"], snapshot["list_id"])
            and _explicit_scope_matches(detail, snapshot["workspace_id"], snapshot["list_id"])
            and (not detail.get("title") or _marker_text(detail.get("title"), slug, task_id))
        )
        if detail_confirms:
            marker_state = "unique_match"
            if graph_id is None and pre_reviewed_id is None:
                chosen_id = candidate_id
        elif marker_state != "conflict":
            marker_state = "candidate_unverified"

    verified_id = chosen_id if mapping_state in {"verified", "pre_reviewed"} or (graph_id is None and pre_reviewed_id is None and marker_state == "unique_match") else None
    selected_task = listed.get(chosen_id) if chosen_id else None
    selected_detail = details.get(chosen_id) if chosen_id else None
    raw_jk_status = None
    trusted_status = mapping_state in {"verified", "pre_reviewed"} or (graph_id is None and pre_reviewed_id is None and marker_state == "unique_match")
    if selected_task is not None and trusted_status:
        raw_jk_status = selected_detail.get("status") if selected_detail and "status" in selected_detail else selected_task.get("status")
    jk_semantic = _status_semantic(raw_jk_status)
    local_semantic = local_status if isinstance(local_status, str) and local_status in LOCAL_STATUSES else None
    if local_status is None:
        comparison = "not_provided"
    elif local_semantic is None or jk_semantic is None:
        comparison = "unknown"
    else:
        comparison = "same" if local_semantic == jk_semantic else "different"

    return {
        "task_id": task_id,
        "marker": marker,
        "marker_state": marker_state,
        "candidate_ids": candidate_ids,
        "mapped_graph_id": graph_id,
        "pre_reviewed_graph_id": pre_reviewed_id,
        "mapping_state": mapping_state,
        "verified_graph_id": verified_id,
        "local_status": local_status,
        "local_status_semantic": local_semantic,
        "jk_status": raw_jk_status,
        "jk_status_semantic": jk_semantic,
        "status_comparison": comparison,
    }


def reconcile(
    slug: str,
    planned: list[str],
    local_statuses: dict[str, Any],
    handoffs: dict[str, list[str]],
    snapshot: dict[str, Any],
    mapping: dict[str, str],
    feature_dir: Path | None,
    explicit_artifacts: list[tuple[str, str]],
    artifact_paths: list[str],
) -> dict[str, Any]:
    target_counts: dict[str, int] = {}
    for graph_id in mapping.values():
        target_counts[graph_id] = target_counts.get(graph_id, 0) + 1

    task_results = [
        _reconcile_task(
            task_id,
            slug,
            local_statuses.get(task_id),
            mapping.get(task_id),
            snapshot["pre_reviewed_mappings"].get(task_id),
            mapping.get(task_id) is not None and target_counts[mapping[task_id]] > 1,
            snapshot,
        )
        for task_id in planned
    ]
    result_by_id = {item["task_id"]: item for item in task_results}
    stale_mappings = sorted(
        task_id
        for task_id, item in result_by_id.items()
        if item["mapped_graph_id"] is not None and item["mapping_state"] == "stale"
    )
    ambiguous = sorted(task_id for task_id, item in result_by_id.items() if item["marker_state"] == "ambiguous")
    missing = sorted(task_id for task_id, item in result_by_id.items() if item["marker_state"] == "missing")
    unknown = sorted(
        task_id
        for task_id, item in result_by_id.items()
        if item["marker_state"] in {"unknown", "incomplete"} or item["mapping_state"] == "unknown"
    )
    unverified = sorted(
        task_id
        for task_id, item in result_by_id.items()
        if item["mapping_state"] == "unverified"
        or (
            item["mapping_state"] not in {"verified", "pre_reviewed"}
            and item["marker_state"] in {"candidate_unverified", "legacy_unmarked"}
        )
    )
    verified_ids = {
        task_id: item["verified_graph_id"]
        for task_id, item in result_by_id.items()
        if item["verified_graph_id"] is not None
    }
    out_of_scope_mapping_ids = sorted(set(mapping) - set(planned))
    artifact_results = _artifact_report(planned, handoffs, explicit_artifacts, artifact_paths, feature_dir)

    return {
        "ok": True,
        "command": "reconcile",
        "scope": {"workspace_id": snapshot["workspace_id"], "list_id": snapshot["list_id"]},
        "feature": {"slug": slug, "planned_task_ids": planned},
        "snapshot": {
            "provenance": snapshot["provenance"],
            "pre_reviewed_mappings": snapshot["pre_reviewed_mappings"],
            "page_count": snapshot["pages"],
            "listed_task_count": len(snapshot["listed"]),
            "detail_count": len(snapshot["details"]),
            "list_complete": snapshot["list_complete"],
            "absence_conclusive": snapshot["list_complete"],
            "details_complete": all(task_id in snapshot["details"] for task_id in snapshot["listed"]),
        },
        "tasks": task_results,
        "summary": {
            "verified_ids": verified_ids,
            "ambiguous": ambiguous,
            "missing": missing,
            "stale_mappings": stale_mappings,
            "unverified": unverified,
            "unknown": unknown,
            "out_of_scope_mapping_ids": out_of_scope_mapping_ids,
        },
        "artifacts": artifact_results,
        "writes_performed": False,
        "warnings": [] if all(snapshot["provenance"].get(key) for key in ("observed_at", "source", "freshness")) else [
            "snapshot provenance is partial; observed_at, source, and freshness should be recorded"
        ],
    }


def _parse_explicit_artifact(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise InputError("--artifact must use TASK-ID=relative/path")
    task_id, path = value.split("=", 1)
    if not TASK_ID.fullmatch(task_id):
        raise InputError(f"--artifact has invalid TASK ID: {task_id!r}")
    if not _non_empty_string(path):
        raise InputError("--artifact path must be non-empty")
    return task_id, path


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="normalized JSON export of paginated JK list/detail reads")
    parser.add_argument("--mapping", type=Path, help="existing jk-work.local.json to compare (read-only)")
    plan = parser.add_mutually_exclusive_group()
    plan.add_argument("--manifest", type=Path, help="local workflow.json; only task IDs, statuses and handoffs are read")
    plan.add_argument("--planned-ids", nargs="+", action="append", metavar="TASK-ID", help="planned task IDs; repeat or comma-separate values")
    parser.add_argument("--slug", help="feature slug, required with --planned-ids")
    parser.add_argument("--feature-dir", type=Path, help="base directory for explicit artifact paths")
    parser.add_argument("--artifact", action="append", default=[], metavar="TASK-ID=PATH", help="check one task-associated relative artifact path")
    parser.add_argument("--artifact-path", action="append", default=[], metavar="PATH", help="check a relative artifact path without task association")
    parser.add_argument("--self-check", action="store_true", help="run synthetic local checks; performs no JK calls")
    return parser


def _self_check() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def record(name: str, condition: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(condition), "detail": detail})

    with tempfile.TemporaryDirectory(prefix="reconcile-jk-") as temp:
        feature_dir = Path(temp)
        (feature_dir / "04-api-contract.md").write_text("fixture", encoding="utf-8")
        listed = {
            "graph-04": {"id": "graph-04", "title": "[sample/TASK-04] Contract", "status": "on-progress", "listId": "list-1", "workspace_id": "workspace-1"},
            "graph-05a": {"id": "graph-05a", "title": "[sample/TASK-05] Plan A", "status": "todo", "listId": "list-1", "workspace_id": "workspace-1"},
            "graph-05b": {"id": "graph-05b", "title": "[sample/TASK-05] Plan B", "status": "completed", "listId": "list-1", "workspace_id": "workspace-1"},
            "graph-07": {"id": "graph-07", "title": "Legacy blocker record", "status": "Blocker", "listId": "list-1", "workspace_id": "workspace-1"},
        }
        details = {
            graph_id: {"id": graph_id, "title": task["title"], "status": task["status"], "listId": "list-1", "workspace_id": "workspace-1"}
            for graph_id, task in listed.items()
        }
        snapshot_document = {
            "schema_version": SCHEMA_VERSION,
            "provenance": {"observed_at": "fixture", "source": "synthetic self-check", "freshness": "synthetic"},
            "workspace_id": "workspace-1",
            "list_id": "list-1",
            "pages": [{"truncated": False, "tasks": list(listed.values())}],
            "details": list(details.values()),
            "pre_reviewed_mappings": {"TASK-07": "graph-07"},
        }
        snapshot_path = feature_dir / "snapshot.json"
        snapshot_path.write_text(json.dumps(snapshot_document), encoding="utf-8")
        snapshot = _load_snapshot(snapshot_path)
        mapping_path = feature_dir / "jk-work.local.json"
        mapping_document = {
            "workspace_id": "workspace-1",
            "list_id": "list-1",
            "tasks": {"TASK-04": "graph-04", "TASK-07": "graph-07"},
        }
        mapping_path.write_text(json.dumps(mapping_document), encoding="utf-8")
        before = mapping_path.read_bytes()
        mapping = _load_mapping(mapping_path, "workspace-1", "list-1")
        local = {"TASK-04": "in_progress", "TASK-05": "planned", "TASK-06": "planned", "TASK-07": "blocked"}
        plan = ["TASK-04", "TASK-05", "TASK-06", "TASK-07"]
        first = reconcile("sample", plan, local, {}, snapshot, mapping, feature_dir, [], ["04-api-contract.md", "05-spesifikasi-plan.md"])
        second = reconcile("sample", plan, local, {}, snapshot, mapping, feature_dir, [], ["04-api-contract.md", "05-spesifikasi-plan.md"])
        first_json = json.dumps(first, sort_keys=True)
        record("legacy_mapping_verified_without_mutation", mapping.get("TASK-04") == "graph-04" and mapping_path.read_bytes() == before and first["summary"]["verified_ids"].get("TASK-04") == "graph-04", "legacy mapping file is read-only and its ID is verified")
        legacy_task = next(item for item in first["tasks"] if item["task_id"] == "TASK-07")
        record("pre_reviewed_unmarked_mapping_is_preserved", legacy_task["mapping_state"] == "pre_reviewed" and legacy_task["marker_state"] == "legacy_unmarked" and legacy_task["verified_graph_id"] == "graph-07", "explicitly pre-reviewed graph ID is valid without a marker")
        record("verified_legacy_mapping_not_unverified", "TASK-07" not in first["summary"]["unverified"], "verified pre-reviewed mapping is excluded from unverified summary")
        record("duplicate_marker_is_ambiguous", first["summary"]["ambiguous"] == ["TASK-05"], "two exact markers remain ambiguous")
        record("complete_absence_is_missing", first["summary"]["missing"] == ["TASK-06"], "missing is reported only from a complete list")
        record("status_semantics_compare", first["tasks"][0]["status_comparison"] == "same" and first["tasks"][0]["jk_status_semantic"] == "in_progress", "on-progress maps to in_progress")
        record("blocker_semantics_compare", legacy_task["status_comparison"] == "same" and legacy_task["jk_status_semantic"] == "blocked", "Blocker maps to blocked")
        artifacts = {item["path"]: item["available"] for item in first["artifacts"]}
        record("artifact_gap_reported", artifacts == {"04-api-contract.md": True, "05-spesifikasi-plan.md": False}, "existing and missing local handoffs are distinguished")
        record("report_is_idempotent", first_json == json.dumps(second, sort_keys=True), "same inputs produce byte-stable JSON data")

        incomplete_document = dict(snapshot_document)
        incomplete_document["pages"] = [dict(snapshot_document["pages"][0], truncated=True)]
        incomplete_path = feature_dir / "incomplete-snapshot.json"
        incomplete_path.write_text(json.dumps(incomplete_document), encoding="utf-8")
        incomplete = _load_snapshot(incomplete_path)
        partial = reconcile("sample", ["TASK-06"], {"TASK-06": "planned"}, {}, incomplete, {}, feature_dir, [], [])
        record("incomplete_pagination_is_unknown", partial["tasks"][0]["marker_state"] == "unknown" and partial["summary"]["missing"] == [], "an incomplete page never produces a no-match conclusion")

    return {"ok": all(check["passed"] for check in checks), "command": "self-check", "checks": checks, "writes_performed": False}


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.self_check:
        if any((args.snapshot, args.mapping, args.manifest, args.planned_ids, args.slug, args.feature_dir, args.artifact, args.artifact_path)):
            parser.error("--self-check cannot be combined with reconciliation inputs")
        output = _self_check()
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if output["ok"] else 1
    if args.snapshot is None:
        parser.error("--snapshot is required")
    if (args.manifest is None) == (args.planned_ids is None):
        parser.error("provide exactly one of --manifest or --planned-ids")
    try:
        slug, planned, local_statuses, handoffs, manifest_dir = _load_plan(args.manifest, args.planned_ids, args.slug)
        snapshot = _load_snapshot(args.snapshot)
        mapping = _load_mapping(args.mapping, snapshot["workspace_id"], snapshot["list_id"])
        explicit_artifacts = [_parse_explicit_artifact(value) for value in args.artifact]
        feature_dir = args.feature_dir or manifest_dir
        output = reconcile(
            slug,
            planned,
            local_statuses,
            handoffs,
            snapshot,
            mapping,
            feature_dir,
            explicit_artifacts,
            args.artifact_path,
        )
    except InputError as exc:
        print(json.dumps({"ok": False, "command": "reconcile", "error": str(exc), "writes_performed": False}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
