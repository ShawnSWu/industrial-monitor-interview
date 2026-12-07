import itertools
import os
import threading
import time
from datetime import datetime, timezone

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Notification Gateway (mock)")

_lock = threading.Lock()
_ids = itertools.count(1)
_messages: list[dict] = []
_config = {"delay_seconds": float(os.environ.get("GATEWAY_DELAY_SECONDS", "2"))}


class GatewayConfig(BaseModel):
    delay_seconds: float


@app.post("/notifications")
def send_notification(message: dict):
    with _lock:
        notification_id = f"N-{next(_ids):05d}"
        _messages.append(
            {
                "id": notification_id,
                "dispatched_at": datetime.now(timezone.utc).isoformat(),
                **message,
            }
        )

    time.sleep(_config["delay_seconds"])
    return {"id": notification_id}


@app.get("/messages")
def list_messages():
    with _lock:
        return list(_messages)


@app.delete("/messages")
def clear_messages():
    with _lock:
        _messages.clear()
    return {"cleared": True}


@app.get("/config")
def get_config():
    return _config


@app.put("/config")
def set_config(config: GatewayConfig):
    _config["delay_seconds"] = config.delay_seconds
    return _config
