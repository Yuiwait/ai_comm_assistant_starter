# AI-Powered Communication Assistant (Starter Project)

A minimal end-to-end starter that fetches emails (or uses mock data), filters support-related messages, ranks by urgency, extracts key info, retrieves context from a local knowledge base (RAG), and drafts professional responses in a Streamlit dashboard.

## Features
- **Email Retrieval**: IMAP support (Gmail/Outlook compatible) or mock dataset.
- **Filtering**: Subject contains “Support”, “Query”, “Request”, “Help” (configurable).
- **Categorization**:
  - Sentiment (Positive/Negative/Neutral) via NLTK VADER.
  - Priority (Urgent/Not urgent) via keyword heuristics (“immediately”, “critical”, “cannot access”, etc.).
- **Information Extraction**: Phone number, alternate email, product names, sentiment indicators.
- **RAG**: TF-IDF similarity over local `app/kb/*.md` docs, returns top snippets.
- **Draft Responses**: Professional, empathetic. Optional OpenAI integration (set `OPENAI_API_KEY`).
- **Dashboard**:
  - Filtered email list with key details
  - Analytics & stats (counts by sentiment/priority, last 24h, resolved/pending)
  - Priority queue (urgent first)
  - Review/edit/send (SMTP optional; by default we only simulate send)
- **Persistence**: SQLite (`assistant.db`) to store emails, extractions, and statuses.

## Quick Start (Mock Mode)
1. Create a Python 3.10+ virtualenv and install deps:
   ```bash
   pip install -r requirements.txt
   python -c "import nltk; nltk.download('vader_lexicon')"
   ```
2. Run the app:
   ```bash
   streamlit run app/app.py
   ```
3. In the sidebar, leave **Mock Mode** enabled. The app will load `app/data/mock_emails.json`.
4. Explore the dashboard, open an email, view extracted info, relevant KB snippets, and an AI-drafted reply.

## Connect to Real Email (IMAP)
1. Copy `config.example.toml` to `config.toml` and set your IMAP credentials.
2. In the sidebar, disable **Mock Mode** and click **Fetch Emails**.
3. (Optional) Configure SMTP in `config.toml` to actually send replies (the app simulates by default).

> **Security note**: This is a local demo. For production, use secrets management (e.g., environment vars, vaults), OAuth (Gmail), robust error handling, and stricter sanitization/logging policies.

## Project Layout
```
app/
  app.py                # Streamlit UI
  email_client.py       # IMAP retrieval + parsing (with mock fallback)
  nlp.py                # filtering, sentiment, priority, info extraction
  rag.py                # lightweight TF-IDF retrieval over local KB
  responder.py          # draft reply generator (template + optional OpenAI)
  storage.py            # SQLite persistence helpers
  queue.py              # simple priority queue
  data/mock_emails.json # sample emails
  kb/*.md               # example knowledge base docs
requirements.txt
config.example.toml
README.md
```

## Notes
- If OpenAI isn't configured, the app uses a high-quality template to generate responses.
- You can extend RAG to use embeddings/FAISS, and add authentication/role-based approvals.
- The UI includes interactive metrics and a live queue view.
