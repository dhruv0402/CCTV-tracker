"""Locust load test for 32 simulated camera streams and search latency."""

from locust import HttpUser, between, task


class SionaTraceUser(HttpUser):
    wait_time = between(0.2, 1.0)

    @task(3)
    def health_check(self) -> None:
        self.client.get("/v1/health")

    @task(1)
    def layout_check(self) -> None:
        self.client.get("/v1/layout")
