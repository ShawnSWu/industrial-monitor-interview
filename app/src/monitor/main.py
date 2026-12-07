import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .alarms import AlarmNotifier
from .config import load_settings
from .db import create_db_engine
from .gateway_client import GatewayClient
from .service import EquipmentNotFound, EquipmentService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s.%(msecs)03d %(levelname)-5s [%(threadName)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("monitor.api")

EquipmentStatus = Literal["RUNNING", "IDLE", "STOPPED", "ALARM"]


class StatusEvent(BaseModel):
    status: EquipmentStatus
    reason: str | None = None


class Equipment(BaseModel):
    id: str
    name: str
    line: str
    status: str
    status_reason: str | None
    updated_at: datetime


class EquipmentEvent(BaseModel):
    id: int
    equipment_id: str
    status: str
    reason: str | None
    received_at: datetime


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    engine = create_db_engine(settings.database_url)
    gateway = GatewayClient(settings.gateway_url, settings.gateway_timeout_seconds)
    app.state.service = EquipmentService(engine, AlarmNotifier(gateway))
    yield
    gateway.close()
    engine.dispose()


app = FastAPI(title="Equipment Monitor", lifespan=lifespan)


def get_service(request: Request) -> EquipmentService:
    return request.app.state.service


@app.exception_handler(EquipmentNotFound)
def equipment_not_found(_: Request, exc: EquipmentNotFound):
    return JSONResponse(status_code=404, content={"detail": f"Unknown equipment: {exc}"})


@app.exception_handler(httpx.HTTPError)
def gateway_error(_: Request, exc: httpx.HTTPError):
    logger.error("Notification gateway error: %r", exc)
    return JSONResponse(status_code=502, content={"detail": "Notification gateway error"})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/equipment", response_model=list[Equipment])
def list_equipment(service: EquipmentService = Depends(get_service)):
    return service.list_equipment()


@app.get("/equipment/{equipment_id}", response_model=Equipment)
def get_equipment(equipment_id: str, service: EquipmentService = Depends(get_service)):
    return service.get_equipment(equipment_id)


@app.get("/equipment/{equipment_id}/events", response_model=list[EquipmentEvent])
def list_events(equipment_id: str, service: EquipmentService = Depends(get_service)):
    return service.list_events(equipment_id)


@app.post("/equipment/{equipment_id}/events", response_model=Equipment)
def post_event(
    equipment_id: str, event: StatusEvent, service: EquipmentService = Depends(get_service)
):
    return service.handle_status_event(equipment_id, event.status, event.reason)
