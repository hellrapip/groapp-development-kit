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


SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
REFERENCE_TYPES = ("REQ", "UI", "DB", "API")
TASK_STATUS = {"planned", "in_progress", "blocked", "complete"}
CHECK_KINDS = {"build", "lint", "test", "migration", "integration"}
CHECK_STATUS = {"passed", "failed", "not_run", "blocked", "not_applicable"}
APPROVAL_KINDS = {"ddl_officer", "jk_peer_review", "seed_role_data"}
APPROVAL_STATUS = {"approved", "completed", "pending", "rejected", "unknown"}
APPROVAL_SUCCESS = {
    "ddl_officer": "approved",
    "jk_peer_review": "completed",
    "seed_role_data": "approved",
}
REPO_ALIAS_PATTERN = re.compile(r"^[a-z][a-z0-9_-]*$")
REVISION_PATTERN = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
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
TASK_KEYS_V1 = {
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
TASK_KEYS_V2 = {
    "id",
    "phase",
    "summary",
    "status",
    "owner_repo",
    "owner_repos",
    "write_paths",
    "refs",
    "depends_on",
    "inputs",
    "expected_outputs",
    "deliverables",
    "repo_evidence",
    "required_approvals",
    "approvals",
    "required_checks",
    "required_checks_by_repo",
    "checks",
    "blocked_reason",
}
TOP_LEVEL_KEYS_V1 = {"schema_version", "feature", "reference_catalog", "reference_links", "tasks"}
TOP_LEVEL_KEYS_V2 = TOP_LEVEL_KEYS_V1 | {"repositories"}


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


def _safe_repo_root(raw: Any, label: str, workspace_root: Path, errors: list[str]) -> tuple[str, Path] | None:
    """Resolve a workspace-relative repository root without requiring it to exist yet."""
    if not _is_string(raw):
        errors.append(f"{label} must be a non-empty workspace-relative path")
        return None
    value = raw.strip()
    if "\\" in value:
        errors.append(f"{label} must use forward slashes: {value!r}")
        return None
    if value == ".":
        normalized = "."
        target = workspace_root.resolve()
    else:
        normalized_path = _safe_relative_path(value, label, errors)
        if normalized_path is None:
            return None
        normalized = normalized_path
        target = (workspace_root / Path(*PurePosixPath(normalized).parts)).resolve()
    try:
        target.relative_to(workspace_root.resolve())
    except ValueError:
        errors.append(f"{label} resolves outside the workspace root: {value!r}")
        return None
    return normalized, target


def _safe_repo_file(raw: Any, label: str, errors: list[str]) -> str | None:
    """Validate a repo-relative file path without checking future outputs during readiness."""
    normalized = _safe_relative_path(raw, label, errors)
    if normalized is not None and "#" in normalized:
        errors.append(f"{label} must identify a file, not an anchor: {normalized!r}")
        return None
    return normalized


def _repo_target(manifest: dict[str, Any], repo: str, path: str) -> Path | None:
    root = manifest["repositories"].get(repo)
    if root is None:
        return None
    target = (root / Path(*PurePosixPath(path).parts)).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return None
    return target


def _file_has_substantive_content(path: Path) -> tuple[bool, str]:
    """Reject empty and placeholder-only declared outputs without running repository tools."""
    try:
        if not path.is_file():
            return False, "is missing or is not a file"
        if path.stat().st_size == 0:
            return False, "is empty"
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeError:
            return True, ""
    except OSError as exc:
        return False, f"cannot be read ({exc})"
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    meaningful = [
        line for line in lines
        if not re.fullmatch(r"#{1,6}\s+.*", line)
        and not re.fullmatch(r"<!--.*-->", line)
    ]
    if not meaningful:
        return False, "contains no substantive content"
    placeholder_line = re.compile(
        r"^(?:[-*+>\s`*_#.:;!?()\[\]{}<>/\\|~]+|"
        r"todo|tbd|placeholder|lorem ipsum|coming soon|fill (?:this|it) in|not yet|wip|n/?a)$",
        re.IGNORECASE,
    )
    if all(placeholder_line.fullmatch(line) for line in meaningful):
        return False, "contains placeholder-only content"
    return True, ""


def _evidence_paths_valid(paths: list[str], feature_dir: Path) -> tuple[bool, str | None]:
    for evidence_path in paths:
        path_part = evidence_path.split("#", 1)[0]
        normalized = PurePosixPath(path_part)
        target = (feature_dir / Path(*normalized.parts)).resolve()
        try:
            target.relative_to(feature_dir.resolve())
        except ValueError:
            return False, f"evidence path resolves outside the feature record: {evidence_path!r}"
        valid, reason = _file_has_substantive_content(target)
        if not valid:
            return False, f"evidence {evidence_path!r} {reason}"
    return True, None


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

    if not isinstance(data, dict):
        raise ManifestError(["manifest must be an object"])
    schema_version = data.get("schema_version")
    allowed_top_level = (
        TOP_LEVEL_KEYS_V1 if schema_version == LEGACY_SCHEMA_VERSION else TOP_LEVEL_KEYS_V2
    )
    root_obj = _expect_object(data, "manifest", errors, allowed_top_level)
    if root_obj is None:
        raise ManifestError(errors)
    if schema_version not in {LEGACY_SCHEMA_VERSION, SCHEMA_VERSION}:
        errors.append(f"schema_version must be {LEGACY_SCHEMA_VERSION} (legacy read-only) or {SCHEMA_VERSION}")

    workspace_root = _find_workspace_root(manifest_path)
    if workspace_root is None:
        errors.append("cannot find workspace root containing AGENTS.md and .agents/skills")
        workspace_root = manifest_path.parent.resolve()
    feature_dir = manifest_path.parent.resolve()

    repositories: dict[str, Path] = {}
    if schema_version == SCHEMA_VERSION:
        raw_repositories = root_obj.get("repositories")
        if not isinstance(raw_repositories, dict) or not raw_repositories:
            errors.append("schema v2 requires a non-empty repositories object")
            raw_repositories = {}
        for alias, raw_repository in sorted(raw_repositories.items()):
            if not isinstance(alias, str) or not REPO_ALIAS_PATTERN.fullmatch(alias):
                errors.append(f"repositories has invalid alias: {alias!r}")
                continue
            repository = _expect_object(raw_repository, f"repositories.{alias}", errors, {"path"})
            if repository is None:
                continue
            resolved = _safe_repo_root(
                repository.get("path"), f"repositories.{alias}.path", workspace_root, errors
            )
            if resolved is not None:
                repositories[alias] = resolved[1]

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
            if schema_version == LEGACY_SCHEMA_VERSION:
                target = _path_target(source.strip(), feature_dir, f"reference_catalog.{kind}.{ref_id}.path", errors)
                normalized_source = source.strip()
            else:
                path_part, separator, anchor_part = source.strip().partition("#")
                normalized_path = _safe_relative_path(
                    path_part, f"reference_catalog.{kind}.{ref_id}.path", errors
                )
                normalized_source = (
                    f"{normalized_path}#{anchor_part}" if normalized_path is not None and separator else normalized_path
                )
                target = None
                if normalized_path is not None:
                    candidate = (feature_dir / Path(*PurePosixPath(normalized_path).parts)).resolve()
                    try:
                        candidate.relative_to(feature_dir)
                    except ValueError:
                        errors.append(f"reference_catalog.{kind}.{ref_id}.path resolves outside the feature record")
                    else:
                        target = candidate if candidate.is_file() else None
            anchor = entry.get("anchor")
            requires_api = entry.get("requires_api") if kind == "UI" else False
            if kind == "UI" and not isinstance(requires_api, bool):
                errors.append(f"reference_catalog.UI.{ref_id}.requires_api must be an explicit boolean")
            if anchor is not None:
                if anchor != ref_id:
                    errors.append(f"reference_catalog.{kind}.{ref_id}.anchor must equal the ID")
                elif schema_version == LEGACY_SCHEMA_VERSION and target is not None and not _explicit_anchor_exists(target, ref_id):
                    errors.append(
                        f"reference_catalog.{kind}.{ref_id} explicit anchor is missing from {source!r}"
                    )
            catalog[kind][ref_id] = {"path": normalized_source or source.strip(), "anchor": anchor, "requires_api": requires_api}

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
        task_keys = TASK_KEYS_V1 if schema_version == LEGACY_SCHEMA_VERSION else TASK_KEYS_V2
        task = _expect_object(raw_task, f"tasks[{index}]", errors, task_keys)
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

        raw_owner_repo = task.get("owner_repo")
        normalized_write_paths: list[Any] = []
        if schema_version == LEGACY_SCHEMA_VERSION:
            owner_repo = _safe_relative_path(raw_owner_repo, f"{task_id}.owner_repo", errors) or ""
            owner_repos = [owner_repo] if owner_repo else []
            write_paths = _expect_string_list(task.get("write_paths", []), f"{task_id}.write_paths", errors)
            for write_path in write_paths:
                if "#" in write_path:
                    errors.append(f"{task_id}.write_paths must identify files, not anchors: {write_path!r}")
                    continue
                normalized = _safe_relative_path(write_path, f"{task_id}.write_paths", errors)
                if normalized is not None:
                    normalized_write_paths.append(normalized)
        else:
            owner_repo = raw_owner_repo.strip() if _is_string(raw_owner_repo) else ""
            if not REPO_ALIAS_PATTERN.fullmatch(owner_repo):
                errors.append(f"{task_id}.owner_repo must be a declared repository alias")
            elif owner_repo not in repositories:
                errors.append(f"{task_id}.owner_repo refers to undeclared repository alias {owner_repo!r}")
            owner_repos = _expect_string_list(task.get("owner_repos", [owner_repo] if owner_repo else []), f"{task_id}.owner_repos", errors)
            if owner_repo and owner_repo not in owner_repos:
                errors.append(f"{task_id}.owner_repos must include owner_repo {owner_repo!r}")
            for repo in owner_repos:
                if not REPO_ALIAS_PATTERN.fullmatch(repo) or repo not in repositories:
                    errors.append(f"{task_id}.owner_repos contains undeclared repository alias {repo!r}")
            raw_write_paths = task.get("write_paths", [])
            if not isinstance(raw_write_paths, list):
                errors.append(f"{task_id}.write_paths must be an array of repo/path objects")
                raw_write_paths = []
            for write_index, raw_write in enumerate(raw_write_paths):
                write = _expect_object(raw_write, f"{task_id}.write_paths[{write_index}]", errors, {"repo", "path"})
                if write is None:
                    continue
                repo, write_path = write.get("repo"), write.get("path")
                if not isinstance(repo, str) or repo not in repositories:
                    errors.append(f"{task_id}.write_paths[{write_index}].repo must be a declared repository alias")
                    continue
                normalized = _safe_repo_file(write_path, f"{task_id}.write_paths[{write_index}].path", errors)
                if normalized is not None:
                    normalized_write_paths.append({"repo": repo, "path": normalized})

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

        inputs: list[dict[str, Any]] = []
        expected_outputs: list[dict[str, Any]] = []
        deliverables: list[dict[str, Any]] = []
        repo_evidence: list[dict[str, Any]] = []
        required_approvals: list[str] = []
        approvals: list[dict[str, Any]] = []
        required_checks_by_repo: dict[str, list[str]] = {}
        if schema_version == LEGACY_SCHEMA_VERSION:
            handoffs = _expect_string_list(task.get("handoffs", []), f"{task_id}.handoffs", errors)
            for handoff in handoffs:
                _path_target(handoff, feature_dir, f"{task_id}.handoffs", errors)
        else:
            handoffs = []
            raw_inputs = task.get("inputs", [])
            if not isinstance(raw_inputs, list):
                errors.append(f"{task_id}.inputs must be an array")
                raw_inputs = []
            seen_input_ids: set[str] = set()
            for input_index, raw_input in enumerate(raw_inputs):
                input_item = _expect_object(
                    raw_input, f"{task_id}.inputs[{input_index}]", errors,
                    {"id", "repo", "path", "required", "task_id", "output_id"},
                )
                if input_item is None:
                    continue
                input_id = input_item.get("id")
                if not _is_string(input_id):
                    errors.append(f"{task_id}.inputs[{input_index}].id must be a non-empty string")
                    continue
                input_id = input_id.strip()
                if input_id in seen_input_ids:
                    errors.append(f"{task_id} has duplicate input id {input_id!r}")
                seen_input_ids.add(input_id)
                input_repo = input_item.get("repo")
                if not isinstance(input_repo, str) or input_repo not in repositories:
                    errors.append(f"{task_id}.inputs[{input_index}].repo must be a declared repository alias")
                    continue
                input_path = _safe_repo_file(input_item.get("path"), f"{task_id}.inputs[{input_index}].path", errors)
                required = input_item.get("required")
                if not isinstance(required, bool):
                    errors.append(f"{task_id}.inputs[{input_index}].required must be a boolean")
                source_task, source_output = input_item.get("task_id"), input_item.get("output_id")
                if (source_task is None) != (source_output is None):
                    errors.append(f"{task_id}.inputs[{input_index}] must set both task_id and output_id, or neither for an external input")
                if source_task is not None and (not _is_string(source_task) or not _is_string(source_output)):
                    errors.append(f"{task_id}.inputs[{input_index}] task_id and output_id must be non-empty strings")
                inputs.append({
                    "id": input_id,
                    "repo": input_repo,
                    "path": input_path or "",
                    "required": required is True,
                    **({"task_id": source_task.strip(), "output_id": source_output.strip()} if _is_string(source_task) and _is_string(source_output) else {}),
                })

            raw_outputs = task.get("expected_outputs", [])
            if not isinstance(raw_outputs, list):
                errors.append(f"{task_id}.expected_outputs must be an array")
                raw_outputs = []
            if not raw_outputs:
                errors.append(f"{task_id}.expected_outputs must declare at least one output in schema v2")
            seen_output_ids: set[str] = set()
            for output_index, raw_output in enumerate(raw_outputs):
                output = _expect_object(
                    raw_output, f"{task_id}.expected_outputs[{output_index}]", errors,
                    {"id", "repo", "path", "handoff"},
                )
                if output is None:
                    continue
                output_id = output.get("id")
                if not _is_string(output_id):
                    errors.append(f"{task_id}.expected_outputs[{output_index}].id must be a non-empty string")
                    continue
                output_id = output_id.strip()
                if output_id in seen_output_ids:
                    errors.append(f"{task_id} has duplicate expected output id {output_id!r}")
                seen_output_ids.add(output_id)
                output_repo = output.get("repo")
                if not isinstance(output_repo, str) or output_repo not in repositories:
                    errors.append(f"{task_id}.expected_outputs[{output_index}].repo must be a declared repository alias")
                    continue
                output_path = _safe_repo_file(output.get("path"), f"{task_id}.expected_outputs[{output_index}].path", errors)
                handoff = output.get("handoff")
                normalized_handoff = None
                if handoff is not None:
                    normalized_handoff = _safe_relative_path(handoff, f"{task_id}.expected_outputs[{output_index}].handoff", errors)
                    if normalized_handoff is not None:
                        handoffs.append(normalized_handoff)
                expected_outputs.append({
                    "id": output_id,
                    "repo": output_repo,
                    "path": output_path or "",
                    **({"handoff": normalized_handoff} if normalized_handoff is not None else {}),
                })

            raw_deliverables = task.get("deliverables", [])
            if not isinstance(raw_deliverables, list):
                errors.append(f"{task_id}.deliverables must be an array")
                raw_deliverables = []
            seen_deliverables: set[str] = set()
            for item_index, raw_item in enumerate(raw_deliverables):
                item = _expect_object(
                    raw_item, f"{task_id}.deliverables[{item_index}]", errors,
                    {"id", "repo", "revision", "target", "evidence"},
                )
                if item is None:
                    continue
                output_id, output_repo, revision = item.get("id"), item.get("repo"), item.get("revision")
                if not _is_string(output_id) or not _is_string(output_repo):
                    errors.append(f"{task_id}.deliverables[{item_index}] requires non-empty id and repo")
                    continue
                output_id, output_repo = output_id.strip(), output_repo.strip()
                if output_id in seen_deliverables:
                    errors.append(f"{task_id} has duplicate deliverable evidence for {output_id!r}")
                seen_deliverables.add(output_id)
                if output_repo not in repositories:
                    errors.append(f"{task_id}.deliverables[{item_index}].repo must be a declared repository alias")
                if not _is_string(revision) or not REVISION_PATTERN.fullmatch(revision.strip()):
                    errors.append(f"{task_id}.deliverables[{item_index}].revision must be a 40 or 64 character Git object ID")
                target = item.get("target")
                if target is not None and not _is_string(target):
                    errors.append(f"{task_id}.deliverables[{item_index}].target must be a non-empty string when provided")
                evidence = _expect_string_list(item.get("evidence", []), f"{task_id}.deliverables[{item_index}].evidence", errors)
                for evidence_path in evidence:
                    _safe_relative_path(evidence_path, f"{task_id}.deliverables[{item_index}].evidence", errors)
                deliverables.append({
                    "id": output_id,
                    "repo": output_repo,
                    "revision": revision.strip() if _is_string(revision) else "",
                    **({"target": target.strip()} if _is_string(target) else {}),
                    "evidence": sorted(evidence),
                })

            raw_repo_evidence = task.get("repo_evidence", [])
            if not isinstance(raw_repo_evidence, list):
                errors.append(f"{task_id}.repo_evidence must be an array")
                raw_repo_evidence = []
            seen_repo_evidence: set[str] = set()
            for item_index, raw_item in enumerate(raw_repo_evidence):
                item = _expect_object(
                    raw_item, f"{task_id}.repo_evidence[{item_index}]", errors,
                    {"repo", "revision", "target", "evidence"},
                )
                if item is None:
                    continue
                repo, revision = item.get("repo"), item.get("revision")
                if not _is_string(repo):
                    errors.append(f"{task_id}.repo_evidence[{item_index}].repo must be a repository alias")
                    continue
                repo = repo.strip()
                if repo not in repositories:
                    errors.append(f"{task_id}.repo_evidence[{item_index}].repo is undeclared: {repo!r}")
                if repo in seen_repo_evidence:
                    errors.append(f"{task_id} has duplicate repo_evidence for {repo!r}")
                seen_repo_evidence.add(repo)
                if not _is_string(revision) or not REVISION_PATTERN.fullmatch(revision.strip()):
                    errors.append(f"{task_id}.repo_evidence[{item_index}].revision must be a 40 or 64 character Git object ID")
                target = item.get("target")
                if target is not None and not _is_string(target):
                    errors.append(f"{task_id}.repo_evidence[{item_index}].target must be a non-empty string when provided")
                evidence = _expect_string_list(item.get("evidence", []), f"{task_id}.repo_evidence[{item_index}].evidence", errors)
                for evidence_path in evidence:
                    _safe_relative_path(evidence_path, f"{task_id}.repo_evidence[{item_index}].evidence", errors)
                repo_evidence.append({
                    "repo": repo,
                    "revision": revision.strip() if _is_string(revision) else "",
                    **({"target": target.strip()} if _is_string(target) else {}),
                    "evidence": sorted(evidence),
                })

            required_approvals = _expect_string_list(task.get("required_approvals", []), f"{task_id}.required_approvals", errors)
            for kind in required_approvals:
                if kind not in APPROVAL_KINDS:
                    errors.append(f"{task_id}.required_approvals contains unsupported approval kind {kind!r}")
            raw_approvals = task.get("approvals", [])
            if not isinstance(raw_approvals, list):
                errors.append(f"{task_id}.approvals must be an array")
                raw_approvals = []
            seen_approvals: set[str] = set()
            for item_index, raw_item in enumerate(raw_approvals):
                item = _expect_object(
                    raw_item, f"{task_id}.approvals[{item_index}]", errors,
                    {"kind", "status", "evidence", "reviewer", "reason"},
                )
                if item is None:
                    continue
                kind, approval_status = item.get("kind"), item.get("status")
                if not isinstance(kind, str) or kind not in APPROVAL_KINDS:
                    errors.append(f"{task_id}.approvals[{item_index}].kind must be one of: {', '.join(sorted(APPROVAL_KINDS))}")
                elif kind in seen_approvals:
                    errors.append(f"{task_id} has duplicate approval metadata for {kind}")
                elif isinstance(kind, str):
                    seen_approvals.add(kind)
                if not isinstance(approval_status, str) or approval_status not in APPROVAL_STATUS:
                    errors.append(f"{task_id}.approvals[{item_index}].status must be one of: {', '.join(sorted(APPROVAL_STATUS))}")
                evidence = _expect_string_list(item.get("evidence", []), f"{task_id}.approvals[{item_index}].evidence", errors)
                if isinstance(kind, str) and kind in APPROVAL_SUCCESS and approval_status == APPROVAL_SUCCESS[kind] and not evidence:
                    errors.append(f"{task_id} successful {kind!r} approval requires evidence")
                for evidence_path in evidence:
                    _safe_relative_path(evidence_path, f"{task_id}.approvals[{item_index}].evidence", errors)
                reviewer = item.get("reviewer")
                reason = item.get("reason")
                if reviewer is not None and not _is_string(reviewer):
                    errors.append(f"{task_id}.approvals[{item_index}].reviewer must be a non-empty string when provided")
                if reason is not None and not _is_string(reason):
                    errors.append(f"{task_id}.approvals[{item_index}].reason must be a non-empty string when provided")
                approvals.append({
                    "kind": kind,
                    "status": approval_status,
                    "evidence": sorted(evidence),
                    **({"reviewer": reviewer.strip()} if _is_string(reviewer) else {}),
                    **({"reason": reason.strip()} if _is_string(reason) else {}),
                })

        required_checks = _expect_string_list(task.get("required_checks", []), f"{task_id}.required_checks", errors)
        for kind in required_checks:
            if kind not in CHECK_KINDS:
                errors.append(f"{task_id}.required_checks contains unsupported check kind {kind!r}")

        if schema_version == SCHEMA_VERSION:
            raw_by_repo = task.get("required_checks_by_repo", {})
            if not isinstance(raw_by_repo, dict):
                errors.append(f"{task_id}.required_checks_by_repo must be an object keyed by repository aliases")
                raw_by_repo = {}
            for repo, kinds in sorted(raw_by_repo.items()):
                if not isinstance(repo, str) or repo not in owner_repos:
                    errors.append(f"{task_id}.required_checks_by_repo key {repo!r} must be in owner_repos")
                    continue
                normalized_kinds = _expect_string_list(kinds, f"{task_id}.required_checks_by_repo.{repo}", errors)
                for kind in normalized_kinds:
                    if kind not in CHECK_KINDS:
                        errors.append(f"{task_id}.required_checks_by_repo.{repo} contains unsupported check kind {kind!r}")
                required_checks_by_repo[repo] = sorted(normalized_kinds)
        required_check_matrix = {
            (repo, kind)
            for repo in owner_repos
            for kind in {*required_checks, *required_checks_by_repo.get(repo, [])}
        }

        raw_checks = task.get("checks", [])
        if not isinstance(raw_checks, list):
            errors.append(f"{task_id}.checks must be an array")
            raw_checks = []
        checks: list[dict[str, Any]] = []
        seen_check_kinds: set[str] = set()
        for check_index, raw_check in enumerate(raw_checks):
            check_keys = {"kind", "status", "evidence", "reason"} | ({"repo", "revision", "target"} if schema_version == SCHEMA_VERSION else set())
            check = _expect_object(
                raw_check,
                f"{task_id}.checks[{check_index}]",
                errors,
                check_keys,
            )
            if check is None:
                continue
            kind, check_status = check.get("kind"), check.get("status")
            if not isinstance(kind, str) or kind not in CHECK_KINDS:
                errors.append(f"{task_id}.checks[{check_index}].kind must be one of: {', '.join(sorted(CHECK_KINDS))}")
            if not isinstance(check_status, str) or check_status not in CHECK_STATUS:
                errors.append(f"{task_id}.checks[{check_index}].status must be one of: {', '.join(sorted(CHECK_STATUS))}")
            check_repo = None
            revision = None
            target = check.get("target")
            if schema_version == SCHEMA_VERSION:
                check_repo = check.get("repo")
                if not isinstance(check_repo, str) or check_repo not in owner_repos:
                    errors.append(f"{task_id}.checks[{check_index}].repo must be in owner_repos")
                revision = check.get("revision")
                if check_status == "passed" and (not _is_string(revision) or not REVISION_PATTERN.fullmatch(revision.strip())):
                    errors.append(f"{task_id}.checks[{check_index}].revision is required for a passed check and must be a 40 or 64 character Git object ID")
                elif revision is not None and (not _is_string(revision) or not REVISION_PATTERN.fullmatch(revision.strip())):
                    errors.append(f"{task_id}.checks[{check_index}].revision must be a 40 or 64 character Git object ID")
                if target is not None and not _is_string(target):
                    errors.append(f"{task_id}.checks[{check_index}].target must be a non-empty string when provided")
            if isinstance(kind, str):
                check_key = f"{check_repo}:{kind}" if schema_version == SCHEMA_VERSION else kind
                if check_key in seen_check_kinds:
                    errors.append(f"{task_id} has duplicate check metadata for {check_key}")
                seen_check_kinds.add(check_key)
            evidence = _expect_string_list(check.get("evidence", []), f"{task_id}.checks[{check_index}].evidence", errors)
            if check_status == "passed" and not evidence:
                errors.append(f"{task_id} passed {kind!r} check requires at least one evidence path")
            if check_status == "not_applicable" and not _is_string(check.get("reason")):
                errors.append(f"{task_id} not_applicable {kind!r} check requires a reason")
            if schema_version == LEGACY_SCHEMA_VERSION:
                for evidence_path in evidence:
                    _path_target(evidence_path, feature_dir, f"{task_id}.checks[{check_index}].evidence", errors)
            else:
                for evidence_path in evidence:
                    _safe_relative_path(evidence_path, f"{task_id}.checks[{check_index}].evidence", errors)
            checks.append({
                "kind": kind,
                "status": check_status,
                "evidence": sorted(evidence),
                **({"repo": check_repo.strip()} if _is_string(check_repo) else {}),
                **({"revision": revision.strip()} if _is_string(revision) else {}),
                **({"target": target.strip()} if _is_string(target) else {}),
                **({"reason": check["reason"].strip()} if _is_string(check.get("reason")) else {}),
            })
        seen_required_checks = {
            (check.get("repo"), check["kind"]) if schema_version == SCHEMA_VERSION else check["kind"]
            for check in checks
            if isinstance(check.get("kind"), str)
        }
        required_check_keys = required_check_matrix if schema_version == SCHEMA_VERSION else set(required_checks)
        missing_check_metadata = sorted(required_check_keys - seen_required_checks, key=lambda item: str(item))
        if missing_check_metadata:
            errors.append(f"{task_id} is missing check metadata for: {', '.join(f'{repo}:{kind}' if isinstance(repo, str) else kind for repo, kind in missing_check_metadata) if schema_version == SCHEMA_VERSION else ', '.join(missing_check_metadata)}")

        task_obj = {
            "id": task_id,
            "phase": phase,
            "summary": task.get("summary", "").strip() if _is_string(task.get("summary")) else "",
            "status": status,
            "owner_repo": owner_repo,
            "owner_repos": sorted(owner_repos),
            "write_paths": sorted(normalized_write_paths, key=lambda item: (item.get("repo", "") if isinstance(item, dict) else "", item.get("path", "") if isinstance(item, dict) else item)),
            "refs": refs,
            "depends_on": sorted(dependencies),
            "handoffs": sorted(handoffs),
            "required_checks": sorted(required_checks),
            "checks": sorted(checks, key=lambda item: (str(item.get("repo", "")), str(item.get("kind")))),
        }
        if schema_version == SCHEMA_VERSION:
            task_obj.update({
                "inputs": sorted(inputs, key=lambda item: item["id"]),
                "expected_outputs": sorted(expected_outputs, key=lambda item: item["id"]),
                "deliverables": sorted(deliverables, key=lambda item: item["id"]),
                "repo_evidence": sorted(repo_evidence, key=lambda item: item["repo"]),
                "required_approvals": sorted(set(required_approvals)),
                "approvals": sorted(approvals, key=lambda item: str(item.get("kind"))),
                "required_checks_by_repo": required_checks_by_repo,
            })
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

        if schema_version == SCHEMA_VERSION:
            outputs_by_id = {item["id"]: item for item in task["expected_outputs"]}
            evidence_repos = {item["repo"] for item in task["repo_evidence"]}
            allowed_evidence_repos = set(task["owner_repos"]) | {item["repo"] for item in task["expected_outputs"]}
            for repo in sorted(evidence_repos - allowed_evidence_repos):
                errors.append(f"{task_id}.repo_evidence refers to unrelated repository alias {repo!r}")
            for deliverable in task["deliverables"]:
                output = outputs_by_id.get(deliverable["id"])
                if output is None:
                    errors.append(f"{task_id}.deliverables references undeclared output {deliverable['id']!r}")
                elif output["repo"] != deliverable["repo"]:
                    errors.append(
                        f"{task_id}.deliverables {deliverable['id']!r} repo does not match its expected output"
                    )
                if not deliverable["evidence"]:
                    errors.append(f"{task_id}.deliverables {deliverable['id']!r} requires evidence paths")
            repo_evidence_by_alias = {item["repo"]: item for item in task["repo_evidence"]}
            for check in task["checks"]:
                repo_record = repo_evidence_by_alias.get(check.get("repo"))
                if check["status"] == "passed" and repo_record is not None:
                    if check.get("revision") != repo_record.get("revision"):
                        errors.append(
                            f"{task_id} passed {check['kind']} check revision does not match repo_evidence for {check.get('repo')!r}"
                        )
                    if check.get("target") and repo_record.get("target") and check["target"] != repo_record["target"]:
                        errors.append(
                            f"{task_id} passed {check['kind']} check target does not match repo_evidence for {check.get('repo')!r}"
                        )
            for deliverable in task["deliverables"]:
                repo_record = repo_evidence_by_alias.get(deliverable["repo"])
                if repo_record is not None and deliverable["revision"] != repo_record["revision"]:
                    errors.append(
                        f"{task_id} deliverable {deliverable['id']!r} revision does not match repo_evidence for {deliverable['repo']!r}"
                    )
                if (
                    repo_record is not None
                    and deliverable.get("target")
                    and repo_record.get("target")
                    and deliverable["target"] != repo_record["target"]
                ):
                    errors.append(
                        f"{task_id} deliverable {deliverable['id']!r} target does not match repo_evidence for {deliverable['repo']!r}"
                    )
            for input_item in task["inputs"]:
                source_task_id = input_item.get("task_id")
                if source_task_id is None:
                    continue
                source_task = task_by_id.get(source_task_id)
                if source_task is None:
                    errors.append(f"{task_id}.inputs references unknown task {source_task_id!r}")
                    continue
                source_output = next(
                    (item for item in source_task.get("expected_outputs", []) if item["id"] == input_item["output_id"]),
                    None,
                )
                if source_output is None:
                    errors.append(
                        f"{task_id}.inputs references undeclared output {input_item['output_id']!r} from {source_task_id}"
                    )
                elif source_output["repo"] != input_item["repo"] or source_output["path"] != input_item["path"]:
                    errors.append(
                        f"{task_id}.inputs {input_item['id']!r} repo/path must match output {input_item['output_id']!r} from {source_task_id}"
                    )
                if input_item["required"] and source_task_id not in task["depends_on"]:
                    errors.append(
                        f"{task_id}.inputs {input_item['id']!r} is required and must list {source_task_id} in depends_on"
                    )

    # Validate coverage from each typed reference to the adjacent types carried
    # by that task. A multi-slice task only needs each ID to connect to at least
    # one relevant ID; unrelated IDs are not forced into a Cartesian product.
    for task in tasks:
        refs = task["refs"]
        link_checks: list[tuple[str, list[str]]] = []
        if refs["REQ"]:
            link_checks.extend(
                [(ui, refs["REQ"]) for ui in refs["UI"]]
                + [(db, refs["REQ"]) for db in refs["DB"]]
                + [(api, refs["REQ"]) for api in refs["API"]]
            )
        if refs["UI"]:
            link_checks.extend(
                [(db, refs["UI"]) for db in refs["DB"]]
                + [(api, refs["UI"]) for api in refs["API"]]
            )
        if refs["DB"]:
            link_checks.extend((api, refs["DB"]) for api in refs["API"])
        for source, targets in link_checks:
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
        "schema_version": schema_version,
        "feature_dir": feature_dir,
        "workspace_root": workspace_root,
        "feature": {
            "slug": feature["slug"].strip(),
            "synthetic": synthetic,
            "prd": {"agreed": prd["agreed"], "evidence": prd_evidence.strip()},
        },
        "catalog": catalog,
        "repositories": repositories,
        "links": links,
        "tasks": sorted(tasks, key=lambda task: (task["phase"], task["id"])),
        "task_by_id": task_by_id,
    }


