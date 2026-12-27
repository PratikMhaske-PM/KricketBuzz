"""Locust load test for Krikbuzz Live API endpoints."""

from locust import HttpUser, between, task


class KrikbuzzFanUser(HttpUser):
    wait_time = between(1.0, 3.0)

    @task(3)
    def view_matches(self) -> None:
        self.client.get("/api/matches")

    @task(4)
    def fetch_demo_scoreboard(self) -> None:
        self.client.get("/api/matches/demo")

    @task(4)
    def replay_demo_balls(self) -> None:
        self.client.get("/api/matches/demo/balls?since=0")

    @task(2)
    def fetch_leaderboard(self) -> None:
        self.client.get("/api/matches/demo/leaderboard")

    @task(1)
    def ask_match_score(self) -> None:
        self.client.post("/api/matches/demo/ask", json={"question": "What are the total runs?"})

    @task(1)
    def health_check(self) -> None:
        self.client.get("/api/health")
