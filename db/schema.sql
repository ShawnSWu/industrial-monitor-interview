CREATE TABLE equipment (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    line          TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'RUNNING',
    status_reason TEXT,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE equipment_event (
    id           BIGSERIAL PRIMARY KEY,
    equipment_id TEXT NOT NULL REFERENCES equipment (id),
    status       TEXT NOT NULL,
    reason       TEXT,
    received_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_equipment_event_equipment ON equipment_event (equipment_id, received_at DESC);

INSERT INTO equipment (id, name, line) VALUES
    ('PRESS-01', 'Hydraulic Press 1',  'Line A'),
    ('PRESS-02', 'Hydraulic Press 2',  'Line A'),
    ('CNC-01',   'CNC Machining Center 1', 'Line B'),
    ('CNC-02',   'CNC Machining Center 2', 'Line B'),
    ('CONV-01',  'Main Conveyor',      'Line A'),
    ('ROBOT-01', 'Palletizing Robot',  'Packaging');
