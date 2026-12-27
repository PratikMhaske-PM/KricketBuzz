import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_signup_never_trusts_client_role(client: AsyncClient):
    resp = await client.post(
        "/api/auth/signup",
        json={
            "username": "hacker_fan",
            "email": "hacker@krikbuzz.live",
            "password": "Password123!",
            "role": "ADMIN",  # MUST be ignored server-side
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "FAN"
    assert data["access_token"]


@pytest.mark.asyncio
async def test_login_success_and_wrong_password(client: AsyncClient):
    await client.post(
        "/api/auth/signup",
        json={
            "username": "virat_fan",
            "email": "virat@krikbuzz.live",
            "password": "CorrectPassword1!",
        },
    )

    ok = await client.post(
        "/api/auth/login",
        json={"email": "virat@krikbuzz.live", "password": "CorrectPassword1!"},
    )
    assert ok.status_code == 200
    assert ok.json()["token_type"] == "bearer"

    bad = await client.post(
        "/api/auth/login",
        json={"email": "virat@krikbuzz.live", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401


@pytest.mark.asyncio
async def test_simulate_endpoint_rbac_enforced(
    client: AsyncClient,
    fan_token: str,
    admin_token: str,
):
    unauth = await client.post("/api/matches/demo/simulate", json={"action": "ball"})
    assert unauth.status_code == 401

    fan_resp = await client.post(
        "/api/matches/demo/simulate",
        headers={"Authorization": f"Bearer {fan_token}"},
        json={"action": "ball"},
    )
    assert fan_resp.status_code == 403

    admin_resp = await client.post(
        "/api/matches/demo/simulate",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"action": "ball", "outcome": "4"},
    )
    assert admin_resp.status_code == 200
    assert admin_resp.json()["generated_balls"] == 1
    assert admin_resp.json()["last_seq"] == 1
