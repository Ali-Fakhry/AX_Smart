import sqlite3
from datetime import datetime
from config import DB_PATH, CAIRO_TZ


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            cpu_load REAL,
            free_mem_mb REAL,
            hotspot_users INTEGER,
            pppoe_users INTEGER,
            ping_loss_pct REAL,
            avg_rtt_ms REAL,
            down_interfaces TEXT,
            down_hosts TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS actions_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            source TEXT NOT NULL,
            action TEXT NOT NULL,
            result TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def log_telemetry(data):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO telemetry (
            ts, cpu_load, free_mem_mb, hotspot_users,
            pppoe_users, ping_loss_pct, avg_rtt_ms, down_interfaces, down_hosts
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["timestamp"],
        data["cpu_load"],
        data["free_memory_mb"],
        data["hotspot_users"],
        data["pppoe_users"],
        data["ping_loss_pct"],
        data["avg_rtt_ms"],
        ",".join(data.get("down_interfaces", [])),
        ",".join(data.get("down_hosts", []))
    ))
    conn.commit()
    conn.close()


def get_recent_telemetry(limit=15):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT ts, cpu_load, free_mem_mb, hotspot_users, pppoe_users,
               ping_loss_pct, avg_rtt_ms, down_interfaces, down_hosts
        FROM telemetry ORDER BY id DESC LIMIT ?
    """, (limit,))
    rows = cur.fetchall()
    conn.close()
    return [
        {
            "ts": r[0],
            "cpu": r[1],
            "mem_mb": r[2],
            "hotspot": r[3],
            "pppoe": r[4],
            "loss_pct": r[5],
            "rtt_ms": r[6],
            "down_ifaces": r[7],
            "down_hosts": r[8]
        }
        for r in reversed(rows)
    ]


def log_action(source, action, result):
    ts = datetime.now(CAIRO_TZ).strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO actions_log (ts, source, action, result) VALUES (?, ?, ?, ?)",
        (ts, source, action, result)
    )
    conn.commit()
    conn.close()


def get_recent_actions(limit=10):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT ts, source, action, result FROM actions_log ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cur.fetchall()
    conn.close()
    return [{"ts": r[0], "source": r[1], "action": r[2], "result": r[3]} for r in rows]
