import logging

from sqlalchemy.engine import Engine

from . import repository
from .alarms import AlarmNotifier

logger = logging.getLogger("monitor.service")


class EquipmentNotFound(Exception):
    pass


class EquipmentService:
    def __init__(self, engine: Engine, alarm_notifier: AlarmNotifier):
        self._engine = engine
        self._alarm_notifier = alarm_notifier

    def list_equipment(self) -> list[dict]:
        with self._engine.connect() as conn:
            return repository.list_equipment(conn)

    def get_equipment(self, equipment_id: str) -> dict:
        with self._engine.connect() as conn:
            equipment = repository.get_equipment(conn, equipment_id)
        if equipment is None:
            raise EquipmentNotFound(equipment_id)
        return equipment

    def list_events(self, equipment_id: str) -> list[dict]:
        self.get_equipment(equipment_id)
        with self._engine.connect() as conn:
            return repository.list_events(conn, equipment_id)

    def handle_status_event(self, equipment_id: str, status: str, reason: str | None) -> dict:
        logger.info("Event received: %s -> %s (%s)", equipment_id, status, reason)

        with self._engine.begin() as conn:
            current = repository.get_equipment_for_update(conn, equipment_id)
            if current is None:
                raise EquipmentNotFound(equipment_id)

            updated = repository.update_status(conn, equipment_id, status, reason)
            repository.insert_event(conn, equipment_id, status, reason)
            logger.info("Status updated: %s %s -> %s", equipment_id, current["status"], status)

            self._alarm_notifier.on_status_changed(updated, previous_status=current["status"])

        logger.info("Event processed: %s", equipment_id)
        return updated
