import imaplib, email, re, json, os, toml, datetime as dt
from email.header import decode_header

CONFIG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config.toml"))
MOCK_PATH = os.path.join(os.path.dirname(__file__), "data", "mock_emails.json")

def _decode(s):
    if not s:
        return ""
    parts = decode_header(s)
    decoded = ""
    for part, enc in parts:
        if isinstance(part, bytes):
            decoded += part.decode(enc or "utf-8", errors="ignore")
        else:
            decoded += part
    return decoded

def fetch_emails_from_imap(subject_terms=None, limit=200):
    if not os.path.exists(CONFIG_PATH):
        raise RuntimeError("config.toml not found. Use mock mode or create one from config.example.toml")
    cfg = toml.load(CONFIG_PATH)
    host = cfg["imap"]["host"]; port = cfg["imap"]["port"]
    user = cfg["imap"]["username"]; pwd = cfg["imap"]["password"]
    imap = imaplib.IMAP4_SSL(host, port)
    imap.login(user, pwd)
    imap.select("INBOX")
    # Search by recent and subject terms
    search_query = '(OR SUBJECT "Support" (OR SUBJECT "Query" (OR SUBJECT "Request" SUBJECT "Help")))'
    status, data = imap.search(None, search_query)
    ids = data[0].split()[-limit:]
    emails = []
    for i in ids:
        status, msg_data = imap.fetch(i, "(RFC822)")
        if status != "OK": 
            continue
        msg = email.message_from_bytes(msg_data[0][1])
        subject = _decode(msg.get("Subject"))
        from_addr = _decode(msg.get("From"))
        date = msg.get("Date")
        # Normalize date to ISO
        try:
            parsed = dt.datetime.fromtimestamp(email.utils.mktime_tz(email.utils.parsedate_tz(date)))
            date_iso = parsed.isoformat()
        except Exception:
            date_iso = dt.datetime.now().isoformat()
        if msg.is_multipart():
            parts = []
            for part in msg.walk():
                ctype = part.get_content_type()
                if ctype == "text/plain":
                    parts.append(part.get_payload(decode=True).decode(errors="ignore"))
            body = "\n".join(parts)
        else:
            body = msg.get_payload(decode=True).decode(errors="ignore")
        emails.append({
            "id": str(i.decode()),
            "from": re.sub(r".*<(.+?)>.*", r"\1", from_addr) if "<" in from_addr else from_addr,
            "subject": subject,
            "body": body,
            "date": date_iso
        })
    imap.close(); imap.logout()
    return emails

def load_mock_emails():
    with open(MOCK_PATH, "r", encoding="utf-8") as f:
        return json.load(f)
