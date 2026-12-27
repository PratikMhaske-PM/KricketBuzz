import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ball import ExtraType
from app.services.match_service import simulate_single_ball
from app.services.scoring_service import format_overs, runs_to_bucket, score_prediction


def test_format_overs():
    assert format_overs(0) == "0.0"
    assert format_overs(1) == "0.1"
    assert format_overs(6) == "1.0"
    assert format_overs(27) == "4.3"


def test_bucket_and_scoring_rules():
    assert runs_to_bucket(0) == "0-5"
    assert runs_to_bucket(5) == "0-5"
    assert runs_to_bucket(6) == "6-10"
    assert runs_to_bucket(10) == "6-10"
    assert runs_to_bucket(11) == "11+"
    assert runs_to_bucket(24) == "11+"

    assert score_prediction("0-5", "0-5") == 10
    assert score_prediction("6-10", "6-10") == 10
    assert score_prediction("11+", "11+") == 10

    assert score_prediction("0-5", "6-10") == 3
    assert score_prediction("6-10", "0-5") == 3
    assert score_prediction("6-10", "11+") == 3
    assert score_prediction("11+", "6-10") == 3

    assert score_prediction("0-5", "11+") == 0
    assert score_prediction("11+", "0-5") == 0


@pytest.mark.asyncio
async def test_legal_and_illegal_deliveries_and_sequence(
    db_session: AsyncSession,
    client: AsyncClient,
):
    b1 = await simulate_single_ball(db_session, "demo", outcome="4", publish=False, enqueue_commentary=False)
    assert b1.seq == 1
    assert b1.is_legal is True
    assert b1.team_runs_after == 4
    assert b1.overs_after == "0.1"

    b2 = await simulate_single_ball(db_session, "demo", outcome="WD", publish=False, enqueue_commentary=False)
    assert b2.seq == 2
    assert b2.is_legal is False
    assert b2.extra_type == ExtraType.WIDE.value
    assert b2.team_runs_after == 5
    # Overs MUST remain 0.1 after a wide!
    assert b2.overs_after == "0.1"

    b3 = await simulate_single_ball(db_session, "demo", outcome="NB", publish=False, enqueue_commentary=False)
    assert b3.seq == 3
    assert b3.is_legal is False
    assert b3.overs_after == "0.1"

    b4 = await simulate_single_ball(db_session, "demo", outcome="6", publish=False, enqueue_commentary=False)
    assert b4.seq == 4
    assert b4.is_legal is True
    assert b4.overs_after == "0.2"

    b5 = await simulate_single_ball(db_session, "demo", outcome="W", publish=False, enqueue_commentary=False)
    assert b5.seq == 5
    assert b5.is_wicket is True
    assert b5.team_wickets_after == 1
    assert b5.overs_after == "0.3"

    # Check replay endpoint since=2 returns strictly seq 3, 4, 5
    resp = await client.get("/api/matches/demo/balls?since=2")
    assert resp.status_code == 200
    body = resp.json()
    assert body["last_seq"] == 5
    assert [b["seq"] for b in body["balls"]] == [3, 4, 5]
