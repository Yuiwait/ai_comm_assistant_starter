import sqlite3, os, datetime as dt

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "assistant.db")
DB_PATH = os.path.abspath(DB_PATH)

SCHEMA = """
CREATE TABLE IF NOT EXISTS emails (
    id TEXT PRIMARY KEY,
    sender TEXT,
    subject TEXT,
    body TEXT,
    received_at TEXT,
    filtered INTEGER DEFAULT 0,
    sentiment TEXT,
    priority TEXT,
    urgent INTEGER DEFAULT 0,
    status TEXT DEFAULT 'pending' -- pending, replied, dismissed
);

CREATE TABLE IF NOT EXISTS extractions (
    email_id TEXT,
    phone TEXT,
    alt_email TEXT,
    product TEXT,
    indicators TEXT,
    FOREIGN KEY(email_id) REFERENCES emails(id)
);

CREATE TABLE IF NOT EXISTS replies (
    email_id TEXT PRIMARY KEY,
    draft TEXT,
    final TEXT,
    sent_at TEXT,
    FOREIGN KEY(email_id) REFERENCES emails(id)
);
"""

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(SCHEMA)
    conn.commit()
    conn.close()

def upsert_email(e):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""INSERT INTO emails (id, sender, subject, body, received_at, filtered, sentiment, priority, urgent, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET
                   sender=excluded.sender, subject=excluded.subject, body=excluded.body,
                   received_at=excluded.received_at, filtered=excluded.filtered,
                   sentiment=excluded.sentiment, priority=excluded.priority, urgent=excluded.urgent;""",
                (e["id"], e["from"], e["subject"], e["body"], e["date"],
                 e.get("filtered", 0), e.get("sentiment"), e.get("priority"),
                 e.get("urgent", 0), e.get("status", "pending")))
    conn.commit()
    conn.close()

def upsert_extraction(email_id, info):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM extractions WHERE email_id=?", (email_id,))
    cur.execute("""INSERT INTO extractions (email_id, phone, alt_email, product, indicators)
                   VALUES (?, ?, ?, ?, ?)""",
                (email_id, info.get("phone"), info.get("alt_email"),
                 info.get("product"), ",".join(info.get("indicators", []))))
    conn.commit()
    conn.close()

def upsert_reply(email_id, draft=None, final=None, sent=False):
    conn = get_conn()
    cur = conn.cursor()
    sent_at = dt.datetime.now().isoformat() if sent else None
    cur.execute("""INSERT INTO replies (email_id, draft, final, sent_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(email_id) DO UPDATE SET
                   draft=COALESCE(?, draft), final=COALESCE(?, final), sent_at=COALESCE(?, sent_at)""",
                (email_id, draft, final, sent_at, draft, final, sent_at))
    conn.commit()
    conn.close()

def list_emails(order_by_priority=True):
    conn = get_conn()
    cur = conn.cursor()
    if order_by_priority:
        cur.execute("""SELECT id, sender, subject, body, received_at, sentiment, priority, urgent, status
                       FROM emails
                       ORDER BY urgent DESC, datetime(received_at) DESC""")
    else:
        cur.execute("""SELECT id, sender, subject, body, received_at, sentiment, priority, urgent, status
                       FROM emails
                       ORDER BY datetime(received_at) DESC""")
    rows = cur.fetchall()
    conn.close()
    return rows

def get_email(email_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, sender, subject, body, received_at, sentiment, priority, urgent, status FROM emails WHERE id=?", (email_id,))
    e = cur.fetchone()
    cur.execute("SELECT phone, alt_email, product, indicators FROM extractions WHERE email_id=?", (email_id,))
    x = cur.fetchone()
    cur.execute("SELECT draft, final, sent_at FROM replies WHERE email_id=?", (email_id,))
    r = cur.fetchone()
    conn.close()
    return e, x, r

def update_status(email_id, status):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE emails SET status=? WHERE id=?", (status, email_id))
    conn.commit()
    conn.close()
