from datetime import datetime
import socket
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, render_template, request

DB_PATH = Path(__file__).parent / "parking.db"

app = Flask(__name__)


def get_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        sock.close()
    return ip


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def ensure_pickup_table():
    conn = get_conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pickup_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            floor TEXT,
            slot TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            number TEXT NOT NULL,
            entryTime TEXT,
            exitTime TEXT,
            parked INTEGER DEFAULT 0
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS parking_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            floor TEXT NOT NULL,
            slot TEXT NOT NULL,
            plate TEXT,
            UNIQUE(floor, slot)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS latest_plate (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            plate TEXT,
            timestamp TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tickets (
            id TEXT PRIMARY KEY,
            plate TEXT NOT NULL,
            floor TEXT,
            slot TEXT,
            entry_time TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pickup_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            floor TEXT,
            slot TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


@app.route("/")
def home():
    ip = get_local_ip()
    conn = get_conn()
    vehicles = conn.execute("SELECT id, number, entryTime, exitTime, parked FROM vehicles").fetchall()
    conn.close()
    return render_template("home.html", ip=ip, vehicles=vehicles)


@app.route("/get_vehicles", methods=["GET"])
def get_vehicles():
    conn = get_conn()
    rows = conn.execute("SELECT id, number, entryTime, exitTime, parked FROM vehicles").fetchall()
    conn.close()
    data = [
        {
            "id": row["id"],
            "number": row["number"],
            "entryTime": row["entryTime"],
            "exitTime": row["exitTime"],
            "parked": bool(row["parked"]),
        }
        for row in rows
    ]
    return jsonify(data)


@app.route("/add_vehicle", methods=["POST"])
def add_vehicle():
    payload = request.get_json() or {}
    number = payload.get("number", "").strip().upper()
    if not number:
        return jsonify({"message": "Missing number"}), 400

    entry_time = payload.get("entryTime") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parked = 1 if payload.get("parked", True) else 0

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO vehicles (number, entryTime, exitTime, parked) VALUES (?, ?, ?, ?)",
        (number, entry_time, "", parked),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"message": "Inserted", "id": new_id})


@app.route("/update_vehicle/<int:vehicle_id>", methods=["POST"])
def update_vehicle(vehicle_id: int):
    payload = request.get_json() or {}
    entry_time = payload.get("entryTime")
    exit_time = payload.get("exitTime")
    parked = payload.get("parked")

    conn = get_conn()
    cur = conn.cursor()
    updates = []
    params = []
    if entry_time is not None:
        updates.append("entryTime = ?")
        params.append(entry_time)
    if exit_time is not None:
        updates.append("exitTime = ?")
        params.append(exit_time)
    if parked is not None:
        updates.append("parked = ?")
        params.append(1 if parked else 0)

    if not updates:
        conn.close()
        return jsonify({"message": "No fields to update"}), 400

    params.append(vehicle_id)
    cur.execute(f"UPDATE vehicles SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()
    conn.close()
    return jsonify({"message": "Updated"})


@app.route("/post_image_result", methods=["POST"])
def post_image_result():
    number = request.json.get("number", "").strip().upper()
    if number:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_conn()
        conn.execute(
            "INSERT OR REPLACE INTO latest_plate (id, plate, timestamp) VALUES (1, ?, ?)",
            (number, now),
        )
        conn.commit()
        conn.close()
        return jsonify({"message": "Saved latest plate", "plate": number, "timestamp": now})
    return jsonify({"message": "Thiếu dữ liệu"}), 400


@app.route("/get_latest_plate", methods=["GET"])
def get_latest_plate():
    conn = get_conn()
    row = conn.execute("SELECT plate, timestamp FROM latest_plate WHERE id = 1").fetchone()
    conn.close()
    if row and row["plate"]:
        return jsonify({"plate": row["plate"], "timestamp": row["timestamp"]})
    return jsonify({"plate": ""}), 404


@app.route("/ticket/<ticket_id>")
def ticket(ticket_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, plate, floor, slot, entry_time FROM tickets WHERE id = ?", (ticket_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return jsonify({"message": "Ticket not found"}), 404

    entry_time = row["entry_time"]
    try:
        dt_entry = datetime.strptime(entry_time, "%Y-%m-%d %H:%M:%S")
        hours = max((datetime.now() - dt_entry).total_seconds() / 3600, 0)
    except Exception:
        hours = 0
    fee = int((hours // 1 + (1 if hours % 1 > 0 else 0)) * 30000)

    return render_template(
        "ticket.html",
        ticket_id=row["id"],
        plate=row["plate"],
        floor=row["floor"],
        slot=row["slot"],
        entry_time=entry_time,
        fee=fee,
    )


@app.route("/pickup/<ticket_id>", methods=["POST"])
def pickup(ticket_id):
    ensure_pickup_table()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT plate, floor, slot FROM tickets WHERE id = ?", (ticket_id,))
    ticket_row = cur.fetchone()
    if not ticket_row:
        conn.close()
        return jsonify({"message": "Ticket not found"}), 404

    plate = ticket_row["plate"]
    floor = ticket_row["floor"]
    slot = ticket_row["slot"]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Đẩy lệnh lấy xe trước, sau đó mới cập nhật trạng thái chỗ trống
    cur.execute(
        "INSERT INTO pickup_requests (floor, slot, created_at) VALUES (?, ?, ?)",
        (floor, slot, now),
    )
    cur.execute("UPDATE vehicles SET exitTime=?, parked=0 WHERE number=?", (now, plate))
    cur.execute("UPDATE parking_slots SET plate=NULL WHERE floor=? AND slot=?", (floor, slot))
    cur.execute("DELETE FROM tickets WHERE id=?", (ticket_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Xe đã trả", "plate": plate, "floor": floor, "slot": slot})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
