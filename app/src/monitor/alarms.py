import logging

logger = logging.getLogger("monitor.alarms")


class AlarmNotifier:
    """Decides which status changes maintenance staff should be told about."""

    def __init__(self, gateway):
        self._gateway = gateway

    def on_status_changed(self, equipment: dict, previous_status: str) -> None:
        new_status = equipment["status"]
        if new_status == previous_status:
            return

        if new_status == "ALARM":
            title = f"[ALARM] {equipment['name']} ({equipment['id']})"
            severity = "high"
        elif previous_status == "ALARM":
            title = f"[RECOVERED] {equipment['name']} ({equipment['id']})"
            severity = "info"
        else:
            return

        self._gateway.send(
            {
                "title": title,
                "severity": severity,
                "equipment_id": equipment["id"],
                "line": equipment["line"],
                "status": new_status,
                "previous_status": previous_status,
                "reason": equipment["status_reason"],
            }
        )