def _required_check_pairs(manifest: dict[str, Any], task: dict[str, Any]) -> list[tuple[str | None, str]]:
    if manifest["schema_version"] == LEGACY_SCHEMA_VERSION:
        return [(None, kind) for kind in task["required_checks"]]
    return sorted(
        (repo, kind)
        for repo in task["owner_repos"]
        for kind in {*task["required_checks"], *task["required_checks_by_repo"].get(repo, [])}
    )


def _approval_status(task: dict[str, Any], kind: str) -> dict[str, Any]:
    return next((item for item in task.get("approvals", []) if item.get("kind") == kind), {
        "kind": kind,
        "status": "unknown",
        "evidence": [],
    })


def _approval_reasons(manifest: dict[str, Any], task: dict[str, Any]) -> list[str]:
    if manifest["schema_version"] == LEGACY_SCHEMA_VERSION:
        return []
    reasons: list[str] = []
    for kind in task["required_approvals"]:
        approval = _approval_status(task, kind)
        expected_status = APPROVAL_SUCCESS[kind]
        if approval["status"] != expected_status:
            reasons.append(
                f"required {kind} approval status is {approval['status']!r}, expected {expected_status!r}"
            )
            continue
        valid, reason = _evidence_paths_valid(approval["evidence"], manifest["feature_dir"])
        if not valid:
            reasons.append(f"required {kind} approval evidence {reason}")
    return reasons


