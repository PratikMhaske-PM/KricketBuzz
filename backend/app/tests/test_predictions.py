import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.match_service import simulate_single_ball


@pytest.mark.asyncio
async def test_prediction_lock_uniqueness_and_settlement(
    client: AsyncClient,
    db_session: AsyncSession,
    fan_token: str,
):
    headers = {"Authorization": f"Bearer {fan_token}"}

    # Over 1 is locked immediately when match starts (over 1 is the active over)
    locked_resp = await client.post(
        "/api/matches/demo/predictions",
        headers=headers,
        json={"innings_number": 1, "over_number": 1, "bucket": "6-10"},
    )
    assert locked_resp.status_code == 409

    # Over 2 is unlocked and accepted
    ok_resp = await client.post(
        "/api/matches/demo/predictions",
        headers=headers,
        json={"innings_number": 1, "over_number": 2, "bucket": "6-10"},
    )
    assert ok_resp.status_code == 201
    assert ok_resp.json()["bucket"] == "6-10"

    # Duplicate prediction for same (user, innings, over) rejected with 409
    dup_resp = await client.post(
        "/api/matches/demo/predictions",
        headers=headers,
        json={"innings_number": 1, "over_number": 2, "bucket": "11+"},
    )
    assert dup_resp.status_code == 409

    # Complete over 1 (6 legal balls)
    for _ in range(6):
        await simulate_single_ball(db_session, "demo", outcome="1", publish=False, enqueue_commentary=False)

    # Now over 2 is locked!
    now_locked = await client.post(
        "/api/matches/demo/predictions",
        headers=headers,
        json={"innings_number": 1, "over_number": 2, "bucket": "0-5"},
    )
    assert now_locked.status_code == 409

    # Simulate over 2 with 6 singles -> total 6 runs -> bucket "6-10" (EXACT match => 10 points!)
    for _ in range(6):
        await simulate_single_ball(db_session, "demo", outcome="1", publish=False, enqueue_commentary=False)

    lb_resp = await client.get("/api/matches/demo/leaderboard")
    assert lb_resp.status_code == 200
    entries = lb_resp.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["username"] == "rohit_fan"
    assert entries[0]["points"] == 10
    assert entries[0]["exact_hits"] == 1
