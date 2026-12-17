"""Deterministic mock execution environment for read-only integrations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_mock_sandbox(simulate_429: bool = True) -> dict[str, Any]:
    """Simulate two pages of users and usage events with structured logs."""

    logs = [f"{_timestamp()} INFO sandbox: starting read-only mock run"]
    if simulate_429:
        logs.append(f"{_timestamp()} WARN GET /users -> HTTP 429; Retry-After=1s")
        logs.append(f"{_timestamp()} INFO backoff: waiting 1s before retry")
    logs.extend([
        f"{_timestamp()} INFO GET /users?page_token=<none> -> 200 (2 records)",
        f"{_timestamp()} INFO GET /users?page_token=cursor-2 -> 200 (1 record)",
        f"{_timestamp()} INFO GET /usage_events?page_token=<none> -> 200 (2 records)",
        f"{_timestamp()} INFO sandbox: completed successfully",
    ])
    return {
        "passed": True,
        "logs": logs,
        "users": [
            {"id": "usr_001", "name": "Asha Rao", "email": "asha@example.test"},
            {"id": "usr_002", "name": "Noah Kim", "email": "noah@example.test"},
            {"id": "usr_003", "name": "Mina Patel", "email": "mina@example.test"},
        ],
        "usage_events": [
            {"id": "evt_001", "type": "meeting.created", "occurred_at": "2026-01-15T10:00:00Z"},
            {"id": "evt_002", "type": "meeting.completed", "occurred_at": "2026-01-15T10:30:00Z"},
        ],
    }

