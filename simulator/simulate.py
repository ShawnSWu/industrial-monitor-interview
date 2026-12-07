import argparse
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

MONITOR_URL = os.environ.get("MONITOR_URL", "http://localhost:8000")
GATEWAY_URL = os.environ.get("GATEWAY_URL", "http://localhost:8081")
EQUIPMENT = ["PRESS-01", "PRESS-02", "CNC-01", "CNC-02", "CONV-01", "ROBOT-01"]
REASONS = {
    "ALARM": ["Hydraulic pressure low", "Spindle overload", "Emergency stop pressed", "Motor overheat"],
    "RUNNING": ["Cleared by operator", "Auto reset"],
    "IDLE": ["Waiting for material"],
    "STOPPED": ["Planned maintenance"],
}

_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(f"{time.strftime('%H:%M:%S')}  {msg}", flush=True)


def send_event(client: httpx.Client, equipment_id: str, status: str, reason: str | None = None) -> None:
    reason = reason or random.choice(REASONS[status])
    start = time.perf_counter()
    try:
        r = client.post(f"{MONITOR_URL}/equipment/{equipment_id}/events", json={"status": status, "reason": reason})
        elapsed = time.perf_counter() - start
        log(f"{equipment_id:<9} {status:<8} -> HTTP {r.status_code}  ({elapsed:5.2f}s)")
    except httpx.HTTPError as exc:
        elapsed = time.perf_counter() - start
        log(f"{equipment_id:<9} {status:<8} -> {type(exc).__name__}  ({elapsed:5.2f}s)")


def cmd_send(args) -> None:
    with httpx.Client(timeout=60) as client:
        send_event(client, args.equipment, args.status, args.reason)


def cmd_burst(args) -> None:
    """Several status changes for ONE machine arriving at almost the same time (e.g. a flapping sensor)."""
    statuses = ["ALARM" if i % 2 == 0 else "RUNNING" for i in range(args.count)]
    with httpx.Client(timeout=60) as client, ThreadPoolExecutor(max_workers=args.count) as pool:
        for status in statuses:
            pool.submit(send_event, client, args.equipment, status)
            time.sleep(0.05)


def cmd_shift(args) -> None:
    """Random events across the whole plant while an operator dashboard polls the equipment list."""
    stop = threading.Event()

    def dashboard() -> None:
        with httpx.Client(timeout=60) as client:
            while not stop.is_set():
                start = time.perf_counter()
                try:
                    client.get(f"{MONITOR_URL}/equipment").raise_for_status()
                    log(f"[dashboard] equipment list refreshed ({time.perf_counter() - start:5.2f}s)")
                except httpx.HTTPError as exc:
                    log(f"[dashboard] refresh failed: {type(exc).__name__}")
                stop.wait(1)

    threading.Thread(target=dashboard, daemon=True).start()
    deadline = time.time() + args.duration
    with httpx.Client(timeout=60) as client, ThreadPoolExecutor(max_workers=32) as pool:
        while time.time() < deadline:
            equipment = random.choice(EQUIPMENT)
            status = random.choice(["ALARM", "ALARM", "RUNNING", "RUNNING", "IDLE", "STOPPED"])
            pool.submit(send_event, client, equipment, status)
            time.sleep(1 / args.rate)
    stop.set()


def cmd_status(_args) -> None:
    equipment = httpx.get(f"{MONITOR_URL}/equipment", timeout=30).json()
    print(f"{'ID':<10}{'STATUS':<10}{'UPDATED AT':<34}REASON")
    for e in equipment:
        print(f"{e['id']:<10}{e['status']:<10}{e['updated_at']:<34}{e['status_reason'] or ''}")


def cmd_events(args) -> None:
    events = httpx.get(f"{MONITOR_URL}/equipment/{args.equipment}/events", timeout=30).json()
    for e in events:
        print(f"{e['received_at']}  {e['status']:<8} {e['reason'] or ''}")


def cmd_messages(_args) -> None:
    for m in httpx.get(f"{GATEWAY_URL}/messages", timeout=30).json():
        print(f"{m['dispatched_at']}  {m['id']}  {m['title']}  ({m.get('reason') or ''})")


def cmd_gateway_delay(args) -> None:
    r = httpx.put(f"{GATEWAY_URL}/config", json={"delay_seconds": args.seconds}, timeout=10)
    print(f"Gateway acknowledgement delay set to {r.json()['delay_seconds']}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Equipment signal simulator")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("send", help="send one status event")
    p.add_argument("equipment")
    p.add_argument("status", choices=list(REASONS))
    p.add_argument("--reason")
    p.set_defaults(func=cmd_send)

    p = sub.add_parser("burst", help="send several status changes for one machine at once")
    p.add_argument("equipment")
    p.add_argument("--count", type=int, default=6)
    p.set_defaults(func=cmd_burst)

    p = sub.add_parser("shift", help="random plant-wide events while a dashboard polls")
    p.add_argument("--duration", type=int, default=20, help="seconds")
    p.add_argument("--rate", type=float, default=10, help="events per second")
    p.set_defaults(func=cmd_shift)

    sub.add_parser("status", help="show current equipment status").set_defaults(func=cmd_status)

    p = sub.add_parser("events", help="show stored events for one machine")
    p.add_argument("equipment")
    p.set_defaults(func=cmd_events)

    sub.add_parser("messages", help="show notifications dispatched by the gateway").set_defaults(func=cmd_messages)

    p = sub.add_parser("gateway-delay", help="change gateway acknowledgement delay")
    p.add_argument("seconds", type=float)
    p.set_defaults(func=cmd_gateway_delay)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
