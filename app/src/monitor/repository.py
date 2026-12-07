from sqlalchemy import text
from sqlalchemy.engine import Connection

_EQUIPMENT_COLUMNS = "id, name, line, status, status_reason, updated_at"


def list_equipment(conn: Connection) -> list[dict]:
    rows = conn.execute(text(f"SELECT {_EQUIPMENT_COLUMNS} FROM equipment ORDER BY id"))
    return [dict(r) for r in rows.mappings()]


def get_equipment(conn: Connection, equipment_id: str) -> dict | None:
    row = conn.execute(
        text(f"SELECT {_EQUIPMENT_COLUMNS} FROM equipment WHERE id = :id"),
        {"id": equipment_id},
    ).mappings().first()
    return dict(row) if row else None


def get_equipment_for_update(conn: Connection, equipment_id: str) -> dict | None:
    row = conn.execute(
        text(f"SELECT {_EQUIPMENT_COLUMNS} FROM equipment WHERE id = :id FOR UPDATE"),
        {"id": equipment_id},
    ).mappings().first()
    return dict(row) if row else None


def update_status(conn: Connection, equipment_id: str, status: str, reason: str | None) -> dict:
    row = conn.execute(
        text(
            f"""
            UPDATE equipment
               SET status = :status, status_reason = :reason, updated_at = now()
             WHERE id = :id
         RETURNING {_EQUIPMENT_COLUMNS}
            """
        ),
        {"id": equipment_id, "status": status, "reason": reason},
    ).mappings().one()
    return dict(row)


def insert_event(conn: Connection, equipment_id: str, status: str, reason: str | None) -> None:
    conn.execute(
        text(
            "INSERT INTO equipment_event (equipment_id, status, reason) "
            "VALUES (:id, :status, :reason)"
        ),
        {"id": equipment_id, "status": status, "reason": reason},
    )


def list_events(conn: Connection, equipment_id: str, limit: int = 50) -> list[dict]:
    rows = conn.execute(
        text(
            "SELECT id, equipment_id, status, reason, received_at FROM equipment_event "
            "WHERE equipment_id = :id ORDER BY received_at DESC, id DESC LIMIT :limit"
        ),
        {"id": equipment_id, "limit": limit},
    )
    return [dict(r) for r in rows.mappings()]