def _input_reasons(manifest: dict[str, Any], task: dict[str, Any]) -> list[str]:
    if manifest["schema_version"] == LEGACY_SCHEMA_VERSION:
        return []
    reasons: list[str] = []
    for input_item in task["inputs"]:
        if not input_item["required"]:
            continue
        display_path = f"{input_item['repo']}/{input_item['path']}"
        repo_root = manifest["repositories"].get(input_item["repo"])
        if repo_root is None or not repo_root.is_dir():
            reasons.append(f"required input {input_item['id']} {display_path} repository is missing")
            continue
        if input_item.get("task_id") is not None:
            source_task = manifest["task_by_id"].get(input_item["task_id"])
            if source_task is None or source_task["status"] != "complete":
                source_status = source_task["status"] if source_task is not None else "missing"
                reasons.append(
                    f"required input {input_item['id']} {display_path} awaits task {input_item['task_id']} (status {source_status!r})"
                )
                continue
            target = _repo_target(manifest, input_item["repo"], input_item["path"])
            valid, reason = _file_has_substantive_content(target) if target is not None else (False, "is outside its repository root")
            if not valid:
                reasons.append(f"required input {input_item['id']} {display_path} {reason}")
            continue
        target = _repo_target(manifest, input_item["repo"], input_item["path"])
        valid, reason = _file_has_substantive_content(target) if target is not None else (False, "is outside its repository root")
        if not valid:
            reasons.append(f"required external input {input_item['id']} {display_path} {reason}")
    return reasons


