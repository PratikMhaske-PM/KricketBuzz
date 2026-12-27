from datetime import datetime, timezone
from typing import Any


def make_replay_complete_event(match_id: str, last_seq: int, replayed_count: int) -> dict[str, Any]:
    return {
        "type": "replay_complete",
        "match_id": match_id,
        "last_seq": last_seq,
        "replayed_count": replayed_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def make_heartbeat_event() -> dict[str, Any]:
    return {
        "type": "ping",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def make_error_event(detail: str) -> dict[str, Any]:
    return {
        "type": "error",
        "detail": detail,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
