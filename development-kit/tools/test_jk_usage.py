import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import jk_usage


def line(record):
    return (json.dumps(record, separators=(",", ":")) + "\n").encode()


def context(model):
    return {"type": "turn_context", "payload": {"model": model}}


def usage(stamp, total, last):
    return {
        "timestamp": stamp,
        "type": "event_msg",
        "payload": {
            "type": "token_count",
            "info": {"total_token_usage": total, "last_token_usage": last},
        },
    }


def counters(input_tokens, output_tokens, cache=0, cache_write=0):
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cache,
        "cache_write_input_tokens": cache_write,
        "reasoning_output_tokens": 0,
        "total_tokens": input_tokens + output_tokens,
    }


class UsageCaptureTests(unittest.TestCase):
    def test_exact_suffix_resolution_checks_session_meta_id(self):
        with tempfile.TemporaryDirectory() as root:
            sessions = Path(root) / "sessions" / "2026" / "12" / "15"
            sessions.mkdir(parents=True)
            thread_id = "thread-123"
            good = sessions / f"rollout-2026-12-15T00-00-00-{thread_id}.jsonl"
            bad = sessions / "rollout-2026-12-15T00-00-01-other.jsonl"
            direct_id = "direct-456"
            direct = sessions / f"{direct_id}.jsonl"
            mismatched = sessions / "wrong-789.jsonl"
            good.write_bytes(line({"type": "session_meta", "payload": {"id": thread_id}}))
            bad.write_bytes(line({"type": "session_meta", "payload": {"id": "different"}}))
            direct.write_bytes(line({"type": "session_meta", "payload": {"id": direct_id}}))
            mismatched.write_bytes(line({"type": "session_meta", "payload": {"id": "not-789"}}))
            with patch.dict(os.environ, {"CODEX_HOME": root}):
                kind, resolved_id, resolved_path = jk_usage.resolve_source(f"thread:{thread_id}")
            self.assertEqual((kind, resolved_id, resolved_path), ("thread", thread_id, good))
            with patch.dict(os.environ, {"CODEX_HOME": root}):
                self.assertEqual(jk_usage.resolve_source(f"thread:{direct_id}")[2], direct)
                with self.assertRaises(jk_usage.UsageError):
                    jk_usage.resolve_source("thread:wrong-789")

    def test_checkpoint_collect_deduplicates_and_groups_by_model(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "thread-123.jsonl"
            baseline = counters(100, 10, 50, 5)
            path.write_bytes(
                line(context("gpt-6-luna"))
                + line(usage("2026-12-15T00:00:01Z", baseline, baseline))
            )
            snapshot = jk_usage.snapshot("parent", ("file", path.stem, path))
            checkpoint = {
                "format": jk_usage.FORMAT,
                "workspace_id": "workspace",
                "task_id": "task",
                "session_id": "jk-session",
                "captured_at_utc": "2026-12-15T00:00:02Z",
                "participants": {"parent": snapshot},
            }
            checkpoint_path = Path(root) / "checkpoint.json"
            checkpoint_path.write_text(json.dumps(checkpoint), encoding="utf-8")
            first = counters(120, 14, 55, 6)
            second = counters(128, 16, 59, 6)
            with path.open("ab") as stream:
                stream.write(line(context("gpt-6-luna")))
                stream.write(line(usage("2026-12-15T00:00:03Z", first, counters(20, 4, 5, 1))))
                stream.write(line(usage("2026-12-15T00:00:04Z", first, counters(20, 4, 5, 1))))
                stream.write(line(context("gpt-6.2-sol")))
                stream.write(line(usage("2026-12-15T00:00:05Z", second, counters(8, 2, 4, 0))))
            args = type("Args", (), {
                "checkpoint": str(checkpoint_path),
                "through": "2026-12-15T00:00:05Z",
                "participant": [f"parent=file:{path}"],
                "from_start": [],
            })()
            result = jk_usage.collect(args)
            self.assertEqual(result["completeness"], "complete")
            self.assertEqual(result["participants"][0]["duplicate_events_ignored"], 1)
            self.assertEqual(
                {row["model"]: row for row in result["stop_session_ai_usage"]},
                {
                    "gpt-6.2-sol": {"model": "gpt-6.2-sol", "input_tokens": 8, "output_tokens": 2, "cache_read_tokens": 4, "cache_write_tokens": 0},
                    "gpt-6-luna": {"model": "gpt-6-luna", "input_tokens": 20, "output_tokens": 4, "cache_read_tokens": 5, "cache_write_tokens": 1},
                },
            )

    def test_counter_reset_and_missing_input_output_are_partial(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "thread-123.jsonl"
            baseline = counters(10, 2)
            path.write_bytes(line(context("gpt-6-luna")) + line(usage("2026-12-15T00:00:01Z", baseline, baseline)))
            snapshot = jk_usage.snapshot("parent", ("file", path.stem, path))
            reset = counters(4, 1)
            after_reset = counters(5, 2)
            missing = counters(6, 3)
            missing.pop("output_tokens")
            with path.open("ab") as stream:
                stream.write(line(usage("2026-12-15T00:00:02Z", reset, reset)))
                stream.write(line(usage("2026-12-15T00:00:03Z", after_reset, counters(1, 1))))
                stream.write(line(usage("2026-12-15T00:00:04Z", missing, counters(1, 1))))
            result = jk_usage.collect_participant(
                "parent",
                ("file", path.stem, path),
                snapshot,
                False,
                jk_usage.parse_utc("2026-12-15T00:00:10Z"),
            )
            self.assertFalse(result["complete"])
            self.assertTrue(any("decreased" in issue for issue in result["issues"]))
            self.assertTrue(any("missing" in issue for issue in result["issues"]))

    def test_shortened_transcript_and_empty_window_are_not_complete(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "thread-123.jsonl"
            baseline = counters(10, 2)
            path.write_bytes(line(context("gpt-6-luna")) + line(usage("2026-12-15T00:00:01Z", baseline, baseline)))
            snapshot = jk_usage.snapshot("parent", ("file", path.stem, path))
            empty_window = jk_usage.collect_participant(
                "parent",
                ("file", path.stem, path),
                snapshot,
                False,
                jk_usage.parse_utc("2026-12-15T00:00:10Z"),
            )
            self.assertFalse(empty_window["complete"])
            self.assertIn("no positive usage", empty_window["issues"][-1])
            path.write_bytes(b"short\n")
            result = jk_usage.collect_participant(
                "parent",
                ("file", path.stem, path),
                snapshot,
                False,
                jk_usage.parse_utc("2026-12-15T00:00:10Z"),
            )
            self.assertFalse(result["complete"])
            self.assertIn("shortened", result["issues"][0])

    def test_missing_checkpoint_transcript_is_unavailable(self):
        with tempfile.TemporaryDirectory() as root:
            checkpoint = {
                "format": jk_usage.FORMAT,
                "workspace_id": "workspace",
                "task_id": "task",
                "session_id": "jk-session",
                "captured_at_utc": "2026-12-15T00:00:02Z",
                "participants": {"parent": {
                    "role": "parent",
                    "source_kind": "thread",
                    "thread_id": "missing-thread",
                    "cursor_byte": 100,
                    "total_token_usage": counters(10, 2),
                    "model": "gpt-6-luna",
                    "source_path_hash": "unused",
                }},
            }
            checkpoint_path = Path(root) / "checkpoint.json"
            checkpoint_path.write_text(json.dumps(checkpoint), encoding="utf-8")
            args = type("Args", (), {
                "checkpoint": str(checkpoint_path),
                "through": "2026-12-15T00:00:10Z",
                "participant": ["parent=thread:missing-thread"],
                "from_start": [],
            })()
            with patch.dict(os.environ, {"CODEX_HOME": root}):
                result = jk_usage.collect(args)
            self.assertEqual(result["completeness"], "not available")
            self.assertFalse(result["participants"][0]["complete"])
            self.assertIsNone(result["stop_session_ai_usage"])


if __name__ == "__main__":
    unittest.main()
