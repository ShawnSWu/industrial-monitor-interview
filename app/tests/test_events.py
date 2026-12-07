def test_list_equipment(client):
    response = client.get("/equipment")

    assert response.status_code == 200
    assert {e["id"] for e in response.json()} >= {"PRESS-01", "CNC-01"}


def test_alarm_event_updates_status_and_notifies(client, gateway):
    response = client.post(
        "/equipment/PRESS-01/events", json={"status": "ALARM", "reason": "Hydraulic pressure low"}
    )

    assert response.status_code == 200
    assert client.get("/equipment/PRESS-01").json()["status"] == "ALARM"
    assert [m["title"] for m in gateway.sent] == ["[ALARM] Hydraulic Press 1 (PRESS-01)"]


def test_recovery_from_alarm_notifies(client, gateway):
    client.post("/equipment/CNC-01/events", json={"status": "ALARM", "reason": "Spindle overload"})
    client.post("/equipment/CNC-01/events", json={"status": "RUNNING", "reason": "Cleared"})

    assert [m["status"] for m in gateway.sent] == ["ALARM", "RUNNING"]


def test_non_alarm_change_does_not_notify(client, gateway):
    client.post("/equipment/CONV-01/events", json={"status": "IDLE"})

    assert gateway.sent == []


def test_event_is_recorded(client):
    client.post("/equipment/ROBOT-01/events", json={"status": "STOPPED", "reason": "Planned maintenance"})

    events = client.get("/equipment/ROBOT-01/events").json()
    assert [(e["status"], e["reason"]) for e in events] == [("STOPPED", "Planned maintenance")]


def test_unknown_equipment_returns_404(client):
    response = client.post("/equipment/NOPE-99/events", json={"status": "ALARM"})

    assert response.status_code == 404
