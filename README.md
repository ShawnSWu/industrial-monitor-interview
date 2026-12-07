# Equipment Monitor

A service that monitors equipment in a factory. Edge collectors on the shop floor send equipment status changes to this service. The service:

- Saves the current status of each machine and a history of status changes
- Provides an API for the control room dashboard
- Notifies maintenance staff (SMS / email / Teams) through the plant notification gateway when a machine goes into ALARM or recovers from ALARM

```text
```text
                    Equipment Simulator
                   /                   \
          status events          dashboard requests
                |                        |
                v                        v
        +--------------------------------------+
        |        Equipment Monitor API         |
        +--------------------------------------+
                |                        |
                v                        v
       +----------------+      +----------------------+
       |   PostgreSQL   |      | Notification Gateway |
       | status/history |      |       (mock)         |
       +----------------+      +----------------------+
```
```

## Reported problems

The maintenance team and the control room reported these problems:

1. **When a machine changes status many times in a short time, or several machines have problems at the same time, the dashboard is slow to update.** Sometimes it takes several seconds or more to show the latest status.
2. **Maintenance staff sometimes get an alarm notification, but when they check the dashboard, the machine shows a normal status and the alarm is not in its history.** Some people also got the same alarm notification twice.

`logs/monitor-app.log` is a service log captured when the problems were reported.

## Your task

1. Find the cause of the two problems above, and explain how you found it.
2. Change the code to fix the problems.
3. Add tests that show your change works.
4. Explain any limits or risks of your solution.

You can use any tools you normally use, **including AI tools**. Please share your screen and talk through your thinking as you work. We care more about how you investigate and make decisions than about the final code.

## Start the environment

You need Docker Desktop.

```bash
docker compose up -d --build
docker compose build simulator
```

After the services start:

| Service | URL |
|---|---|
| Equipment Monitor API | http://localhost:8000/docs |
| Notification Gateway (mock) | http://localhost:8081/docs |

View the service log:

```bash
docker compose logs -f app
```

Connect to the database:

```bash
docker compose exec db psql -U monitor -d monitor
```

Reset all data:

```bash
docker compose down -v && docker compose up -d
```

## Run tests

```bash
docker compose exec app pytest -q
```

Tests use a separate `monitor_test` database, so they do not change the demo data. The `app/` folder is mounted into the container, so the service reloads automatically when you change the code.

## Equipment simulator

The simulator sends status events like the equipment on the shop floor:

```bash
docker compose run --rm simulator --help
```

| Command | Description |
|---|---|
| `send <equipment> <status>` | Send one status event, for example `send PRESS-01 ALARM` |
| `burst <equipment> --count N` | Send N status changes for one machine in a short time |
| `shift --duration <seconds>` | Send random events for all machines while a dashboard keeps refreshing |
| `status` | Show the current status of all machines |
| `events <equipment>` | Show the status history of one machine |
| `messages` | Show the notifications the gateway has sent to maintenance staff |
| `gateway-delay <seconds>` | Change how long the gateway takes to respond (simulates a slow SMS / email provider) |

Statuses: `RUNNING`, `IDLE`, `STOPPED`, `ALARM`.

Equipment: `PRESS-01`, `PRESS-02`, `CNC-01`, `CNC-02`, `CONV-01`, `ROBOT-01`.

## Project structure

```text
app/
  src/monitor/
    main.py            API endpoints
    service.py         Equipment status handling
    repository.py      Database access
    alarms.py          Notification rules
    gateway_client.py  Notification gateway client
    config.py / db.py  Settings and database connection
  tests/               Tests
gateway/               Notification gateway (mock)
simulator/             Equipment simulator
db/                    Database schema and seed data
logs/                  Log captured on site
```
