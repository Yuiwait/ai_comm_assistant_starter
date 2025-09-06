import os, json, time, toml, pandas as pd, numpy as np, datetime as dt
import streamlit as st

from nlp import filter_by_subject, analyze_sentiment, detect_priority, extract_info
from email_client import fetch_emails_from_imap, load_mock_emails
from rag import build_index, retrieve
from responder import generate_draft
import storage
from queue import PriorityEmailQueue

# Initialize DB
storage.init_db()

# Load config (optional)
CFG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config.toml"))
CFG = toml.load(CFG_PATH) if os.path.exists(CFG_PATH) else toml.load(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config.example.toml")))

st.set_page_config(page_title="AI-Powered Communication Assistant", layout="wide")

st.title("📬 AI-Powered Communication Assistant")
st.caption("Filter, prioritize, extract context, and draft professional replies.")

with st.sidebar:
    st.header("Settings")
    mock_mode = st.toggle("Mock Mode", value=True)
    subject_terms = st.text_input("Subject filter terms (comma-separated)", value=", ".join(CFG.get("filter", {}).get("subject_terms", ["support","query","request","help"])))
    subject_terms = [t.strip().lower() for t in subject_terms.split(",") if t.strip()]
    kb_dir = st.text_input("Knowledge Base Directory", value=CFG.get("rag", {}).get("kb_dir", "app/kb"))
    top_k = st.slider("RAG: Top snippets", 1, 5, CFG.get("rag", {}).get("max_chunks", 3))
    chunk_size = st.number_input("RAG: Chunk size", 200, 2000, CFG.get("rag", {}).get("chunk_size", 700), step=100)

    fetch_btn = st.button("Fetch Emails" if not mock_mode else "Load Mock Emails")

    st.divider()
    st.subheader("Stats Window")
    last_hours = st.slider("Lookback window (hours)", 1, 72, 24)

# Build KB index
vec, X, meta = build_index(kb_dir, chunk_size=chunk_size)

def process_and_store(emails):
    for e in emails:
        if not filter_by_subject(e, subject_terms):
            continue
        sent_label, _ = analyze_sentiment(e.get("body",""))
        prio_label, urgent = detect_priority(e.get("body",""))
        info = extract_info(e)
        e["filtered"] = 1
        e["sentiment"] = sent_label
        e["priority"] = prio_label
        e["urgent"] = urgent
        storage.upsert_email(e)
        storage.upsert_extraction(e["id"], info)

# Fetch
if fetch_btn:
    if mock_mode:
        emails = load_mock_emails()
    else:
        emails = fetch_emails_from_imap(subject_terms)
    process_and_store(emails)
    st.success(f"Processed {len(emails)} emails (filtered subset stored).")

# Load rows for display
rows = storage.list_emails(order_by_priority=True)
df = pd.DataFrame(rows, columns=["id","sender","subject","body","received_at","sentiment","priority","urgent","status"])

# Stats
now = dt.datetime.now()
df["received_dt"] = pd.to_datetime(df["received_at"], errors="coerce")
recent = df[df["received_dt"] >= now - pd.Timedelta(hours=last_hours)] if not df.empty else df

colA, colB, colC, colD = st.columns(4)
colA.metric("Total emails (window)", int(recent.shape[0]))
resolved = (df["status"] == "replied").sum() if not df.empty else 0
pending = (df["status"] == "pending").sum() if not df.empty else 0
colB.metric("Resolved", int(resolved))
colC.metric("Pending", int(pending))
urgent_ct = (df["urgent"] == 1).sum() if not df.empty else 0
colD.metric("Urgent", int(urgent_ct))

st.subheader("Email Queue (Urgent first)")
pq = PriorityEmailQueue()
for _, r in df.iterrows():
    pq.push(r.to_dict())
q_list = pq.as_list()
st.write(f"{len(q_list)} items in queue")
st.caption("Tip: The queue sorts urgent first, then newest first.")

st.subheader("Filtered Emails")
f1, f2 = st.columns([3,1])
with f2:
    sentiment_filter = st.selectbox("Sentiment", ["all","positive","neutral","negative"])
    prio_filter = st.selectbox("Priority", ["all","urgent","not urgent"])
with f1:
    if not df.empty:
        dff = df.copy()
        if sentiment_filter != "all":
            dff = dff[dff["sentiment"] == sentiment_filter]
        if prio_filter != "all":
            dff = dff[dff["priority"] == prio_filter]
        st.dataframe(dff[["id","sender","subject","received_at","sentiment","priority","status"]], use_container_width=True, hide_index=True)
    else:
        st.info("No emails yet. Click 'Load Mock Emails' to try the demo.")

st.divider()
st.subheader("Email Detail & Draft Reply")

selected_id = st.text_input("Enter Email ID to open", value=(df.iloc[0]["id"] if not df.empty else ""))
if selected_id:
    e, x, r = storage.get_email(selected_id)
    if e:
        eid, sender, subject, body, received_at, sentiment, priority, urgent, status = e
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Raw Email**")
            st.write(f"From: {sender}")
            st.write(f"Subject: {subject}")
            st.write(f"Received: {received_at}")
            st.text_area("Body", body or "", height=240)
        with col2:
            st.markdown("**Extracted Info**")
            if x:
                phone, alt_email, product, indicators = x
                st.write(f"Phone: {phone or '—'}")
                st.write(f"Alternate email: {alt_email or '—'}")
                st.write(f"Product: {product or '—'}")
                st.write(f"Indicators: {indicators or '—'}")
            else:
                st.write("No extractions stored.")

            # RAG
            st.markdown("**Relevant KB**")
            query = f"{subject}\n{body[:500]}"
            hits = retrieve(vec, X, meta, query, top_k=3)
            for h in hits:
                st.markdown(f"- **{h['source']}** (score {h['score']:.3f})\n\n> {h['text'][:320]}")

        st.markdown("**AI-Generated Draft**")
        if r and r[0]:
            draft_init = r[0]
        else:
            draft_init = generate_draft({"from": sender, "subject": subject, "body": body}, sentiment, hits)
        draft = st.text_area("Draft Reply (editable)", value=draft_init, height=260)

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Save Draft"):
                storage.upsert_reply(selected_id, draft=draft)
                st.success("Draft saved.")
        with c2:
            if st.button("Mark as Replied (simulate send)"):
                storage.upsert_reply(selected_id, final=draft, sent=True)
                storage.update_status(selected_id, "replied")
                st.success("Marked as replied.")
        with c3:
            if st.button("Dismiss"):
                storage.update_status(selected_id, "dismissed")
                st.warning("Dismissed.")

    else:
        st.error("Email ID not found.")
