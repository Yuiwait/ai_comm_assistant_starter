import re, nltk
from nltk.sentiment import SentimentIntensityAnalyzer

# Make sure vader is downloaded externally: nltk.download('vader_lexicon')
sia = SentimentIntensityAnalyzer()

SUBJECT_TERMS_DEFAULT = ["support", "query", "request", "help"]

PRIORITY_KEYWORDS = [
    "immediately", "urgent", "asap", "critical", "cannot access",
    "down", "outage", "crash", "blocked", "high priority", "escalate"
]

SENTIMENT_INDICATORS = {
    "negative": ["frustrated", "angry", "upset", "annoyed", "disappointed"],
    "positive": ["happy", "love", "great", "thanks", "appreciate"],
}

PHONE_RE = re.compile(r"(?:\+?\d{1,3}[-\s]?)?(?:\d{10}|\d{3}[-\s]?\d{3}[-\s]?\d{4})")
ALT_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PRODUCT_RE = re.compile(r"(?:Product|product|Plan|plan|Package|package|Acme(?:\s+\w+)*|Premium(?:\s+\w+)*)\b[^\n,]*")

def filter_by_subject(email_obj, subject_terms=None):
    terms = subject_terms or SUBJECT_TERMS_DEFAULT
    subject = (email_obj.get("subject") or "").lower()
    return any(t.lower() in subject for t in terms)

def analyze_sentiment(text):
    if not text:
        return "neutral", 0.0
    scores = sia.polarity_scores(text)
    comp = scores["compound"]
    if comp >= 0.2:
        return "positive", comp
    elif comp <= -0.2:
        return "negative", comp
    else:
        return "neutral", comp

def detect_priority(text):
    text_l = (text or "").lower()
    for k in PRIORITY_KEYWORDS:
        if k in text_l:
            return "urgent", 1
    return "not urgent", 0

def extract_info(email_obj):
    body = email_obj.get("body") or ""
    indicators = []
    for label, words in SENTIMENT_INDICATORS.items():
        for w in words:
            if re.search(rf"\b{re.escape(w)}\b", body, flags=re.I):
                indicators.append(f"{label}:{w}")
    phone = None
    m = PHONE_RE.search(body)
    if m:
        phone = m.group(0)
    alt = None
    # Find alternate email different from sender
    all_emails = ALT_EMAIL_RE.findall(body)
    send = (email_obj.get("from") or "").strip().lower()
    alt_candidates = [e for e in all_emails if e.lower() != send.lower()]
    if alt_candidates:
        alt = alt_candidates[0]
    prod = None
    m2 = PRODUCT_RE.search(body)
    if m2:
        prod = m2.group(0).strip().rstrip(".")
    return {
        "phone": phone,
        "alt_email": alt,
        "product": prod,
        "indicators": indicators
    }
