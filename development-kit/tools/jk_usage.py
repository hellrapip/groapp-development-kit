#!/usr/bin/env python3
"""Capture Codex rollout token deltas for one explicitly bound JK Work session.

Only event_msg/token_count and turn_context metadata are parsed or emitted.
The helper never discovers a "latest" transcript; sources are exact thread IDs
or explicit transcript paths supplied by the operator.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any


USAGE_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cached_input_tokens",
    "cache_write_input_tokens",
    "reasoning_output_tokens",
    "total_tokens",
)
FORMAT = "groapp.jk-work-usage.v1"


class UsageError(ValueError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise UsageError(f"invalid ISO timestamp: {value}") from exc
    if parsed.tzinfo is None:
        raise UsageError("timestamps must include a timezone")
    return parsed.astimezone(timezone.utc)


def resolve_source(spec: str) -> tuple[str, str, Path]:
    kind, separator, value = spec.partition(":")
    if not separator or not value:
        raise UsageError("participant source must be thread:<exact-id> or file:<exact-path>")
    if kind == "thread":
        codex_root = Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))
        sessions = codex_root / "sessions"
        matches = []
        if sessions.is_dir():
            for path in sessions.rglob("*.jsonl"):
                if path.name == f"{value}.jsonl":
                    identity = transcript_id(path)
                    if identity in (None, value):
                        matches.append(path)
                elif path.name.endswith(f"-{value}.jsonl") and transcript_id(path) == value:
                    matches.append(path)
        if len(matches) != 1:
            raise UsageError(f"thread {value!r} resolved to {len(matches)} transcripts; provide one exact file path")
        return kind, value, matches[0]
    if kind == "file":
        path = Path(value).expanduser()
        if not path.is_file():
            raise UsageError(f"transcript file does not exist: {path}")
        return kind, path.stem, path
    raise UsageError("participant source must be thread:<exact-id> or file:<exact-path>")


def transcript_id(path: Path) -> str | None:
    """Read only the transcript identity metadata needed to verify a rollout suffix."""
    try:
        with path.open("rb") as stream:
            for line in stream:
                if b'"session_meta"' not in line:
                    continue
                try:
                    item = json.loads(line)
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if item.get("type") == "session_meta":
                    identity = (item.get("payload") or {}).get("id")
                    return identity if isinstance(identity, str) else None
    except OSError:
        return None
    return None


def source_path_hash(path: Path) -> str:
    canonical = os.path.normcase(str(path.resolve(strict=True))).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def parse_participants(
    values: list[str], allow_missing: bool = False
) -> tuple[dict[str, tuple[str, str, Path] | None], dict[str, str]]:
    result: dict[str, tuple[str, str, Path] | None] = {}
    errors: dict[str, str] = {}
    thread_ids: set[str] = set()
    for item in values:
        role, separator, source_spec = item.partition("=")
        if not separator or not role or role in result:
            raise UsageError(f"invalid or duplicate participant: {item!r}")
        try:
            source = resolve_source(source_spec)
        except UsageError:
            if not allow_missing:
                raise
            result[role] = None
            errors[role] = "exact participant transcript could not be resolved"
            continue
        if source[1] in thread_ids:
            raise UsageError(f"the same transcript is attributed more than once: {source[1]}")
        thread_ids.add(source[1])
        result[role] = source
    if not result:
        raise UsageError("at least one --participant is required")
    return result, errors


def metadata(line: bytes) -> dict[str, Any] | None:
    # Filter before JSON parsing so prompts, tool arguments, and other content
    # are never interpreted or copied into the usage record.
    if b'"turn_context"' not in line and b'"token_count"' not in line:
        return None
    try:
        item = json.loads(line)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if item.get("type") == "turn_context":
        payload = item.get("payload") or {}
        model = payload.get("model")
        return {"kind": "model", "model": model} if isinstance(model, str) and model else None
    payload = item.get("payload") or {}
    if item.get("type") != "event_msg" or payload.get("type") != "token_count":
        return None
    info = payload.get("info") or {}
    total = info.get("total_token_usage")
    if not isinstance(total, dict):
        return None
    timestamp = item.get("timestamp")
    return {
        "kind": "usage",
        "timestamp": timestamp if isinstance(timestamp, str) else None,
        "total": total,
        "last": info.get("last_token_usage") if isinstance(info.get("last_token_usage"), dict) else None,
    }


def read_metadata(path: Path, start: int = 0) -> tuple[list[tuple[int, dict[str, Any]]], int]:
    records: list[tuple[int, dict[str, Any]]] = []
    position = start
    try:
        with path.open("rb") as stream:
            if start and path.stat().st_size < start:
                raise UsageError("transcript was shortened after checkpoint")
            if start:
                stream.seek(start)
            while True:
                line = stream.readline()
                if not line or not line.endswith(b"\n"):
                    break
                position += len(line)
                item = metadata(line)
                if item is not None:
                    records.append((position, item))
    except OSError as exc:
        raise UsageError(f"cannot read transcript {path}: {exc}") from exc
    return records, position


def snapshot(role: str, source: tuple[str, str, Path]) -> dict[str, Any]:
    kind, thread_id, path = source
    records, offset = read_metadata(path)
    total: dict[str, int] | None = None
    model = None
    event_count = 0
    for _, record in records:
        if record["kind"] == "model":
            model = record["model"]
        else:
            event_count += 1
            total = clean_counters(record["total"])
    if total is None:
        raise UsageError(f"participant {role!r} has no usable cumulative token_count baseline; use a fresh transcript with --from-start at collect")
    return {
        "role": role,
        "source_kind": kind,
        "thread_id": thread_id,
        "source_path_hash": source_path_hash(path),
        "cursor_byte": offset,
        "token_count_events": event_count,
        "total_token_usage": total,
        "model": model,
        "captured_at_utc": utc_now(),
    }


def clean_counters(counters: dict[str, Any]) -> dict[str, int]:
    clean: dict[str, int] = {}
    for field in USAGE_FIELDS:
        value = counters.get(field)
        if isinstance(value, int) and value >= 0:
            clean[field] = value
    return clean


def make_checkpoint(args: argparse.Namespace) -> dict[str, Any]:
    sources, _ = parse_participants(args.participant)
    participants = {role: snapshot(role, source) for role, source in sources.items()}
    return {
        "format": FORMAT,
        "workspace_id": args.workspace_id,
        "task_id": args.task_id,
        "session_id": args.session_id,
        "captured_at_utc": utc_now(),
        "participants": participants,
        "source": "Codex rollout JSONL metadata: turn_context and event_msg/token_count",
    }


def load_checkpoint(path: Path) -> dict[str, Any]:
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UsageError(f"cannot read checkpoint JSON: {exc}") from exc
    if item.get("format") != FORMAT or not isinstance(item.get("participants"), dict):
        raise UsageError("checkpoint format is not recognized")
    return item


def collect_participant(
    role: str,
    source: tuple[str, str, Path],
    baseline: dict[str, Any] | None,
    from_start: bool,
    through: datetime,
) -> dict[str, Any]:
    kind, thread_id, path = source
    if baseline is not None:
        if baseline.get("thread_id") != thread_id or baseline.get("source_kind") != kind:
            raise UsageError(f"participant {role!r} source does not match its checkpoint")
        if baseline.get("source_path_hash") != source_path_hash(path):
            raise UsageError(f"participant {role!r} transcript path differs from its checkpoint")
        cursor = baseline.get("cursor_byte")
        previous = baseline.get("total_token_usage")
        model = baseline.get("model")
        if not isinstance(cursor, int) or not isinstance(previous, dict):
            raise UsageError(f"participant {role!r} checkpoint is incomplete")
        previous = clean_counters(previous)
    elif from_start:
        cursor = 0
        previous = {field: 0 for field in USAGE_FIELDS}
        model = None
    else:
        raise UsageError(f"participant {role!r} is new; specify --from-start {role} only for a fresh, task-bound transcript")

    try:
        records, end_cursor = read_metadata(path, cursor)
    except UsageError as exc:
        return {
            "role": role,
            "thread_id": thread_id,
            "usage_events_included": 0,
            "duplicate_events_ignored": 0,
            "usage_events_after_boundary": 0,
            "usage_by_model": [],
            "unattributed": None,
            "issues": [str(exc)],
            "cursor_observed_byte": None,
            "complete": False,
        }
    by_model: dict[str, dict[str, int]] = {}
    issues: list[str] = []
    unmapped: dict[str, int] = {"input_tokens": 0, "output_tokens": 0}
    context_models: set[str] = set()
    included = 0
    deduped = 0
    after_boundary = 0
    fields_missing = False
    for _, record in records:
        if record["kind"] == "model":
            context_models.add(record["model"])
            continue
        stamp = record["timestamp"]
        try:
            event_time = parse_utc(stamp) if stamp else None
        except UsageError:
            event_time = None
        if event_time is None:
            issues.append("token_count event has no valid timestamp")
            context_models.clear()
            continue
        if event_time > through:
            after_boundary += 1
            context_models.clear()
            continue

        current = clean_counters(record["total"])
        if any(key not in current for key in ("cached_input_tokens", "cache_write_input_tokens")):
            fields_missing = True
        required = ("input_tokens", "output_tokens")
        if any(key not in current or key not in previous for key in required):
            issues.append("input/output cumulative counters missing")
            previous = current
            context_models.clear()
            continue
        changed = any(current.get(key, 0) < previous.get(key, 0) for key in current.keys() & previous.keys())
        if changed:
            issues.append("cumulative usage counter decreased; reset interval excluded")
            previous = current
            context_models.clear()
            continue
        delta = {key: current[key] - previous.get(key, 0) for key in current if key in previous}
        if not any(value for value in delta.values()):
            deduped += 1
            context_models.clear()
            continue

        last = clean_counters(record["last"] or {})
        mismatch = any(
            key in delta and key in last and delta[key] != last[key]
            for key in ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens")
        )
        if mismatch:
            issues.append("cumulative delta does not match last_token_usage; event excluded")
            previous = current
            context_models.clear()
            continue

        if len(context_models) > 1:
            issues.append("multiple models occurred between usage events; event left unattributed")
            unmapped["input_tokens"] += delta["input_tokens"]
            unmapped["output_tokens"] += delta["output_tokens"]
        else:
            event_model = next(iter(context_models), model)
            if not event_model:
                issues.append("model context is missing; event left unattributed")
                unmapped["input_tokens"] += delta["input_tokens"]
                unmapped["output_tokens"] += delta["output_tokens"]
            else:
                model = event_model
                row = by_model.setdefault(event_model, {"input_tokens": 0, "output_tokens": 0})
                row["input_tokens"] += delta["input_tokens"]
                row["output_tokens"] += delta["output_tokens"]
                if "cached_input_tokens" in delta:
                    row["cache_read_tokens"] = row.get("cache_read_tokens", 0) + delta["cached_input_tokens"]
                if "cache_write_input_tokens" in delta:
                    row["cache_write_tokens"] = row.get("cache_write_tokens", 0) + delta["cache_write_input_tokens"]
        previous = current
        included += 1
        context_models.clear()

    rows = [dict(model=name, **usage) for name, usage in sorted(by_model.items())]
    if fields_missing:
        issues.append("cache counters were missing from one or more usage events")
        for row in rows:
            row.pop("cache_read_tokens", None)
            row.pop("cache_write_tokens", None)
    if included == 0 and not by_model:
        issues.append("no positive usage event observed inside the selected window")
    return {
        "role": role,
        "thread_id": thread_id,
        "window_source": "cumulative total_token_usage deltas; duplicate totals ignored",
        "usage_events_included": included,
        "duplicate_events_ignored": deduped,
        "usage_events_after_boundary": after_boundary,
        "usage_by_model": rows,
        "unattributed": unmapped if any(unmapped.values()) else None,
        "issues": sorted(set(issues)),
        "cursor_observed_byte": end_cursor,
        "complete": not issues and not any(unmapped.values()),
    }


def collect(args: argparse.Namespace) -> dict[str, Any]:
    checkpoint = load_checkpoint(Path(args.checkpoint))
    through = parse_utc(args.through)
    sources, source_errors = parse_participants(args.participant, allow_missing=True)
    baseline_participants = checkpoint["participants"]
    from_start_roles = set(args.from_start)
    if not from_start_roles.issubset(sources):
        raise UsageError("each --from-start role must also have a --participant source")
    if set(baseline_participants) - set(sources):
        raise UsageError("repeat every checkpoint participant as --participant role=thread:<id> or role=file:<path>")
    participant_results = []
    for role, source in sources.items():
        if source is None:
            participant_results.append({
                "role": role,
                "thread_id": baseline_participants.get(role, {}).get("thread_id"),
                "usage_events_included": 0,
                "duplicate_events_ignored": 0,
                "usage_events_after_boundary": 0,
                "usage_by_model": [],
                "unattributed": None,
                "issues": [source_errors[role]],
                "cursor_observed_byte": None,
                "complete": False,
            })
            continue
        try:
            participant_results.append(
                collect_participant(
                    role,
                    source,
                    baseline_participants.get(role),
                    role in from_start_roles,
                    through,
                )
            )
        except UsageError:
            participant_results.append({
                "role": role,
                "thread_id": source[1],
                "usage_events_included": 0,
                "duplicate_events_ignored": 0,
                "usage_events_after_boundary": 0,
                "usage_by_model": [],
                "unattributed": None,
                "issues": ["participant transcript does not match the checkpoint or is unavailable"],
                "cursor_observed_byte": None,
                "complete": False,
            })
    combined: dict[str, dict[str, int]] = {}
    for participant in participant_results:
        for row in participant["usage_by_model"]:
            target = combined.setdefault(row["model"], {"input_tokens": 0, "output_tokens": 0})
            for key in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens"):
                if key in row:
                    target[key] = target.get(key, 0) + row[key]
    ai_usage = [dict(model=model, **usage) for model, usage in sorted(combined.items())]
    complete = all(participant["complete"] for participant in participant_results)
    return {
        "format": FORMAT,
        "workspace_id": checkpoint["workspace_id"],
        "task_id": checkpoint["task_id"],
        "session_id": checkpoint["session_id"],
        "window": {
            "started_at_utc": checkpoint["captured_at_utc"],
            "ended_at_utc": args.through,
            "boundary_basis": "Codex usage event timestamps inside the explicit checkpoint-to-end window",
        },
        "participants": participant_results,
        "session_usage_by_model": ai_usage,
        "stop_session_ai_usage": ai_usage if ai_usage else None,
        "completeness": "complete" if complete and ai_usage else "partial" if ai_usage else "not available",
        "source": "Codex rollout JSONL metadata: event_msg/token_count.payload.info.total_token_usage deltas, model from preceding turn_context.payload.model",
        "cache_note": "cache_read_tokens maps cached_input_tokens and remains a separate subset; it is not added to input_tokens",
        "limitations": [
            "Exact for observed cumulative counter deltas within the selected rollout event window; a token_count event cannot be split if its model request straddles the JK timer boundary.",
            "A --from-start participant is complete only when its exact transcript is fresh and belongs solely to this JK task session.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    checkpoint = sub.add_parser("checkpoint", help="capture a baseline immediately after JK start_session")
    checkpoint.add_argument("--workspace-id", required=True)
    checkpoint.add_argument("--task-id", required=True)
    checkpoint.add_argument("--session-id", required=True)
    checkpoint.add_argument("--participant", action="append", default=[], metavar="ROLE=thread:ID|file:PATH")
    collect_parser = sub.add_parser("collect", help="collect exact deltas through the confirmed JK stop time")
    collect_parser.add_argument("--checkpoint", required=True)
    collect_parser.add_argument("--through", required=True, help="confirmed JK ended_at UTC, ISO-8601")
    collect_parser.add_argument("--participant", action="append", default=[], metavar="ROLE=thread:ID|file:PATH")
    collect_parser.add_argument("--from-start", action="append", default=[], metavar="ROLE", help="include a fresh, task-bound executor transcript from its first event")
    args = parser.parse_args()
    try:
        result = make_checkpoint(args) if args.command == "checkpoint" else collect(args)
    except UsageError as exc:
        print(f"jk_usage: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
