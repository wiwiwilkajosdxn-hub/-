import sqlite3
import logging

log = logging.getLogger("registry")

def init_db(path="registry.db"):
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS contracts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            number TEXT NOT NULL,
            date_signed TEXT,
            supplier TEXT NOT NULL,
            inn TEXT,
            subject TEXT,
            price REAL,
            deadline TEXT,
            status TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn

def add_contract(conn, data: dict) -> int:
    cur = conn.execute("""
        INSERT INTO contracts (number, date_signed, supplier, inn, subject, price, deadline, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["number"], data.get("date_signed"), data["supplier"],
        data.get("inn"), data.get("subject"), data.get("price"),
        data.get("deadline"), data.get("status", "в работе"),
    ))
    conn.commit()
    log.info("ADD contract id=%s number=%s", cur.lastrowid, data["number"])
    return cur.lastrowid

def update_contract(conn, contract_id: int, data: dict):
    conn.execute("""
        UPDATE contracts SET number=?, date_signed=?, supplier=?, inn=?,
            subject=?, price=?, deadline=?, status=?
        WHERE id=?
    """, (
        data["number"], data.get("date_signed"), data["supplier"],
        data.get("inn"), data.get("subject"), data.get("price"),
        data.get("deadline"), data.get("status"), contract_id,
    ))
    conn.commit()
    log.info("UPDATE contract id=%s", contract_id)

def delete_contract(conn, contract_id: int):
    conn.execute("DELETE FROM contracts WHERE id=?", (contract_id,))
    conn.commit()
    log.info("DELETE contract id=%s", contract_id)

def get_all_contracts(conn):
    return conn.execute("SELECT * FROM contracts ORDER BY id DESC").fetchall()

def search_contracts(conn, query="", status=None):
    sql = "SELECT * FROM contracts WHERE (number LIKE ? OR supplier LIKE ? OR subject LIKE ?)"
    params = [f"%{query}%"] * 3
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY id DESC"
    return conn.execute(sql, params).fetchall()

def get_expiring_contracts(conn, days: int = 7):
    """Контракты, у которых срок исполнения в ближайшие `days` дней."""
    return conn.execute("""
        SELECT * FROM contracts
        WHERE deadline IS NOT NULL AND deadline != ''
          AND date(deadline) BETWEEN date('now') AND date('now', ?)
    """, (f"+{days} days",)).fetchall()