import pytest

from app.websocket.manager import ConnectionManager


class FakeWebSocket:
    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def send_json(self, data: dict) -> None:
        self.sent.append(data)


@pytest.mark.asyncio
async def test_race_free_replay_buffer_deduplicates_and_orders():
    manager = ConnectionManager()
    ws = FakeWebSocket()

    # Step 1: Subscribe in buffering mode BEFORE DB query (since=2)
    conn = manager.subscribe_buffered("demo", ws, since=2)

    # Step 2: Live events seq=4, seq=5, seq=6 arrive WHILE DB replay is running!
    await manager.broadcast_local("demo", {"type": "ball", "seq": 4})
    await manager.broadcast_local("demo", {"type": "ball", "seq": 5})
    await manager.broadcast_local("demo", {"type": "ball", "seq": 6})

    # Ensure nothing was emitted out-of-order yet
    assert ws.sent == []

    # Step 3: Replay historical balls from DB (seq=3, seq=4, seq=5)
    for seq in (3, 4, 5):
        await manager.send_event_dedup(conn, {"type": "ball", "seq": seq})

    # Step 4: Flush buffer & transition atomically to live (4 and 5 MUST be deduplicated, 6 sent!)
    await manager.flush_buffer_and_go_live(conn)

    # Step 5: Subsequent live ball seq=7 goes straight through
    await manager.broadcast_local("demo", {"type": "ball", "seq": 7})

    assert [e["seq"] for e in ws.sent] == [3, 4, 5, 6, 7]
    manager.unsubscribe(conn)
