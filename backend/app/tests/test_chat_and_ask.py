import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_chat_moderation_blocks_abusive_message(
    client: AsyncClient,
    fan_token: str,
):
    headers = {"Authorization": f"Bearer {fan_token}"}

    bad = await client.post(
        "/api/matches/demo/chat",
        headers=headers,
        json={"message": "You are an idiot and total garbage!"},
    )
    assert bad.status_code == 422

    good = await client.post(
        "/api/matches/demo/chat",
        headers=headers,
        json={"message": "What a cracking cover drive! Let's go!"},
    )
    assert good.status_code == 201
    assert good.json()["username"] == "rohit_fan"


@pytest.mark.asyncio
async def test_ask_the_match_sql_facts_and_refusal(
    client: AsyncClient,
    admin_token: str,
):
    headers = {"Authorization": f"Bearer {admin_token}"}
    await client.post("/api/matches/demo/simulate", headers=headers, json={"action": "ball", "outcome": "4"})
    await client.post("/api/matches/demo/simulate", headers=headers, json={"action": "ball", "outcome": "6"})

    top_resp = await client.post("/api/matches/demo/ask", json={"question": "Who is the top scorer?"})
    assert top_resp.status_code == 200
    assert "10 runs" in top_resp.json()["answer"]

    score_resp = await client.post("/api/matches/demo/ask", json={"question": "What are the total runs?"})
    assert score_resp.status_code == 200
    assert "10/0" in score_resp.json()["answer"]

    crr_resp = await client.post("/api/matches/demo/ask", json={"question": "What is the current run rate?"})
    assert crr_resp.status_code == 200
    assert "30.00" in crr_resp.json()["answer"]

    unsupported = await client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the stock price of Apple tomorrow?"},
    )
    assert unsupported.status_code == 200
    assert "only answer verified live-match statistics" in unsupported.json()["answer"].lower()
