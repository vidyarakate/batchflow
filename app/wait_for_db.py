import os
import socket
import time


host = os.environ.get("DATABASE_HOST", "mysql")
port = int(os.environ.get("DATABASE_PORT", "3306"))
timeout_seconds = int(os.environ.get("DATABASE_WAIT_TIMEOUT", "120"))
deadline = time.monotonic() + timeout_seconds

while time.monotonic() < deadline:
    try:
        with socket.create_connection((host, port), timeout=3):
            print(f"Database is reachable at {host}:{port}")
            raise SystemExit(0)
    except OSError as exc:
        print(f"Waiting for database at {host}:{port}: {exc}")
        time.sleep(2)

raise SystemExit(f"Database is not reachable at {host}:{port}")
