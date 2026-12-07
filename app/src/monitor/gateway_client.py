import logging

import httpx

logger = logging.getLogger("monitor.gateway")


class GatewayClient:
    """Client for the plant notification gateway (SMS / email / Teams to maintenance staff)."""

    def __init__(self, base_url: str, timeout_seconds: float):
        self._client = httpx.Client(base_url=base_url, timeout=timeout_seconds)

    def send(self, message: dict) -> str:
        logger.info("Sending notification: %s", message["title"])
        response = self._client.post("/notifications", json=message)
        response.raise_for_status()
        notification_id = response.json()["id"]
        logger.info("Notification accepted by gateway: id=%s", notification_id)
        return notification_id

    def close(self) -> None:
        self._client.close()