def _quality_gate(manifest: dict[str, Any], task: dict[str, Any], check_dependencies: bool = True) -> dict[str, Any]:
    failures: list[str] = []
    is_v2 = manifest["schema_version"] == SCHEMA_VERSION
    if task["status"] == "blocked":
        failures.append(f"task is explicitly blocked: {task.get('blocked_reason', 'no reason recorded')}")
    if task["phase"] > 1 and not manifest["feature"]["prd"]["agreed"]:
        failures.append("PRD is not marked agreed")

    if not is_v2:
        if not task["handoffs"]:
            failures.append("task has no handoff evidence path")
        if not manifest["feature"]["synthetic"]:
            failures.append("schema v1 is legacy read-only for real-task closure; migrate to schema_version 2")

    failures.extend(_input_reasons(manifest, task))
    failures.extend(_approval_reasons(manifest, task))

    check_records = {
        (check.get("repo") if is_v2 else None, check["kind"]): check
        for check in task["checks"]
    }
    required_checks: list[dict[str, Any]] = []
    for repo, kind in _required_check_pairs(manifest, task):
        check = check_records.get((repo, kind))
        if check is None:
            failures.append(f"required {repo + ' ' if repo else ''}{kind} check has no metadata")
            required_checks.append({"kind": kind, **({"repo": repo} if repo else {}), "status": "missing", "evidence": []})
            continue
        if check["status"] != "passed":
            failures.append(
                f"required {repo + ' ' if repo else ''}{kind} check status is {check['status']!r}, expected 'passed'"
            )
        elif not check["evidence"]:
            failures.append(f"required {repo + ' ' if repo else ''}{kind} check has no evidence")
        elif is_v2:
            valid, reason = _evidence_paths_valid(check["evidence"], manifest["feature_dir"])
            if not valid:
                failures.append(f"required {repo} {kind} check evidence {reason}")
        required_checks.append({
            "kind": kind,
            **({"repo": repo} if repo else {}),
            "status": check["status"],
            "evidence": check["evidence"],
            **({"revision": check["revision"]} if check.get("revision") else {}),
            **({"target": check["target"]} if check.get("target") else {}),
        })

    output_records: list[dict[str, Any]] = []
    if is_v2:
        if not task["expected_outputs"]:
            failures.append("real-task closure requires at least one declared expected output")
        deliverables = {item["id"]: item for item in task["deliverables"]}
        repository_evidence = {item["repo"]: item for item in task["repo_evidence"]}
        required_repos = set(task["owner_repos"]) | {item["repo"] for item in task["expected_outputs"]}
        for repo in sorted(required_repos):
            repo_root = manifest["repositories"].get(repo)
            if repo_root is None or not repo_root.is_dir():
                failures.append(f"required repository {repo!r} is missing or is not a directory")
            evidence = repository_evidence.get(repo)
            if evidence is None:
                failures.append(f"required repository evidence is missing for {repo!r}")
                continue
            if not evidence["evidence"]:
                failures.append(f"repository evidence for {repo!r} has no evidence paths")
            else:
                valid, reason = _evidence_paths_valid(evidence["evidence"], manifest["feature_dir"])
                if not valid:
                    failures.append(f"repository evidence for {repo!r} {reason}")

        for output in task["expected_outputs"]:
            item = deliverables.get(output["id"])
            target = None
            if item is None:
                failures.append(f"expected output {output['id']!r} has no actual deliverable evidence")
            else:
                target = _repo_target(manifest, output["repo"], output["path"])
                valid, reason = _file_has_substantive_content(target) if target is not None else (False, "resolves outside its repository root")
                if not valid:
                    failures.append(f"expected output {output['id']!r} in repo {output['repo']!r} {reason}")
                if not item["evidence"]:
                    failures.append(f"deliverable {output['id']!r} has no evidence paths")
                else:
                    evidence_valid, evidence_reason = _evidence_paths_valid(item["evidence"], manifest["feature_dir"])
                    if not evidence_valid:
                        failures.append(f"deliverable {output['id']!r} evidence {evidence_reason}")
                repo_record = repository_evidence.get(output["repo"])
                if repo_record is not None and item["revision"] != repo_record["revision"]:
                    failures.append(f"deliverable {output['id']!r} revision does not match repo_evidence for {output['repo']!r}")
            if output.get("handoff"):
                handoff_target = (manifest["feature_dir"] / Path(*PurePosixPath(output["handoff"]).parts)).resolve()
                try:
                    handoff_target.relative_to(manifest["feature_dir"].resolve())
                except ValueError:
                    failures.append(f"expected handoff {output['handoff']!r} resolves outside the feature record")
                else:
                    valid, reason = _file_has_substantive_content(handoff_target)
                    if not valid:
                        failures.append(f"expected handoff {output['handoff']!r} {reason}")
            output_records.append({
                "id": output["id"],
                "repo": output["repo"],
                "path": output["path"],
                "status": "present" if item is not None and target is not None and target.is_file() else "missing",
                **({"revision": item["revision"]} if item else {}),
            })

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

    approval_evidence = []
    if is_v2:
        for kind in task["required_approvals"]:
            approval = _approval_status(task, kind)
            approval_evidence.append({
                "kind": kind,
                "status": approval["status"],
                "expected_status": APPROVAL_SUCCESS[kind],
                "evidence": approval["evidence"],
            })
    declared_paths = task["handoffs"]
    if is_v2 and not declared_paths:
        declared_paths = sorted(item["handoff"] for item in task["expected_outputs"] if item.get("handoff"))
    return {
        "task_id": task["id"],
        "status": "passed" if not failures else "failed",
        "task_status": task["status"],
        "handoff_evidence": {
            "status": "present" if (declared_paths and (not is_v2 or task["status"] == "complete")) else ("anticipated" if declared_paths else "missing"),
            "paths": declared_paths,
            "validation": "declared outputs and evidence are checked at completion; content correctness remains with the executor",
        },
        "expected_outputs": output_records if is_v2 else [],
        "repo_evidence": task["repo_evidence"] if is_v2 else [],
        "approvals": approval_evidence,
        "required_checks": required_checks,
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

    def add_feature_path(raw_path: str) -> bool:
        path_part = raw_path.split("#", 1)[0]
        target = (manifest["feature_dir"] / Path(*PurePosixPath(path_part).parts)).resolve()
        try:
            target.relative_to(manifest["feature_dir"])
        except ValueError:
            return False
        if target.is_file():
            paths.add(raw_path)
            return True
        return False

    def add_repo_path(repo: str, raw_path: str) -> None:
        target = _repo_target(manifest, repo, raw_path)
        if target is None or not target.is_file():
            return
        try:
            paths.add(target.relative_to(manifest["workspace_root"]).as_posix())
        except ValueError:
            return

    source_tasks = [*_dependency_ancestors(task, manifest["task_by_id"]), task]
    for source_task in source_tasks:
        if manifest["schema_version"] == LEGACY_SCHEMA_VERSION:
            paths.update(source_task["handoffs"])
        else:
            for handoff in source_task["handoffs"]:
                add_feature_path(handoff)
            for output in source_task["expected_outputs"]:
                if output.get("handoff"):
                    if not add_feature_path(output["handoff"]):
                        add_repo_path(output["repo"], output["path"])
                else:
                    add_repo_path(output["repo"], output["path"])
        for kind in REFERENCE_TYPES:
            for ref_id in source_task["refs"][kind]:
                entry = manifest["catalog"][kind].get(ref_id)
                if entry:
                    if manifest["schema_version"] == LEGACY_SCHEMA_VERSION:
                        paths.add(entry["path"])
                    else:
                        add_feature_path(entry["path"])
    if manifest["schema_version"] == SCHEMA_VERSION:
        for input_item in task["inputs"]:
            source_task = manifest["task_by_id"].get(input_item.get("task_id"))
            if source_task is not None:
                output = next((item for item in source_task["expected_outputs"] if item["id"] == input_item.get("output_id")), None)
                if output and output.get("handoff"):
                    if not add_feature_path(output["handoff"]):
                        add_repo_path(input_item["repo"], input_item["path"])
                else:
                    add_repo_path(input_item["repo"], input_item["path"])
            else:
                add_repo_path(input_item["repo"], input_item["path"])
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
    reasons.extend(_input_reasons(manifest, task))
    reasons.extend(_approval_reasons(manifest, task))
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
    reasons.extend(_input_reasons(manifest, task))
    reasons.extend(_approval_reasons(manifest, task))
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


def _batch_conflict(left: dict[str, Any], right: dict[str, Any], schema_version: int) -> str | None:
    if schema_version == SCHEMA_VERSION:
        shared_repos = sorted(set(left["owner_repos"]).intersection(right["owner_repos"]))
        for repo in shared_repos:
            left_paths = [item["path"] for item in left["write_paths"] if item["repo"] == repo]
            right_paths = [item["path"] for item in right["write_paths"] if item["repo"] == repo]
            if not left_paths or not right_paths:
                return (
                    f"shared owner repo {repo} requires explicit non-empty, disjoint write_paths "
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
                return f"shared owner repo {repo} write_paths overlap ({left_path!r}, {right_path!r})"
        return None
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
            **({"owner_repos": task["owner_repos"]} if manifest["schema_version"] == SCHEMA_VERSION else {}),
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
            _batch_conflict(candidate, chosen, manifest["schema_version"])
            for chosen in selected
            if _batch_conflict(candidate, chosen, manifest["schema_version"]) is not None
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
            "checked": "catalog membership, declared relationship links, safe path declarations, and v1 explicit anchor checks",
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
                    "checked": "catalog membership, declared relationship links, safe path declarations, and v1 explicit anchor checks",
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
