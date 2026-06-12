import sqlite3
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)
DB_PATH = "/data/calllogs.db"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT,
                token       TEXT UNIQUE,
                number      TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS call_logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                device_token TEXT NOT NULL,
                call_id     INTEGER NOT NULL,
                number      TEXT,
                type        INTEGER,
                date        INTEGER,
                duration    INTEGER,
                synced_at   TEXT DEFAULT (datetime('now')),
                UNIQUE(device_token, call_id)
            )
        """)
        conn.commit()
    log.info("Database initialised at %s", DB_PATH)


@app.route("/calls", methods=["POST"])
def receive_calls():
    device_name  = request.headers.get("Device-Name", "unknown")
    device_token = request.headers.get("Device-Token", "")
    device_number = request.headers.get("Device-Number", None)
    test_run     = request.headers.get("Test-Run") is not None

    if not device_token:
        return jsonify({"error": "Missing Device-Token header"}), 400

    try:
        entries = request.get_json(force=True)
        if not isinstance(entries, list):
            return jsonify({"error": "Payload must be a JSON array"}), 400
    except Exception:
        return jsonify({"error": "Invalid JSON payload"}), 400

    if test_run:
        log.info("TEST RUN from device '%s' (token=%s) — %d entries (not saved)",
                 device_name, device_token, len(entries))
        return jsonify({"status": "test_ok", "received": len(entries)}), 200

    with get_db() as conn:
        # Upsert device record
        conn.execute("""
            INSERT INTO devices (name, token, number)
            VALUES (?, ?, ?)
            ON CONFLICT(token) DO UPDATE SET
                name   = excluded.name,
                number = excluded.number
        """, (device_name, device_token, device_number))

        inserted = 0
        skipped  = 0
        for entry in entries:
            try:
                conn.execute("""
                    INSERT OR IGNORE INTO call_logs
                        (device_token, call_id, number, type, date, duration)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    device_token,
                    entry["ID"],
                    entry.get("NUMBER"),
                    entry.get("TYPE"),
                    entry.get("DATE"),
                    entry.get("DURATION"),
                ))
                if conn.execute("SELECT changes()").fetchone()[0]:
                    inserted += 1
                else:
                    skipped += 1
            except (KeyError, sqlite3.Error) as exc:
                log.warning("Skipping bad entry %s: %s", entry, exc)
                skipped += 1

        conn.commit()

    log.info("Device '%s': inserted=%d skipped=%d", device_name, inserted, skipped)
    return jsonify({
        "status":   "ok",
        "inserted": inserted,
        "skipped":  skipped,
    }), 200


@app.route("/calls", methods=["GET"])
def list_calls():
    """Simple read endpoint to inspect stored logs."""
    token  = request.args.get("token")
    limit  = min(int(request.args.get("limit", 100)), 1000)
    offset = int(request.args.get("offset", 0))

    with get_db() as conn:
        if token:
            rows = conn.execute(
                "SELECT * FROM call_logs WHERE device_token=? ORDER BY date DESC LIMIT ? OFFSET ?",
                (token, limit, offset)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM call_logs ORDER BY date DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()

    return jsonify([dict(r) for r in rows]), 200


@app.route("/devices", methods=["GET"])
def list_devices():
    with get_db() as conn:
        rows = conn.execute("SELECT id, name, number, created_at FROM devices").fetchall()
    return jsonify([dict(r) for r in rows]), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
