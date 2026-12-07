import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from monitor.alarms import AlarmNotifier
from monitor.db import create_db_engine
from monitor.main import app, get_service
from monitor.service import EquipmentService

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://monitor:monitor@localhost:5432/monitor_test"
)


class FakeGateway:
    def __init__(self):
        self.sent: list[dict] = []

    def send(self, message: dict) -> str:
        self.sent.append(message)
        return f"FAKE-{len(self.sent)}"


@pytest.fixture(scope="session")
def engine():
    engine = create_db_engine(TEST_DATABASE_URL)
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def reset_db(engine):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM equipment_event"))
        conn.execute(text("UPDATE equipment SET status = 'RUNNING', status_reason = NULL"))
    yield


@pytest.fixture
def gateway():
    return FakeGateway()


@pytest.fixture
def client(engine, gateway):
    service = EquipmentService(engine, AlarmNotifier(gateway))
    app.dependency_overrides[get_service] = lambda: service
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
